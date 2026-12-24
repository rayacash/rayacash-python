"""Reintentos, idempotencia y logging del núcleo de requests."""

from __future__ import annotations

import json
import logging

import httpx
import pytest

import rayacash
from rayacash._util import _logfmt
from tests import fixtures_payment_links as links
from tests.fixtures import (
    BALANCE,
    PAYMENT_ID,
    PAYMENT_PENDING,
    PAYMENT_REFUNDED,
    TRANSFER_OUTBOUND_PENDING,
)
from tests.helpers import TEST_KEY, Caller, MockAPI

LINK_URL = f"https://api.raya.cash/v1/payment_links/{links.LINK_ID}"


def create_payment(client: rayacash.RayaClient, call: Caller, **kwargs: object) -> rayacash.Payment:
    result = call(client.payments, "create", amount=15000, **kwargs)
    assert isinstance(result, rayacash.Payment)
    return result


def test_retries_reuse_the_same_idempotency_key(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, sleeps: list[float]
) -> None:
    api.add_error(503, "TEMPORARILY_UNAVAILABLE", headers={"Retry-After": "5"})
    api.add_error(500, "INTERNAL_ERROR")
    api.add(201, PAYMENT_PENDING)
    payment = create_payment(client, call)
    keys = {request.headers["idempotency-key"] for request in api.requests}
    assert len(api.requests) == 3
    assert len(keys) == 1
    assert payment.last_response is not None
    assert payment.last_response.idempotency_key == keys.pop()
    assert sleeps == [5.0, 1.0]  # Retry-After y después el backoff (jitter fijo en el máximo)


def test_gives_up_after_max_network_retries(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, sleeps: list[float]
) -> None:
    for _ in range(3):
        api.add_error(500, "INTERNAL_ERROR")
    with pytest.raises(rayacash.APIError) as info:
        create_payment(client, call, idempotency_key="pedido-1")
    assert len(api.requests) == 3
    assert sleeps == [0.5, 1.0]
    assert info.value.code == "INTERNAL_ERROR"
    assert info.value.idempotency_key == "pedido-1"


@pytest.mark.parametrize(
    ("status", "code", "headers", "error"),
    [
        (409, "IDEMPOTENCY_KEY_REUSED", {}, rayacash.IdempotencyError),
        (409, "PAYMENT_NOT_REFUNDABLE", {}, rayacash.ConflictError),
        (503, "API_UNAVAILABLE", {}, rayacash.APIError),
        (429, "RATE_LIMITED", {"Retry-After": "120"}, rayacash.RateLimitError),
        # Un Retry-After que no entra en un float vale infinito: antes, OverflowError.
        (429, "RATE_LIMITED", {"Retry-After": "9" * 400}, rayacash.RateLimitError),
        (503, "BANK_UNAVAILABLE", {"Retry-After": "3600"}, rayacash.APIError),
        (400, "PARAMETER_INVALID", {}, rayacash.InvalidRequestError),
        (401, "API_KEY_EXPIRED", {}, rayacash.AuthenticationError),
        (403, "API_NOT_ENABLED", {}, rayacash.PermissionDeniedError),
        (422, "REFUND_FAILED", {}, rayacash.UnprocessableEntityError),
    ],
)
def test_not_retried(
    client: rayacash.RayaClient,
    api: MockAPI,
    sleeps: list[float],
    status: int,
    code: str,
    headers: dict[str, str],
    error: type[rayacash.RayaError],
) -> None:
    api.add_error(status, code, headers=headers)
    with pytest.raises(error) as info:
        client.payments.refund(PAYMENT_ID)
    assert len(api.requests) == 1
    assert sleeps == []
    if "Retry-After" in headers:
        assert info.value.retry_after == float(headers["Retry-After"])


@pytest.mark.parametrize(
    ("status", "code", "headers", "expected_sleep"),
    [
        (409, "IDEMPOTENCY_KEY_IN_USE", {"Retry-After": "2"}, 2.0),
        (429, "RATE_LIMITED", {"Retry-After": "7"}, 7.0),
        (429, "RATE_LIMITED", {}, 0.5),
        (503, "CVU_UNAVAILABLE", {"Retry-After": "5"}, 5.0),
        (503, "BANK_UNAVAILABLE", {}, 0.5),
        (503, "BANK_UNAVAILABLE", {"Retry-After": "30"}, 30.0),
    ],
)
def test_retried(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    sleeps: list[float],
    status: int,
    code: str,
    headers: dict[str, str],
    expected_sleep: float,
) -> None:
    api.add_error(status, code, headers=headers)
    api.add(200, PAYMENT_REFUNDED)
    payment = call(client.payments, "refund", PAYMENT_ID)
    assert payment.status == "refunded"
    assert len(api.requests) == 2
    assert sleeps == [expected_sleep]


def test_edge_html_errors_are_retried(client: rayacash.RayaClient, api: MockAPI) -> None:
    api.add(
        502, text="<html><body>Bad gateway</body></html>", headers={"Content-Type": "text/html"}
    )
    api.add(200, BALANCE)
    assert client.balance.retrieve().available == 152340.5
    assert len(api.requests) == 2


@pytest.mark.parametrize(
    ("exc", "code"),
    [(httpx.ConnectError("sin red"), "NETWORK_ERROR"), (httpx.ReadTimeout("lento"), "TIMEOUT")],
)
def test_connection_errors_are_retried(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    sleeps: list[float],
    exc: Exception,
    code: str,
) -> None:
    api.fail_with(exc)
    api.add(201, TRANSFER_OUTBOUND_PENDING)
    transfer = call(
        client.transfers,
        "create",
        amount=25000,
        destination="proveedor.ejemplo",
        idempotency_key="k",
    )
    assert transfer.status == "pending"
    assert [r.headers["idempotency-key"] for r in api.requests] == ["k", "k"]
    assert sleeps == [0.5]


def test_connection_error_after_the_last_retry(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    for _ in range(3):
        api.fail_with(httpx.ReadTimeout("lento"))
    with pytest.raises(rayacash.APIConnectionError) as info:
        call(
            client.transfers,
            "create",
            amount=25000,
            destination="proveedor.ejemplo",
            idempotency_key="k",
        )
    error = info.value
    assert error.code == "TIMEOUT"
    assert error.should_retry is True
    assert error.idempotency_key == "k"
    assert "misma Idempotency-Key" in error.message
    assert isinstance(error.__cause__, httpx.ReadTimeout)


def test_get_connection_errors_have_no_idempotency_key(
    client: rayacash.RayaClient, api: MockAPI
) -> None:
    for _ in range(3):
        api.fail_with(httpx.ConnectError("sin red"))
    with pytest.raises(rayacash.APIConnectionError) as info:
        client.balance.retrieve()
    assert info.value.code == "NETWORK_ERROR"
    assert info.value.idempotency_key is None


# --- DELETE: como un GET, sin body y sin Idempotency-Key ------------------------------------------


def check_deletes(api: MockAPI, count: int) -> None:
    """``count`` requests iguales: el mismo DELETE, sin body ni Idempotency-Key."""
    assert len(api.requests) == count
    for request in api.requests:
        assert (request.method, str(request.url)) == ("DELETE", LINK_URL)
        assert request.content == b""
        for header in ("content-type", "content-length", "transfer-encoding", "idempotency-key"):
            assert header not in request.headers
        assert request.headers["authorization"] == f"Bearer {TEST_KEY}"


def test_a_delete_is_retried_without_a_key(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, sleeps: list[float]
) -> None:
    # Es idempotente: repetirlo deja todo igual, así que se reintenta como un GET.
    api.add_error(503, "TEMPORARILY_UNAVAILABLE", headers={"Retry-After": "5"})
    api.fail_with(httpx.ConnectError("cortado"))
    api.add(200, links.PAYMENT_LINK_INACTIVE)
    link = call(client.payment_links, "delete", links.LINK_ID)
    assert link.status == "inactive"
    assert link.last_response is not None
    assert link.last_response.idempotency_key is None
    check_deletes(api, 3)
    assert sleeps == [5.0, 1.0]


@pytest.mark.parametrize(
    ("status", "code", "headers", "expected_sleep"),
    [
        (408, "INTERNAL_ERROR", {}, 0.5),
        (429, "RATE_LIMITED", {"Retry-After": "7"}, 7.0),
        (429, "RATE_LIMITED", {}, 0.5),
        (500, "INTERNAL_ERROR", {}, 0.5),
        (503, "TEMPORARILY_UNAVAILABLE", {"Retry-After": "5"}, 5.0),
    ],
)
def test_delete_retries_the_same_responses_as_a_get(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    sleeps: list[float],
    status: int,
    code: str,
    headers: dict[str, str],
    expected_sleep: float,
) -> None:
    api.add_error(status, code, headers=headers)
    api.add(200, links.PAYMENT_LINK_INACTIVE)
    assert call(client.payment_links, "delete", links.LINK_ID).status == "inactive"
    check_deletes(api, 2)
    assert sleeps == [expected_sleep]


@pytest.mark.parametrize(
    ("status", "code", "headers", "error"),
    [
        (403, "SANDBOX_NOT_SUPPORTED", {}, rayacash.PermissionDeniedError),
        (404, "PAYMENT_LINK_NOT_FOUND", {}, rayacash.NotFoundError),
        (405, "METHOD_NOT_ALLOWED", {}, rayacash.InvalidRequestError),
        (429, "RATE_LIMITED", {"Retry-After": "120"}, rayacash.RateLimitError),
        (503, "API_UNAVAILABLE", {}, rayacash.APIError),
    ],
)
def test_delete_does_not_retry_the_rest(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    sleeps: list[float],
    status: int,
    code: str,
    headers: dict[str, str],
    error: type[rayacash.RayaError],
) -> None:
    api.add_error(status, code, headers=headers)
    with pytest.raises(error) as info:
        call(client.payment_links, "delete", links.LINK_ID)
    assert info.value.code == code
    assert info.value.idempotency_key is None
    check_deletes(api, 1)
    assert sleeps == []


def test_delete_gives_up_after_the_last_retry(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, sleeps: list[float]
) -> None:
    for _ in range(3):
        api.add_error(500, "INTERNAL_ERROR")
    with pytest.raises(rayacash.APIError) as error:
        call(client.payment_links, "delete", links.LINK_ID)
    assert error.value.idempotency_key is None
    check_deletes(api, 3)
    assert sleeps == [0.5, 1.0]
    # Un corte también: sin clave, el mensaje no la nombra.
    api.requests.clear()
    for _ in range(3):
        api.fail_with(httpx.ReadTimeout("lento"))
    with pytest.raises(rayacash.APIConnectionError) as info:
        call(client.payment_links, "delete", links.LINK_ID)
    assert info.value.code == "TIMEOUT"
    assert info.value.message == "La API de Raya no respondió a tiempo."
    assert info.value.should_retry is True
    assert info.value.idempotency_key is None
    check_deletes(api, 3)


def test_delete_logs_its_method_and_no_key(
    client: rayacash.RayaClient, api: MockAPI, capsys: pytest.CaptureFixture[str]
) -> None:
    rayacash.log = "debug"
    api.add_error(503, "TEMPORARILY_UNAVAILABLE", headers={"Retry-After": "5"})
    api.add(200, links.PAYMENT_LINK_INACTIVE)
    client.payment_links.delete(links.LINK_ID)
    err = capsys.readouterr().err
    path = f"method=DELETE path=/v1/payment_links/{links.LINK_ID}"
    assert f'message="Request a la API de Raya" {path} attempt=1' in err
    assert f'message="Reintentando la request" {path} retry=1' in err
    assert f'message="Respuesta de la API de Raya" {path} status=200' in err
    assert "idempotency_key" not in err
    assert TEST_KEY not in err
    assert "Remera negra" not in err  # el body de la respuesta nunca se loguea


def test_local_protocol_errors_are_not_retried(client: rayacash.RayaClient, api: MockAPI) -> None:
    api.fail_with(httpx.LocalProtocolError("header inválido"))
    with pytest.raises(rayacash.APIConnectionError) as info:
        client.balance.retrieve()
    assert info.value.should_retry is False
    assert len(api.requests) == 1


def test_max_network_retries_per_client_and_per_request(api: MockAPI, sleeps: list[float]) -> None:
    client = api.client(max_network_retries=0)
    api.add_error(500, "INTERNAL_ERROR")
    with pytest.raises(rayacash.APIError):
        client.balance.retrieve()
    assert len(api.requests) == 1

    api.add_error(500, "INTERNAL_ERROR")
    api.add_error(500, "INTERNAL_ERROR")
    api.add(200, BALANCE)
    client.balance.retrieve(options={"max_network_retries": 4})
    assert len(api.requests) == 4

    default = api.client()
    api.add_error(500, "INTERNAL_ERROR")
    with pytest.raises(rayacash.APIError):
        default.balance.retrieve(options={"max_network_retries": 0})
    with pytest.raises(ValueError, match="max_network_retries"):
        default.balance.retrieve(options={"max_network_retries": -1})


def test_the_wait_stays_capped_after_many_retries(api: MockAPI, sleeps: list[float]) -> None:
    # 2.0 ** (n - 1) desbordaba un float: el reintento 1025 levantaba OverflowError.
    client = api.client(max_network_retries=1030)
    for _ in range(1031):
        api.add_error(500, "INTERNAL_ERROR")
    with pytest.raises(rayacash.APIError) as info:
        client.balance.retrieve()
    assert info.value.code == "INTERNAL_ERROR"
    assert len(api.requests) == 1031
    assert sleeps[:5] == [0.5, 1.0, 2.0, 4.0, 8.0]
    assert set(sleeps[4:]) == {8.0}


# Más niveles de los que Python puede recorrer: al leer el JSON (100.000) o al armar el objeto
# (1200, dentro de un objeto que sí se lee). Antes salía un RecursionError.
DEEP_JSON = "[" * 100_000 + "]" * 100_000
DEEP_OBJECT = '{"object":"balance","available":' + "[" * 1200 + "]" * 1200 + "}"


@pytest.mark.parametrize(
    "body",
    ["no es json", "[1, 2]", "", DEEP_JSON, DEEP_OBJECT],
    ids=["text", "array", "empty", "deep-json", "deep-object"],
)
def test_success_without_a_json_object(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, body: str
) -> None:
    api.add(200, text=body)
    with pytest.raises(rayacash.APIError) as info:
        call(client.balance, "retrieve")
    error = info.value
    assert error.code == "INVALID_RESPONSE"
    assert error.http_status == 200
    assert error.request_id == "req_test00000000000000000001"
    assert error.headers["raya-request-id"] == error.request_id
    assert error.http_body == body
    assert error.idempotency_key is None
    assert len(api.requests) == 1


@pytest.mark.parametrize(
    "body",
    [
        b'{"object":"balance","currency":"\xff"}',
        # Un surrogate codificado (ED A0 80) no es UTF-8, y UTF-16 o UTF-32 tampoco: el json() de
        # httpx (json.loads() de los bytes) los aceptaba. Node.js y PHP, no.
        b'{"object":"balance","currency":"\xed\xa0\x80"}',
        '{"object":"balance","currency":"ARS"}'.encode("utf-16"),
        '{"object":"balance","currency":"ARS"}'.encode("utf-16-le"),
        '{"object":"balance","currency":"ARS"}'.encode("utf-32"),
    ],
    ids=["invalid-utf8", "surrogate", "utf16-bom", "utf16le", "utf32"],
)
def test_success_must_be_utf8(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, body: bytes
) -> None:
    api.add(200, text=body)
    with pytest.raises(rayacash.APIError) as info:
        call(client.balance, "retrieve")
    error = info.value
    assert error.code == "INVALID_RESPONSE"
    assert error.http_status == 200
    assert error.request_id == "req_test00000000000000000001"
    assert error.http_body == body.decode("utf-8", errors="replace")
    assert error.idempotency_key is None


def test_success_with_a_utf8_bom(client: rayacash.RayaClient, api: MockAPI) -> None:
    api.add(200, text=b'\xef\xbb\xbf{"object":"balance","currency":"ARS"}')
    assert client.balance.retrieve().currency == "ARS"


def test_post_without_a_json_object_keeps_the_idempotency_key(
    client: rayacash.RayaClient, api: MockAPI
) -> None:
    api.add(201, text=DEEP_OBJECT)
    with pytest.raises(rayacash.APIError) as info:
        client.payments.create(amount=15000, idempotency_key="pedido-1")
    assert info.value.code == "INVALID_RESPONSE"
    assert info.value.idempotency_key == "pedido-1"


def test_redirects_are_never_followed(client: rayacash.RayaClient, api: MockAPI) -> None:
    api.add(301, text="", headers={"Location": "https://otro.example/v1/balance"})
    with pytest.raises(rayacash.APIError) as info:
        client.balance.retrieve()
    assert info.value.http_status == 301
    assert len(api.requests) == 1


def test_list_endpoint_that_does_not_return_a_list(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    api.add(200, BALANCE)
    with pytest.raises(rayacash.APIError, match="no es una lista") as info:
        call(client.transfers, "list")
    # Con la respuesta, como todo error de la API (antes solo traía el status).
    error = info.value
    assert error.code == "INVALID_RESPONSE"
    assert error.http_status == 200
    assert error.request_id == "req_test00000000000000000001"
    assert error.headers["raya-request-id"] == error.request_id
    assert error.http_body is not None
    assert json.loads(error.http_body) == BALANCE
    assert error.idempotency_key is None  # un GET no lleva clave


def test_info_logs_never_include_the_key_or_the_body(
    client: rayacash.RayaClient,
    api: MockAPI,
    capsys: pytest.CaptureFixture[str],
    caplog: pytest.LogCaptureFixture,
) -> None:
    rayacash.log = "info"
    api.add_error(503, "TEMPORARILY_UNAVAILABLE", headers={"Retry-After": "5"})
    api.add(201, PAYMENT_PENDING)
    with caplog.at_level(logging.INFO, logger="rayacash"):
        client.payments.create(
            amount=15000, description="Pedido secreto", idempotency_key="clave-1"
        )
    err = capsys.readouterr().err
    assert 'message="Request a la API de Raya" method=POST path=/v1/payments attempt=1' in err
    assert "status=503" in err
    assert "Reintentando" in err
    assert "reason=TEMPORARILY_UNAVAILABLE" in err
    assert TEST_KEY not in err
    assert "Pedido secreto" not in err
    assert "clave-1" not in err  # la idempotency key solo sale en debug
    assert any("status=201" in record.getMessage() for record in caplog.records)


def test_debug_logs_include_the_idempotency_key(
    client: rayacash.RayaClient,
    api: MockAPI,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("rayacash._util.RAYA_LOG", "debug")
    api.add(201, PAYMENT_PENDING)
    client.payments.create(amount=15000, idempotency_key="clave-1")
    err = capsys.readouterr().err
    assert "idempotency_key=clave-1" in err
    assert TEST_KEY not in err


def test_logging_is_quiet_by_default(
    client: rayacash.RayaClient, api: MockAPI, capsys: pytest.CaptureFixture[str]
) -> None:
    api.add(200, BALANCE)
    client.balance.retrieve()
    assert capsys.readouterr().err == ""


@pytest.mark.parametrize(("env", "log"), [("debug", "info"), ("info", "debug")])
def test_rayacash_log_wins_over_raya_log(
    client: rayacash.RayaClient,
    api: MockAPI,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    env: str,
    log: str,
) -> None:
    monkeypatch.setattr("rayacash._util.RAYA_LOG", env)
    monkeypatch.setattr(rayacash, "log", log)
    api.add(201, PAYMENT_PENDING)
    client.payments.create(amount=15000, idempotency_key="clave-1")
    err = capsys.readouterr().err
    assert "Request a la API de Raya" in err
    assert ("idempotency_key=clave-1" in err) is (log == "debug")


def test_logfmt_escapes_what_could_forge_a_line() -> None:
    # La misma regla en Python, Node.js y PHP: líneas idénticas byte a byte.
    line = _logfmt(
        {
            "plain": "ok",
            "empty": "",
            "space": "a b",
            "newline": "a\nb",
            "cr": "\r",
            "tab": "\t",
            "ansi": "\x1b[31m",
            "del": "\x7f",
            "nul": "\x00",
            "quote": 'di "hola"',
            "backslash": "C:\\raya",
            "equals": "a=b",
            "unicode": "ñandú\u2028",
        }
    )
    assert line == (
        'plain=ok empty="" space="a b" newline="a\\nb" cr="\\r" tab="\\t" ansi="\\u001b[31m" '
        'del="\\u007f" nul="\\u0000" quote="di \\"hola\\"" backslash="C:\\\\raya" equals="a=b" '
        "unicode=ñandú\u2028"
    )


def test_a_value_from_the_server_cannot_forge_a_log_line(
    client: rayacash.RayaClient, api: MockAPI, capsys: pytest.CaptureFixture[str]
) -> None:
    rayacash.log = "info"
    api.add_error(503, 'X\nmessage="Línea falsa" status=200', headers={"Retry-After": "1"})
    api.add(200, BALANCE)
    client.balance.retrieve()
    lines = capsys.readouterr().err.splitlines()
    # Request, respuesta 503, reintento, request y respuesta 200: una línea cada uno.
    assert len(lines) == 5
    assert 'reason="X\\nmessage=\\"Línea falsa\\" status=200"' in lines[2]

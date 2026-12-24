from __future__ import annotations

import json
import pickle
from typing import Any, NoReturn

import httpx
import pytest

import rayacash
from rayacash import _retry
from rayacash._error import error_from_response
from tests import fixtures_dedicated_accounts as dedicated
from tests import fixtures_facturador as facturador
from tests import fixtures_merchants as merchants
from tests import fixtures_payment_links as links
from tests import fixtures_psp as psp

# Los 75 códigos del contrato (api.md › Códigos de error), en el orden de
# publicapi/tests_catalog.py de la API: los 32 de siempre, los 11 de Raya Connect (apps y cuentas
# conectadas), los 2 de los payouts, los 4 de Identidad (con SANDBOX_NOT_SUPPORTED, el 403 de una
# credencial de prueba en un endpoint que todavía no está disponible en el sandbox, después de
# APP_DISABLED, e IDENTITY_NOT_ACTIVATED), los 2 del helper del sandbox (SANDBOX_ONLY, después de
# SANDBOX_NOT_SUPPORTED y antes de PAYOUT_ORIGIN_UNAVAILABLE, y PAYMENT_NOT_PENDING, después de
# PAYMENT_NOT_REFUNDABLE), los 7 de Raya PSP, cada uno al final de su bloque de HTTP:
# PSP_NOT_ACTIVATED (403), CUSTOMER_NOT_FOUND (404), CUSTOMER_ALREADY_EXISTS y
# CUSTOMER_STATUS_CONFLICT (409), y CUSTOMER_INSUFFICIENT_BALANCE, CUSTOMER_DATA_MISMATCH y
# TAX_ID_NOT_REGISTERED (422), los 2 del Facturador: FACTURADOR_NOT_READY (403), después de
# PSP_NOT_ACTIVATED, e INVOICE_NOT_FOUND (404), después de CUSTOMER_NOT_FOUND, los 2 de las claves
# restringidas, al final del bloque 403: API_KEY_IP_NOT_ALLOWED (una request desde una IP que la
# clave no permite, con la IP en data.ip) y API_KEY_DESTINATION_NOT_ALLOWED (una transferencia a
# otro titular con una clave que solo transfiere al mismo titular), y los 3 de los merchants, cada
# uno al final de su bloque de HTTP: MERCHANT_NOT_FOUND (404), después de INVOICE_NOT_FOUND,
# MERCHANT_STATUS_CONFLICT (409), después de CUSTOMER_STATUS_CONFLICT, y DESCRIPTOR_REJECTED (422),
# después de TAX_ID_NOT_REGISTERED. Los 5 últimos 403 van después de
# API_KEY_DESTINATION_NOT_ALLOWED: ACCOUNT_DESTINATION_NOT_ALLOWED (una transferencia a otro
# titular desde una cuenta que solo puede transferir al mismo titular, con cualquier clave),
# PAYOUTS_NOT_ACTIVATED (crear un payout sin los payouts activados en la cuenta),
# TRANSFERS_NOT_ENABLED (crear una transferencia sin las transferencias por API habilitadas en la
# cuenta: vienen deshabilitadas y las habilita Raya), BUSINESS_NAME_REQUIRED (cobrar sin nombre
# comercial) y CONNECTED_ACCOUNT_NAME_REQUIRED (lo mismo, en una cuenta conectada). Los 2 de las
# cuentas dedicadas, cada uno al final de su bloque de HTTP: DEDICATED_ACCOUNT_NOT_FOUND (404),
# después de MERCHANT_NOT_FOUND, y ALIAS_UNAVAILABLE (422, el alias pedido no está disponible),
# después de DESCRIPTOR_REJECTED. Y los 3 de los links de pago, también al final de su bloque:
# PRODUCT_NOT_FOUND y PAYMENT_LINK_NOT_FOUND (404), después de DEDICATED_ACCOUNT_NOT_FOUND, y
# PRODUCT_ARCHIVED (409), después de MERCHANT_STATUS_CONFLICT. El mapeo a cada clase no depende del
# orden; test_the_catalog_keeps_the_order_of_the_api fija los tramos que más se tocaron, para que
# un código nuevo caiga en el mismo lugar en los tres SDKs.
CATALOG: list[tuple[str, int, type[rayacash.RayaError]]] = [
    ("INVALID_JSON", 400, rayacash.InvalidRequestError),
    ("PARAMETER_MISSING", 400, rayacash.InvalidRequestError),
    ("PARAMETER_INVALID", 400, rayacash.InvalidRequestError),
    ("PARAMETER_UNKNOWN", 400, rayacash.InvalidRequestError),
    ("OAUTH_GRANT_INVALID", 400, rayacash.InvalidRequestError),
    ("OAUTH_GRANT_TYPE_UNSUPPORTED", 400, rayacash.InvalidRequestError),
    ("API_KEY_MISSING", 401, rayacash.AuthenticationError),
    ("API_KEY_INVALID", 401, rayacash.AuthenticationError),
    ("API_KEY_PUBLISHABLE_NOT_ALLOWED", 401, rayacash.AuthenticationError),
    ("API_KEY_EXPIRED", 401, rayacash.AuthenticationError),
    ("ACCESS_TOKEN_MISSING", 401, rayacash.AuthenticationError),
    ("ACCESS_TOKEN_INVALID", 401, rayacash.AuthenticationError),
    ("ACCESS_TOKEN_REVOKED", 401, rayacash.AuthenticationError),
    ("OAUTH_CLIENT_INVALID", 401, rayacash.AuthenticationError),
    ("API_KEY_ACCOUNT_LOCKED", 403, rayacash.PermissionDeniedError),
    ("API_NOT_ENABLED", 403, rayacash.PermissionDeniedError),
    ("MERCHANT_NOT_CONFIGURED", 403, rayacash.PermissionDeniedError),
    ("TRANSFERS_BLOCKED", 403, rayacash.PermissionDeniedError),
    ("CONNECTED_ACCOUNT_LOCKED", 403, rayacash.PermissionDeniedError),
    ("CONNECTED_ACCOUNT_NOT_CONFIGURED", 403, rayacash.PermissionDeniedError),
    ("APP_DISABLED", 403, rayacash.PermissionDeniedError),
    ("SANDBOX_NOT_SUPPORTED", 403, rayacash.PermissionDeniedError),
    ("SANDBOX_ONLY", 403, rayacash.PermissionDeniedError),
    ("PAYOUT_ORIGIN_UNAVAILABLE", 403, rayacash.PermissionDeniedError),
    ("IDENTITY_NOT_ACTIVATED", 403, rayacash.PermissionDeniedError),
    ("PSP_NOT_ACTIVATED", 403, rayacash.PermissionDeniedError),
    ("FACTURADOR_NOT_READY", 403, rayacash.PermissionDeniedError),
    ("API_KEY_IP_NOT_ALLOWED", 403, rayacash.PermissionDeniedError),
    ("API_KEY_DESTINATION_NOT_ALLOWED", 403, rayacash.PermissionDeniedError),
    ("ACCOUNT_DESTINATION_NOT_ALLOWED", 403, rayacash.PermissionDeniedError),
    ("PAYOUTS_NOT_ACTIVATED", 403, rayacash.PermissionDeniedError),
    ("TRANSFERS_NOT_ENABLED", 403, rayacash.PermissionDeniedError),
    ("BUSINESS_NAME_REQUIRED", 403, rayacash.PermissionDeniedError),
    ("CONNECTED_ACCOUNT_NAME_REQUIRED", 403, rayacash.PermissionDeniedError),
    ("TRANSFER_NOT_FOUND", 404, rayacash.NotFoundError),
    ("PAYMENT_NOT_FOUND", 404, rayacash.NotFoundError),
    ("NOT_FOUND", 404, rayacash.NotFoundError),
    ("USER_NOT_FOUND", 404, rayacash.NotFoundError),
    ("ORDER_NOT_FOUND", 404, rayacash.NotFoundError),
    ("PAYOUT_NOT_FOUND", 404, rayacash.NotFoundError),
    ("VERIFICATION_NOT_FOUND", 404, rayacash.NotFoundError),
    ("CUSTOMER_NOT_FOUND", 404, rayacash.NotFoundError),
    ("INVOICE_NOT_FOUND", 404, rayacash.NotFoundError),
    ("MERCHANT_NOT_FOUND", 404, rayacash.NotFoundError),
    ("DEDICATED_ACCOUNT_NOT_FOUND", 404, rayacash.NotFoundError),
    ("PRODUCT_NOT_FOUND", 404, rayacash.NotFoundError),
    ("PAYMENT_LINK_NOT_FOUND", 404, rayacash.NotFoundError),
    ("METHOD_NOT_ALLOWED", 405, rayacash.InvalidRequestError),
    ("IDEMPOTENCY_KEY_REUSED", 409, rayacash.IdempotencyError),
    ("IDEMPOTENCY_KEY_IN_USE", 409, rayacash.IdempotencyError),
    ("PAYMENT_NOT_REFUNDABLE", 409, rayacash.ConflictError),
    ("PAYMENT_NOT_PENDING", 409, rayacash.ConflictError),
    ("VERIFICATION_NOT_CANCELABLE", 409, rayacash.ConflictError),
    ("CUSTOMER_ALREADY_EXISTS", 409, rayacash.ConflictError),
    ("CUSTOMER_STATUS_CONFLICT", 409, rayacash.ConflictError),
    ("MERCHANT_STATUS_CONFLICT", 409, rayacash.ConflictError),
    ("PRODUCT_ARCHIVED", 409, rayacash.ConflictError),
    ("REQUEST_TOO_LARGE", 413, rayacash.InvalidRequestError),
    ("INSUFFICIENT_BALANCE", 422, rayacash.UnprocessableEntityError),
    ("LIMIT_EXCEEDED", 422, rayacash.UnprocessableEntityError),
    ("DESTINATION_NOT_FOUND", 422, rayacash.UnprocessableEntityError),
    ("DESTINATION_INACTIVE", 422, rayacash.UnprocessableEntityError),
    ("DESTINATION_NOT_SUPPORTED", 422, rayacash.UnprocessableEntityError),
    ("REFUND_FAILED", 422, rayacash.UnprocessableEntityError),
    ("CUSTOMER_INSUFFICIENT_BALANCE", 422, rayacash.UnprocessableEntityError),
    ("CUSTOMER_DATA_MISMATCH", 422, rayacash.UnprocessableEntityError),
    ("TAX_ID_NOT_REGISTERED", 422, rayacash.UnprocessableEntityError),
    ("DESCRIPTOR_REJECTED", 422, rayacash.UnprocessableEntityError),
    ("ALIAS_UNAVAILABLE", 422, rayacash.UnprocessableEntityError),
    ("RATE_LIMITED", 429, rayacash.RateLimitError),
    ("INTERNAL_ERROR", 500, rayacash.APIError),
    ("BANK_UNAVAILABLE", 503, rayacash.APIError),
    ("CVU_UNAVAILABLE", 503, rayacash.APIError),
    ("API_UNAVAILABLE", 503, rayacash.APIError),
    ("TEMPORARILY_UNAVAILABLE", 503, rayacash.APIError),
]


def make_error(
    status: int,
    body: Any,
    headers: dict[str, str] | None = None,
    idempotency_key: str | None = None,
) -> rayacash.RayaError:
    text = body if isinstance(body, str) else json.dumps(body)
    return error_from_response(
        http_status=status,
        headers=httpx.Headers({"Raya-Request-Id": "req_abc", **(headers or {})}),
        body=text,
        idempotency_key=idempotency_key,
    )


def test_catalog_has_the_75_codes() -> None:
    assert len({code for code, _, _ in CATALOG}) == 75
    assert len(CATALOG) == 75


def test_the_catalog_keeps_the_order_of_the_api() -> None:
    # Cada código nuevo va en su lugar del catálogo de la API: los de Raya PSP al final de su bloque
    # de HTTP, los del Facturador justo después del de Raya PSP de su mismo status, los de las
    # claves restringidas al final del bloque 403, después de FACTURADOR_NOT_READY, los de los
    # merchants al final de su bloque de HTTP, después del último que había, y
    # ACCOUNT_DESTINATION_NOT_ALLOWED, PAYOUTS_NOT_ACTIVATED, TRANSFERS_NOT_ENABLED,
    # BUSINESS_NAME_REQUIRED y CONNECTED_ACCOUNT_NAME_REQUIRED al final del bloque 403, después de
    # los de las claves restringidas. Los de las cuentas dedicadas, al final de su bloque de HTTP,
    # después de los de los merchants. Los de los links de pago, también al final del suyo.
    codes = [code for code, _, _ in CATALOG]
    assert codes.index("FACTURADOR_NOT_READY") == codes.index("PSP_NOT_ACTIVATED") + 1
    assert codes.index("INVOICE_NOT_FOUND") == codes.index("CUSTOMER_NOT_FOUND") + 1
    assert codes.index("API_KEY_IP_NOT_ALLOWED") == codes.index("FACTURADOR_NOT_READY") + 1
    assert (
        codes.index("API_KEY_DESTINATION_NOT_ALLOWED") == codes.index("API_KEY_IP_NOT_ALLOWED") + 1
    )
    assert (
        codes.index("ACCOUNT_DESTINATION_NOT_ALLOWED")
        == codes.index("API_KEY_DESTINATION_NOT_ALLOWED") + 1
    )
    assert (
        codes.index("PAYOUTS_NOT_ACTIVATED") == codes.index("ACCOUNT_DESTINATION_NOT_ALLOWED") + 1
    )
    assert codes.index("TRANSFERS_NOT_ENABLED") == codes.index("PAYOUTS_NOT_ACTIVATED") + 1
    assert codes.index("BUSINESS_NAME_REQUIRED") == codes.index("TRANSFERS_NOT_ENABLED") + 1
    assert (
        codes.index("CONNECTED_ACCOUNT_NAME_REQUIRED") == codes.index("BUSINESS_NAME_REQUIRED") + 1
    )
    assert codes.index("TRANSFER_NOT_FOUND") == codes.index("CONNECTED_ACCOUNT_NAME_REQUIRED") + 1
    assert codes.index("MERCHANT_NOT_FOUND") == codes.index("INVOICE_NOT_FOUND") + 1
    assert codes.index("DEDICATED_ACCOUNT_NOT_FOUND") == codes.index("MERCHANT_NOT_FOUND") + 1
    assert codes.index("PRODUCT_NOT_FOUND") == codes.index("DEDICATED_ACCOUNT_NOT_FOUND") + 1
    assert codes.index("PAYMENT_LINK_NOT_FOUND") == codes.index("PRODUCT_NOT_FOUND") + 1
    assert codes.index("METHOD_NOT_ALLOWED") == codes.index("PAYMENT_LINK_NOT_FOUND") + 1
    assert codes.index("MERCHANT_STATUS_CONFLICT") == codes.index("CUSTOMER_STATUS_CONFLICT") + 1
    assert codes.index("PRODUCT_ARCHIVED") == codes.index("MERCHANT_STATUS_CONFLICT") + 1
    assert codes.index("REQUEST_TOO_LARGE") == codes.index("PRODUCT_ARCHIVED") + 1
    assert codes.index("DESCRIPTOR_REJECTED") == codes.index("TAX_ID_NOT_REGISTERED") + 1
    assert codes.index("ALIAS_UNAVAILABLE") == codes.index("DESCRIPTOR_REJECTED") + 1
    assert codes.index("RATE_LIMITED") == codes.index("ALIAS_UNAVAILABLE") + 1

    def run(first: str, length: int) -> list[str]:
        start = codes.index(first)
        return codes[start : start + length]

    # Los tramos de publicapi/tests_catalog.py que más se tocaron, enteros.
    assert run("APP_DISABLED", 9) == [
        "APP_DISABLED",
        "SANDBOX_NOT_SUPPORTED",
        "SANDBOX_ONLY",
        "PAYOUT_ORIGIN_UNAVAILABLE",
        "IDENTITY_NOT_ACTIVATED",
        "PSP_NOT_ACTIVATED",
        "FACTURADOR_NOT_READY",
        "API_KEY_IP_NOT_ALLOWED",
        "API_KEY_DESTINATION_NOT_ALLOWED",
    ]
    assert run("ACCOUNT_DESTINATION_NOT_ALLOWED", 5) == [
        "ACCOUNT_DESTINATION_NOT_ALLOWED",
        "PAYOUTS_NOT_ACTIVATED",
        "TRANSFERS_NOT_ENABLED",
        "BUSINESS_NAME_REQUIRED",
        "CONNECTED_ACCOUNT_NAME_REQUIRED",
    ]
    assert run("TRANSFER_NOT_FOUND", 13) == [
        "TRANSFER_NOT_FOUND",
        "PAYMENT_NOT_FOUND",
        "NOT_FOUND",
        "USER_NOT_FOUND",
        "ORDER_NOT_FOUND",
        "PAYOUT_NOT_FOUND",
        "VERIFICATION_NOT_FOUND",
        "CUSTOMER_NOT_FOUND",
        "INVOICE_NOT_FOUND",
        "MERCHANT_NOT_FOUND",
        "DEDICATED_ACCOUNT_NOT_FOUND",
        "PRODUCT_NOT_FOUND",
        "PAYMENT_LINK_NOT_FOUND",
    ]
    assert run("PAYMENT_NOT_REFUNDABLE", 7) == [
        "PAYMENT_NOT_REFUNDABLE",
        "PAYMENT_NOT_PENDING",
        "VERIFICATION_NOT_CANCELABLE",
        "CUSTOMER_ALREADY_EXISTS",
        "CUSTOMER_STATUS_CONFLICT",
        "MERCHANT_STATUS_CONFLICT",
        "PRODUCT_ARCHIVED",
    ]
    assert run("CUSTOMER_INSUFFICIENT_BALANCE", 5) == [
        "CUSTOMER_INSUFFICIENT_BALANCE",
        "CUSTOMER_DATA_MISMATCH",
        "TAX_ID_NOT_REGISTERED",
        "DESCRIPTOR_REJECTED",
        "ALIAS_UNAVAILABLE",
    ]
    statuses = [status for _, status, _ in CATALOG]
    assert statuses == sorted(statuses)


@pytest.mark.parametrize(("code", "status", "cls"), CATALOG)
def test_every_code_maps_to_its_class(
    code: str, status: int, cls: type[rayacash.RayaError]
) -> None:
    error = make_error(status, {"error": {"code": code, "message": "Texto.", "data": None}})
    assert type(error) is cls
    assert isinstance(error, rayacash.RayaError)
    assert error.code == code
    assert error.http_status == status
    assert error.message == "Texto."
    assert error.request_id == "req_abc"


def test_error_attributes() -> None:
    body = {
        "error": {
            "code": "PARAMETER_INVALID",
            "message": "amount tiene que ser un número con hasta 2 decimales.",
            "data": {"field": "amount"},
        }
    }
    error = make_error(400, body, {"Retry-After": "3"}, idempotency_key="key-1")
    assert isinstance(error, rayacash.InvalidRequestError)
    assert error.param == "amount"
    assert error.data == {"field": "amount"}
    assert error.json_body == body
    assert error.http_body == json.dumps(body)
    assert error.headers["raya-request-id"] == "req_abc"
    assert error.idempotency_key == "key-1"
    assert error.retry_after == 3.0
    assert error.user_message == error.message
    assert str(error) == (
        "Request req_abc: amount tiene que ser un número con hasta 2 decimales. (PARAMETER_INVALID)"
    )
    assert repr(error) == (
        "InvalidRequestError(message='amount tiene que ser un número con hasta 2 decimales.', "
        "http_status=400, code='PARAMETER_INVALID', request_id='req_abc')"
    )


def test_connected_account_locked_carries_the_reason() -> None:
    # El único de los códigos de apps con data: {"reason": "kyc_required" | "user_blocked"}.
    error = make_error(
        403,
        {
            "error": {
                "code": "CONNECTED_ACCOUNT_LOCKED",
                "message": "La cuenta conectada no puede operar en este momento.",
                "data": {"reason": "kyc_required"},
            }
        },
    )
    assert type(error) is rayacash.PermissionDeniedError
    assert error.data == {"reason": "kyc_required"}
    revoked = make_error(
        401, {"error": {"code": "ACCESS_TOKEN_REVOKED", "message": "x", "data": None}}
    )
    assert type(revoked) is rayacash.AuthenticationError
    assert revoked.data is None


def test_param_is_none_without_field() -> None:
    error = make_error(400, {"error": {"code": "INVALID_JSON", "message": "x", "data": None}})
    assert isinstance(error, rayacash.InvalidRequestError)
    assert error.param is None


def test_payment_not_refundable_with_and_without_reason() -> None:
    with_reason = make_error(
        409,
        {
            "error": {
                "code": "PAYMENT_NOT_REFUNDABLE",
                "message": "x",
                "data": {"status": "succeeded", "reason": "refund_window_expired"},
            }
        },
    )
    assert with_reason.data == {"status": "succeeded", "reason": "refund_window_expired"}
    without = make_error(
        409,
        {
            "error": {
                "code": "PAYMENT_NOT_REFUNDABLE",
                "message": "x",
                "data": {"status": "refunded"},
            }
        },
    )
    assert type(without) is rayacash.ConflictError
    assert without.data == {"status": "refunded"}


def test_verification_not_cancelable_carries_the_status() -> None:
    error = make_error(
        409,
        {
            "error": {
                "code": "VERIFICATION_NOT_CANCELABLE",
                "message": "Solo podés cancelar verificaciones pending o in_progress.",
                "data": {"status": "processing"},
            }
        },
    )
    assert type(error) is rayacash.ConflictError  # no es un IdempotencyError
    assert error.data == {"status": "processing"}


def test_the_sandbox_codes_keep_their_message_and_data() -> None:
    # Los dos del helper del sandbox, con los mensajes literales de la API.
    not_pending = make_error(
        409,
        {
            "error": {
                "code": "PAYMENT_NOT_PENDING",
                "message": "Solo podés simular la transferencia de un pago pendiente.",
                "data": {"status": "expired"},
            }
        },
    )
    assert type(not_pending) is rayacash.ConflictError  # no es un IdempotencyError
    assert not_pending.data == {"status": "expired"}
    message = "Este endpoint solo funciona en un sandbox: usá una credencial de prueba."
    only = make_error(403, {"error": {"code": "SANDBOX_ONLY", "message": message, "data": None}})
    assert type(only) is rayacash.PermissionDeniedError
    assert only.message == message
    assert only.data is None


def test_the_verification_limit_comes_as_rate_limited() -> None:
    # Los topes de Identidad (verificaciones abiertas o por día): data.limit y Retry-After: 3600.
    error = make_error(
        429,
        {"error": {"code": "RATE_LIMITED", "message": "x", "data": {"limit": "daily"}}},
        {"Retry-After": "3600"},
    )
    assert type(error) is rayacash.RateLimitError
    assert error.retry_after == 3600.0
    assert error.data == {"limit": "daily"}


# Los 7 de Raya PSP, con su status, su data y el mensaje literal de la API.
PSP_CODES: list[tuple[str, int, Any, type[rayacash.RayaError]]] = [
    ("PSP_NOT_ACTIVATED", 403, None, rayacash.PermissionDeniedError),
    ("CUSTOMER_NOT_FOUND", 404, None, rayacash.NotFoundError),
    ("CUSTOMER_NOT_FOUND", 404, {"field": "customer"}, rayacash.NotFoundError),
    ("CUSTOMER_ALREADY_EXISTS", 409, {"customer": psp.CUSTOMER_ID}, rayacash.ConflictError),
    (
        "CUSTOMER_STATUS_CONFLICT",
        409,
        {"status": "blocked", "blocked_by": "raya"},
        rayacash.ConflictError,
    ),
    (
        "CUSTOMER_STATUS_CONFLICT",
        409,
        {"status": "verifying", "blocked_by": None},
        rayacash.ConflictError,
    ),
    ("CUSTOMER_INSUFFICIENT_BALANCE", 422, None, rayacash.UnprocessableEntityError),
    # Solo una persona jurídica: su razón social no es la del Registro Nacional de Sociedades.
    ("CUSTOMER_DATA_MISMATCH", 422, {"field": "name"}, rayacash.UnprocessableEntityError),
    ("TAX_ID_NOT_REGISTERED", 422, None, rayacash.UnprocessableEntityError),
]


def test_the_psp_codes_are_in_the_catalog() -> None:
    assert {code for code, _, _, _ in PSP_CODES} == set(psp.ERROR_MESSAGES)
    catalog = {code: (status, cls) for code, status, cls in CATALOG}
    for code, status, _, cls in PSP_CODES:
        assert catalog[code] == (status, cls), code


@pytest.mark.parametrize(("code", "status", "data", "cls"), PSP_CODES)
def test_the_psp_codes_keep_their_message_and_data(
    code: str, status: int, data: Any, cls: type[rayacash.RayaError]
) -> None:
    message = psp.ERROR_MESSAGES[code]
    error = make_error(status, {"error": {"code": code, "message": message, "data": data}})
    assert type(error) is cls  # un 409 de Raya PSP no es un IdempotencyError
    assert error.code == code
    assert error.message == message
    assert error.data == data
    if isinstance(error, rayacash.InvalidRequestError):
        assert error.param == (data or {}).get("field")


# Los 2 del Facturador, con su status, su data y el mensaje literal de la API: data.reason dice por
# qué el Facturador no está listo.
FACTURADOR_CODES: list[tuple[str, int, Any, type[rayacash.RayaError]]] = [
    *(
        ("FACTURADOR_NOT_READY", 403, {"reason": reason}, rayacash.PermissionDeniedError)
        for reason in facturador.NOT_READY_REASONS
    ),
    ("INVOICE_NOT_FOUND", 404, None, rayacash.NotFoundError),
]


def test_the_facturador_codes_are_in_the_catalog() -> None:
    assert {code for code, _, _, _ in FACTURADOR_CODES} == set(facturador.ERROR_MESSAGES)
    catalog = {code: (status, cls) for code, status, cls in CATALOG}
    for code, status, _, cls in FACTURADOR_CODES:
        assert catalog[code] == (status, cls), code


@pytest.mark.parametrize(("code", "status", "data", "cls"), FACTURADOR_CODES)
def test_the_facturador_codes_keep_their_message_and_data(
    code: str, status: int, data: Any, cls: type[rayacash.RayaError]
) -> None:
    message = facturador.ERROR_MESSAGES[code]
    error = make_error(status, {"error": {"code": code, "message": message, "data": data}})
    assert type(error) is cls
    assert error.code == code
    assert error.message == message
    assert error.data == data
    if code == "FACTURADOR_NOT_READY":
        assert error.data is not None
        assert error.data["reason"] in facturador.NOT_READY_REASONS
    else:
        assert isinstance(error, rayacash.InvalidRequestError)  # NotFoundError lo es
        assert error.param is None


def test_an_unknown_not_ready_reason_passes() -> None:
    # La API puede sumar motivos: el error es el mismo y el motivo llega tal cual.
    error = make_error(
        403,
        {
            "error": {
                "code": "FACTURADOR_NOT_READY",
                "message": facturador.ERROR_MESSAGES["FACTURADOR_NOT_READY"],
                "data": {"reason": "nuevo_motivo"},
            }
        },
    )
    assert type(error) is rayacash.PermissionDeniedError
    assert error.data == {"reason": "nuevo_motivo"}


# Los 2 de las claves restringidas, con el mensaje literal de la API (publicapi/errors.py):
# API_KEY_IP_NOT_ALLOWED trae la IP que vio la API en data.ip (o data None, si no la pudo
# determinar) y API_KEY_DESTINATION_NOT_ALLOWED, data None. La IP es de documentación.
RESTRICTED_KEY_MESSAGES = {
    "API_KEY_IP_NOT_ALLOWED": (
        "Esta clave de API no acepta requests desde esta IP. Revisá sus IPs permitidas en "
        "Developers › API Keys."
    ),
    "API_KEY_DESTINATION_NOT_ALLOWED": (
        "Esta clave de API solo puede transferir a cuentas del mismo titular."
    ),
}
RESTRICTED_KEY_CODES: list[tuple[str, int, Any, type[rayacash.RayaError]]] = [
    ("API_KEY_IP_NOT_ALLOWED", 403, {"ip": "203.0.113.7"}, rayacash.PermissionDeniedError),
    ("API_KEY_IP_NOT_ALLOWED", 403, None, rayacash.PermissionDeniedError),
    ("API_KEY_DESTINATION_NOT_ALLOWED", 403, None, rayacash.PermissionDeniedError),
]


def test_the_restricted_key_codes_are_in_the_catalog() -> None:
    assert {code for code, _, _, _ in RESTRICTED_KEY_CODES} == set(RESTRICTED_KEY_MESSAGES)
    catalog = {code: (status, cls) for code, status, cls in CATALOG}
    for code, status, _, cls in RESTRICTED_KEY_CODES:
        assert catalog[code] == (status, cls), code


@pytest.mark.parametrize(("code", "status", "data", "cls"), RESTRICTED_KEY_CODES)
def test_the_restricted_key_codes_keep_their_message_and_data(
    code: str, status: int, data: Any, cls: type[rayacash.RayaError]
) -> None:
    message = RESTRICTED_KEY_MESSAGES[code]
    error = make_error(status, {"error": {"code": code, "message": message, "data": data}})
    assert type(error) is cls
    assert error.code == code
    assert error.http_status == status
    assert error.message == message
    assert error.data == data
    assert error.retry_after is None


# Los 5 que cierran el bloque 403, con el mensaje literal de la API:
# ACCOUNT_DESTINATION_NOT_ALLOWED (la cuenta solo puede transferir al mismo titular, con cualquier
# clave), PAYOUTS_NOT_ACTIVATED (crear un payout sin los payouts activados en la cuenta),
# TRANSFERS_NOT_ENABLED (crear una transferencia sin las transferencias por API habilitadas en la
# cuenta: vienen deshabilitadas y se piden a soporte@raya.cash), BUSINESS_NAME_REQUIRED (crear lo
# que cobra, como un pago o un link, sin nombre comercial) y CONNECTED_ACCOUNT_NAME_REQUIRED (un
# pago de Raya Connect para una cuenta conectada sin el suyo). Los textos de estos dos van sin
# punto final, como los manda la API. Van con data None, salvo BUSINESS_NAME_REQUIRED, que trae
# data.missing.
LAST_403_MESSAGES = {
    "ACCOUNT_DESTINATION_NOT_ALLOWED": (
        "Tu cuenta solo puede transferir a cuentas del mismo titular."
    ),
    "PAYOUTS_NOT_ACTIVATED": (
        "Los payouts todavía no están activados para tu cuenta. Activalos o mirá el estado de tu "
        "solicitud en Negocios › Connect › Transferencias."
    ),
    "TRANSFERS_NOT_ENABLED": (
        "Las transferencias por API no están habilitadas para tu cuenta. Escribinos a "
        "soporte@raya.cash para habilitarlas."
    ),
    "BUSINESS_NAME_REQUIRED": links.BUSINESS_NAME_REQUIRED_MESSAGE,
    "CONNECTED_ACCOUNT_NAME_REQUIRED": (
        "La cuenta conectada tiene que configurar su nombre comercial en "
        "'https://raya.cash/dashboard/settings/business' para recibir pagos"
    ),
}


def test_the_last_403_codes_are_in_the_catalog() -> None:
    catalog = {code: (status, cls) for code, status, cls in CATALOG}
    for code in LAST_403_MESSAGES:
        assert catalog[code] == (403, rayacash.PermissionDeniedError), code


@pytest.mark.parametrize("code", list(LAST_403_MESSAGES))
def test_the_last_403_codes_keep_their_message_and_data(code: str) -> None:
    message = LAST_403_MESSAGES[code]
    data = links.BUSINESS_NAME_REQUIRED_DATA if code == "BUSINESS_NAME_REQUIRED" else None
    body = {"error": {"code": code, "message": message, "data": data}}
    error = make_error(403, body, idempotency_key="key-403")
    assert type(error) is rayacash.PermissionDeniedError
    assert error.code == code
    assert error.http_status == 403
    assert error.message == message
    assert error.data == data
    assert error.idempotency_key == "key-403"
    assert error.retry_after is None
    # Un 403 no cambia con otro intento: el SDK no lo reintenta.
    assert _retry.should_retry_response(403, error.code, error.retry_after) is False


# Los 3 de los merchants, con su status, su data y el mensaje literal de la API:
# MERCHANT_NOT_FOUND sin data (retrieve y las escrituras) o con data.field en merchant
# (payments.create), MERCHANT_STATUS_CONFLICT con el estado (status y deactivated_by) y
# DESCRIPTOR_REJECTED con data.field en descriptor.
MERCHANT_CODES: list[tuple[str, int, Any, type[rayacash.RayaError]]] = [
    ("MERCHANT_NOT_FOUND", 404, None, rayacash.NotFoundError),
    ("MERCHANT_NOT_FOUND", 404, {"field": "merchant"}, rayacash.NotFoundError),
    (
        "MERCHANT_STATUS_CONFLICT",
        409,
        {"status": "inactive", "deactivated_by": "account"},
        rayacash.ConflictError,
    ),
    (
        "MERCHANT_STATUS_CONFLICT",
        409,
        {"status": "inactive", "deactivated_by": "raya"},
        rayacash.ConflictError,
    ),
    ("DESCRIPTOR_REJECTED", 422, {"field": "descriptor"}, rayacash.UnprocessableEntityError),
]


def test_the_merchant_codes_are_in_the_catalog() -> None:
    assert {code for code, _, _, _ in MERCHANT_CODES} == set(merchants.ERROR_MESSAGES)
    catalog = {code: (status, cls) for code, status, cls in CATALOG}
    for code, status, _, cls in MERCHANT_CODES:
        assert catalog[code] == (status, cls), code


@pytest.mark.parametrize(("code", "status", "data", "cls"), MERCHANT_CODES)
def test_the_merchant_codes_keep_their_message_and_data(
    code: str, status: int, data: Any, cls: type[rayacash.RayaError]
) -> None:
    message = merchants.ERROR_MESSAGES[code]
    error = make_error(status, {"error": {"code": code, "message": message, "data": data}})
    assert type(error) is cls  # MERCHANT_STATUS_CONFLICT no es un IdempotencyError
    assert error.code == code
    assert error.http_status == status
    assert error.message == message
    assert error.data == data
    assert error.retry_after is None
    if isinstance(error, rayacash.InvalidRequestError):  # NotFoundError lo es
        assert error.param == (data or {}).get("field")


def test_bank_unavailable_of_a_merchant_carries_its_retry_after() -> None:
    # Crear un merchant o cambiar su descriptor sin respuesta del banco: Retry-After: 120, más de
    # lo que el SDK espera (no lo reintenta), y el error lo trae para reprogramar.
    error = make_error(
        503,
        {"error": {"code": "BANK_UNAVAILABLE", "message": "x", "data": None}},
        {"Retry-After": "120"},
        idempotency_key="alta-1",
    )
    assert type(error) is rayacash.APIError
    assert error.retry_after == 120.0
    assert error.idempotency_key == "alta-1"
    assert error.http_status is not None
    assert _retry.should_retry_response(error.http_status, error.code, error.retry_after) is False
    # Con 60 s o menos sí se reintenta: el 120 es lo que evita tres altas por un corte del banco.
    assert _retry.should_retry_response(503, "BANK_UNAVAILABLE", 60.0) is True


# Los 2 de las cuentas dedicadas, con su status, su data y el mensaje literal de la API:
# DEDICATED_ACCOUNT_NOT_FOUND sin data (una cuenta ajena, inexistente o un CVU mal formado) y
# ALIAS_UNAVAILABLE con data.field en alias (el alias pedido está en uso o no está disponible).
DEDICATED_ACCOUNT_CODES: list[tuple[str, int, Any, type[rayacash.RayaError]]] = [
    ("DEDICATED_ACCOUNT_NOT_FOUND", 404, None, rayacash.NotFoundError),
    ("ALIAS_UNAVAILABLE", 422, {"field": "alias"}, rayacash.UnprocessableEntityError),
]


def test_the_dedicated_account_codes_are_in_the_catalog() -> None:
    assert {code for code, _, _, _ in DEDICATED_ACCOUNT_CODES} == set(dedicated.ERROR_MESSAGES)
    catalog = {code: (status, cls) for code, status, cls in CATALOG}
    for code, status, _, cls in DEDICATED_ACCOUNT_CODES:
        assert catalog[code] == (status, cls), code


@pytest.mark.parametrize(("code", "status", "data", "cls"), DEDICATED_ACCOUNT_CODES)
def test_the_dedicated_account_codes_keep_their_message_and_data(
    code: str, status: int, data: Any, cls: type[rayacash.RayaError]
) -> None:
    message = dedicated.ERROR_MESSAGES[code]
    body = {"error": {"code": code, "message": message, "data": data}}
    error = make_error(status, body, idempotency_key="cuenta-1")
    assert type(error) is cls
    assert error.code == code
    assert error.http_status == status
    assert error.message == message
    assert error.data == data
    assert error.idempotency_key == "cuenta-1"
    assert error.retry_after is None
    # Ninguno cambia con otro intento: el SDK no los reintenta.
    assert _retry.should_retry_response(status, error.code, error.retry_after) is False
    if isinstance(error, rayacash.InvalidRequestError):  # NotFoundError lo es
        assert error.param is None


# Los 3 de los links de pago, con su status, su data y el mensaje literal de la API:
# PRODUCT_NOT_FOUND sin data (con el id en la ruta) o con data.field (un ítem del link que estás
# creando), PAYMENT_LINK_NOT_FOUND sin data y PRODUCT_ARCHIVED con data.field.
PAYMENT_LINK_CODES: list[tuple[str, int, Any, type[rayacash.RayaError]]] = [
    ("PRODUCT_NOT_FOUND", 404, None, rayacash.NotFoundError),
    ("PRODUCT_NOT_FOUND", 404, {"field": "items[0].product"}, rayacash.NotFoundError),
    ("PAYMENT_LINK_NOT_FOUND", 404, None, rayacash.NotFoundError),
    ("PRODUCT_ARCHIVED", 409, {"field": "items[0].product"}, rayacash.ConflictError),
]


def test_the_payment_link_codes_are_in_the_catalog() -> None:
    assert {code for code, _, _, _ in PAYMENT_LINK_CODES} == set(links.ERROR_MESSAGES)
    catalog = {code: (status, cls) for code, status, cls in CATALOG}
    for code, status, _, cls in PAYMENT_LINK_CODES:
        assert catalog[code] == (status, cls), code


@pytest.mark.parametrize(("code", "status", "data", "cls"), PAYMENT_LINK_CODES)
def test_the_payment_link_codes_keep_their_message_and_data(
    code: str, status: int, data: Any, cls: type[rayacash.RayaError]
) -> None:
    message = links.ERROR_MESSAGES[code]
    body = {"error": {"code": code, "message": message, "data": data}}
    error = make_error(status, body, idempotency_key="link-1")
    assert type(error) is cls  # PRODUCT_ARCHIVED no es un IdempotencyError
    assert error.code == code
    assert error.http_status == status
    assert error.message == message
    assert error.data == data
    assert error.idempotency_key == "link-1"
    assert error.retry_after is None
    # Ninguno cambia con otro intento: el SDK no los reintenta.
    assert _retry.should_retry_response(status, error.code, error.retry_after) is False
    if isinstance(error, rayacash.InvalidRequestError):  # NotFoundError lo es
        assert error.param == (data or {}).get("field")


@pytest.mark.parametrize("limit", list(links.LIMIT_MESSAGES))
def test_the_payment_link_limits_come_as_limit_exceeded(limit: str) -> None:
    # El LIMIT_EXCEEDED de siempre, con cuál es en data.limit y cuánto vale en data.max.
    data = {"limit": limit, "max": 500}
    message = links.LIMIT_MESSAGES[limit]
    error = make_error(422, {"error": {"code": "LIMIT_EXCEEDED", "message": message, "data": data}})
    assert type(error) is rayacash.UnprocessableEntityError
    assert (error.code, error.message, error.data) == ("LIMIT_EXCEEDED", message, data)
    assert _retry.should_retry_response(422, error.code, error.retry_after) is False


@pytest.mark.parametrize(
    ("status", "code", "cls"),
    [
        (422, "NEW_BUSINESS_RULE", rayacash.UnprocessableEntityError),
        (409, "NEW_CONFLICT", rayacash.ConflictError),
        (409, "IDEMPOTENCY_KEY_NEW", rayacash.IdempotencyError),
        (418, "TEAPOT", rayacash.InvalidRequestError),
        (410, "GONE", rayacash.InvalidRequestError),
        (599, "WEIRD", rayacash.APIError),
        (302, "MOVED", rayacash.APIError),
    ],
)
def test_unknown_codes_follow_the_http_status(
    status: int, code: str, cls: type[rayacash.RayaError]
) -> None:
    error = make_error(status, {"error": {"code": code, "message": "x", "data": None}})
    assert type(error) is cls
    assert error.code == code


@pytest.mark.parametrize(
    ("status", "body", "cls", "code"),
    [
        (502, "<html>Bad gateway</html>", rayacash.APIError, "INTERNAL_ERROR"),
        (504, "", rayacash.APIError, "INTERNAL_ERROR"),
        (408, "timeout", rayacash.APIError, "INTERNAL_ERROR"),
        (429, "<html>Cloudflare</html>", rayacash.RateLimitError, "RATE_LIMITED"),
        (404, "<h1>Not Found</h1>", rayacash.NotFoundError, "INVALID_RESPONSE"),
        (403, {"detail": "CSRF"}, rayacash.PermissionDeniedError, "INVALID_RESPONSE"),
        (400, {"error": "texto"}, rayacash.InvalidRequestError, "INVALID_RESPONSE"),
        (500, ["no", "es", "un", "objeto"], rayacash.APIError, "INTERNAL_ERROR"),
    ],
)
def test_responses_without_the_error_object(
    status: int, body: Any, cls: type[rayacash.RayaError], code: str
) -> None:
    error = make_error(status, body)
    assert type(error) is cls
    assert error.code == code
    assert error.message  # siempre hay un mensaje en castellano
    assert error.data is None


@pytest.mark.parametrize(
    ("status", "cls", "code"),
    [
        (500, rayacash.APIError, "INTERNAL_ERROR"),
        (429, rayacash.RateLimitError, "RATE_LIMITED"),
        (400, rayacash.InvalidRequestError, "INVALID_RESPONSE"),
    ],
)
def test_error_bodies_too_deep_to_read(
    status: int,
    cls: type[rayacash.RayaError],
    code: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Como cualquier body que no se puede leer (antes salía un RecursionError). El RecursionError
    # es simulado: cuántos niveles lee json depende de la versión y de la plataforma.
    def too_deep(*args: object, **kwargs: object) -> NoReturn:
        raise RecursionError("maximum recursion depth exceeded while decoding a JSON array")

    monkeypatch.setattr(json, "loads", too_deep)
    body = '{"error":{"code":"X","data":[[[]]]}}'
    error = make_error(status, body)
    assert type(error) is cls
    assert error.code == code
    assert error.json_body is None
    assert error.http_body == body
    assert error.request_id == "req_abc"


def test_a_deep_error_body_never_raises_recursion_error() -> None:
    # Desde 3.14, json mide la pila real, así que leer 100 000 niveles depende de la plataforma (en
    # el runner de GitHub los lee). Lo que lee conserva su código, como en Node; lo que no, lleva
    # el de respaldo.
    body = '{"error":{"code":"X","data":' + "[" * 100_000 + "]" * 100_000 + "}}"
    try:
        json.loads(body)
        expected = "X"
    except RecursionError:
        expected = "INTERNAL_ERROR"
    error = make_error(500, body)
    assert type(error) is rayacash.APIError
    assert error.code == expected
    assert error.http_body == body


def test_message_falls_back_when_code_is_missing() -> None:
    error = make_error(500, {"error": {"message": "Algo falló.", "data": {"x": 1}}})
    assert error.code == "INTERNAL_ERROR"
    assert error.message == "Algo falló."
    assert error.data == {"x": 1}


def test_str_without_request_id_or_code() -> None:
    assert str(rayacash.RayaError("Hola")) == "Hola"
    assert str(rayacash.RayaError()) == "<sin mensaje>"
    assert str(rayacash.RayaError("Hola", code="X")) == "Hola (X)"


def test_connection_and_signature_errors() -> None:
    error = rayacash.APIConnectionError("Sin red.", code="NETWORK_ERROR", should_retry=True)
    assert error.should_retry is True
    assert error.http_status is None
    signature = rayacash.SignatureVerificationError("Mala firma.", "t=1,v1=x", "{}")
    assert signature.sig_header == "t=1,v1=x"
    assert signature.http_body == "{}"
    assert signature.code is None


def test_errors_survive_pickle() -> None:
    error = pickle.loads(pickle.dumps(rayacash.APIError("Falló.")))
    assert isinstance(error, rayacash.APIError)
    assert error.message == "Falló."

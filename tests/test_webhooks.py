from __future__ import annotations

import json
from typing import Any

import pytest
from typing_extensions import get_args

import rayacash
from rayacash import _webhook
from tests import fixtures_dedicated_accounts as dedicated
from tests import fixtures_facturador as facturador
from tests import fixtures_payment_links as links
from tests import fixtures_psp as psp
from tests.fixtures import (
    EVENT_PAYMENT_SUCCEEDED,
    WEBHOOK_OLD_SECRET,
    WEBHOOK_OLD_SIGNATURE,
    WEBHOOK_SECRET,
    WEBHOOK_SIGNATURE,
    WEBHOOK_TEST_BODY,
    WEBHOOK_TEST_TIMESTAMP,
)
from tests.fixtures_identity import (
    EVENT_VERIFICATION_CANCELED,
    EVENT_VERIFICATION_VERIFIED,
    VERIFICATION_DECLINED,
    VERIFICATION_PENDING,
)
from tests.fixtures_sandbox import EVENT_SANDBOX_PAYMENT_SUCCEEDED

T = WEBHOOK_TEST_TIMESTAMP
HEADER = f"t={T},v1={WEBHOOK_SIGNATURE}"
verify = rayacash.WebhookSignature.verify_header


@pytest.fixture(autouse=True)
def frozen_clock(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_webhook, "_now", lambda: float(T))


def test_published_vectors() -> None:
    assert (
        rayacash.WebhookSignature.compute_signature(WEBHOOK_TEST_BODY, WEBHOOK_SECRET, T)
        == WEBHOOK_SIGNATURE
    )
    assert (
        rayacash.WebhookSignature.compute_signature(WEBHOOK_TEST_BODY, WEBHOOK_OLD_SECRET, T)
        == WEBHOOK_OLD_SIGNATURE
    )
    assert verify(WEBHOOK_TEST_BODY, HEADER, WEBHOOK_SECRET) is True


def test_the_api_md_vector_with_a_real_clock(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_webhook, "_now", lambda: 2_000_000_000.0)
    # El t del vector es viejo: para probarlo, la doc pide saltear el chequeo de los 5 minutos.
    assert verify(WEBHOOK_TEST_BODY, HEADER, WEBHOOK_SECRET, tolerance=None) is True
    with pytest.raises(rayacash.SignatureVerificationError, match="de tu reloj"):
        verify(WEBHOOK_TEST_BODY, HEADER, WEBHOOK_SECRET)


def test_rotation_sends_two_signatures() -> None:
    header = f"t={T},v1={WEBHOOK_SIGNATURE},v1={WEBHOOK_OLD_SIGNATURE}"
    assert verify(WEBHOOK_TEST_BODY, header, WEBHOOK_SECRET)
    assert verify(WEBHOOK_TEST_BODY, header, WEBHOOK_OLD_SECRET)
    with pytest.raises(rayacash.SignatureVerificationError, match="no coincide"):
        verify(WEBHOOK_TEST_BODY, header, "whsec_otro")


@pytest.mark.parametrize(
    "header",
    [
        f"t={T}, v1={WEBHOOK_SIGNATURE}",
        f" v1={WEBHOOK_SIGNATURE} , t={T} ",
        f"t={T},v0=abc,v1={WEBHOOK_SIGNATURE},extra",
        f"t={T},v1={WEBHOOK_SIGNATURE.upper()}",
        f"t=,t={T},v1=no-es-hex,v1={WEBHOOK_SIGNATURE}",
    ],
)
def test_lenient_header_parsing(header: str) -> None:
    assert verify(WEBHOOK_TEST_BODY, header, WEBHOOK_SECRET)


@pytest.mark.parametrize(
    ("header", "message"),
    [
        (None, "Falta el header"),
        ("", "Falta el header"),
        ("   ", "Falta el header"),
        (f"v1={WEBHOOK_SIGNATURE}", "No pudimos leer t"),
        (f"t=abc,v1={WEBHOOK_SIGNATURE}", "No pudimos leer t"),
        (f"t=１７００,v1={WEBHOOK_SIGNATURE}", "No pudimos leer t"),
        (f"t={'9' * 30},v1={WEBHOOK_SIGNATURE}", "No pudimos leer t"),
        (f"t={T}", "no trae firmas v1"),
        (f"t={T},v1=", "no trae firmas v1"),
        (f"t={T},v1={'0' * 64}", "no coincide"),
        (f"t={T + 1},v1={WEBHOOK_SIGNATURE}", "no coincide"),
    ],
)
def test_invalid_headers(header: str | None, message: str) -> None:
    with pytest.raises(rayacash.SignatureVerificationError, match=message) as info:
        verify(WEBHOOK_TEST_BODY, header, WEBHOOK_SECRET)
    assert info.value.sig_header == header
    assert info.value.http_body == WEBHOOK_TEST_BODY.decode()


def test_tampered_body() -> None:
    with pytest.raises(rayacash.SignatureVerificationError, match="body crudo"):
        verify(
            WEBHOOK_TEST_BODY.replace(b"webhook.test", b"payment.succeeded"), HEADER, WEBHOOK_SECRET
        )


@pytest.mark.parametrize("skew", [-300, 300, -1, 1])
def test_tolerance_inside(monkeypatch: pytest.MonkeyPatch, skew: int) -> None:
    monkeypatch.setattr(_webhook, "_now", lambda: float(T + skew))
    assert verify(WEBHOOK_TEST_BODY, HEADER, WEBHOOK_SECRET)


@pytest.mark.parametrize("skew", [-301, 301, 3600])
def test_tolerance_is_symmetric(monkeypatch: pytest.MonkeyPatch, skew: int) -> None:
    monkeypatch.setattr(_webhook, "_now", lambda: float(T + skew))
    with pytest.raises(rayacash.SignatureVerificationError, match="300 s"):
        verify(WEBHOOK_TEST_BODY, HEADER, WEBHOOK_SECRET)
    assert verify(WEBHOOK_TEST_BODY, HEADER, WEBHOOK_SECRET, tolerance=None)
    assert verify(WEBHOOK_TEST_BODY, HEADER, WEBHOOK_SECRET, tolerance=0)
    assert verify(WEBHOOK_TEST_BODY, HEADER, WEBHOOK_SECRET, tolerance=4000)


def test_payload_forms() -> None:
    text = WEBHOOK_TEST_BODY.decode()
    assert verify(text, HEADER, WEBHOOK_SECRET)
    assert verify(bytearray(WEBHOOK_TEST_BODY), HEADER, WEBHOOK_SECRET)
    assert verify(memoryview(WEBHOOK_TEST_BODY), HEADER, WEBHOOK_SECRET)
    with pytest.raises(TypeError, match="body crudo"):
        verify({"id": "evt_test"}, HEADER, WEBHOOK_SECRET)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("kwargs", "error"),
    [
        ({"secret": ""}, ValueError),
        ({"secret": None}, TypeError),
        ({"tolerance": -1}, ValueError),
        ({"tolerance": float("nan")}, ValueError),
        ({"tolerance": "300"}, TypeError),
        ({"header": b"t=1,v1=x"}, TypeError),
    ],
)
def test_programming_errors(kwargs: dict[str, object], error: type[Exception]) -> None:
    arguments: dict[str, object] = {
        "header": HEADER,
        "secret": WEBHOOK_SECRET,
        "tolerance": 300,
        **kwargs,
    }
    with pytest.raises(error):
        verify(WEBHOOK_TEST_BODY, **arguments)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "tolerance",
    [-1, -0.5, float("-inf"), float("nan"), pytest.param(-(10**400), id="-10**400")],
)
def test_tolerance_is_zero_or_more(monkeypatch: pytest.MonkeyPatch, tolerance: float) -> None:
    # NaN apagaba en silencio el chequeo del reloj, que es la protección contra reenvíos. Un int
    # negativo que no entra en un float también es negativo (no un OverflowError).
    monkeypatch.setattr(_webhook, "_now", lambda: float(T + 10**6))
    with pytest.raises(
        ValueError, match=r"^tolerance tiene que ser un número de segundos, 0 o más\.$"
    ):
        verify(WEBHOOK_TEST_BODY, HEADER, WEBHOOK_SECRET, tolerance=tolerance)


def test_infinite_tolerance_is_accepted(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_webhook, "_now", lambda: float(T + 10**9))
    assert verify(WEBHOOK_TEST_BODY, HEADER, WEBHOOK_SECRET, tolerance=float("inf"))


def test_construct_event() -> None:
    body = json.dumps(EVENT_PAYMENT_SUCCEEDED).encode()
    header = rayacash.WebhookSignature.generate_header(body, WEBHOOK_SECRET)
    assert (
        header == f"t={T},v1={rayacash.WebhookSignature.compute_signature(body, WEBHOOK_SECRET, T)}"
    )
    event = rayacash.Webhook.construct_event(body, header, WEBHOOK_SECRET)
    assert type(event) is rayacash.Event
    assert event.id == "evt_4mQ8sT2vX7bN1kR5wZ9cH3jL"
    assert event.type == "payment.succeeded"
    assert type(event.data.object) is rayacash.Payment
    assert event.data.object.status == "succeeded"


def test_construct_event_from_a_sandbox() -> None:
    # Un payment.succeeded de un sandbox, firmado: la firma es la misma y livemode viene en false.
    body = json.dumps(EVENT_SANDBOX_PAYMENT_SUCCEEDED).encode()
    header = rayacash.WebhookSignature.generate_header(body, WEBHOOK_SECRET)
    event = rayacash.Webhook.construct_event(body, header, WEBHOOK_SECRET)
    assert type(event) is rayacash.Event
    assert event.livemode is False
    assert type(event.data.object) is rayacash.Payment
    assert event.data.object.bank_transfer.alias == "sandbox.no.transferir"
    assert event.to_dict() == EVENT_SANDBOX_PAYMENT_SUCCEEDED


def test_construct_event_test_and_unknown_types() -> None:
    event = rayacash.Webhook.construct_event(WEBHOOK_TEST_BODY, HEADER, WEBHOOK_SECRET)
    assert event.type == "webhook.test"
    body = json.dumps(
        {
            "id": "evt_x",
            "object": "event",
            "type": "algo.nuevo",
            "data": {"object": {"object": "nuevo"}},
        }
    )
    event = rayacash.Webhook.construct_event(
        body, rayacash.WebhookSignature.generate_header(body, WEBHOOK_SECRET), WEBHOOK_SECRET
    )
    assert event["type"] == "algo.nuevo"  # un tipo que el SDK todavía no conoce
    assert type(event.data.object) is rayacash.RayaObject


def test_construct_event_rejects_bad_signatures_before_parsing() -> None:
    with pytest.raises(rayacash.SignatureVerificationError):
        rayacash.Webhook.construct_event(b"no es json", HEADER, WEBHOOK_SECRET)


def test_construct_event_needs_a_json_object() -> None:
    body = b"[1, 2]"
    with pytest.raises(ValueError, match="objeto JSON"):
        rayacash.Webhook.construct_event(
            body, rayacash.WebhookSignature.generate_header(body, WEBHOOK_SECRET), WEBHOOK_SECRET
        )


@pytest.mark.parametrize(
    "body",
    [
        b"no es json",
        # Más niveles de los que Python puede recorrer: al leer el JSON (100.000) o al armar
        # el evento (1200). Antes salía un RecursionError.
        b'{"object":"event","data":' + b"[" * 100_000 + b"]" * 100_000 + b"}",
        b'{"object":"event","data":' + b"[" * 1200 + b"]" * 1200 + b"}",
    ],
    ids=["invalid", "deep-json", "deep-event"],
)
def test_construct_event_with_unreadable_json(body: bytes) -> None:
    header = rayacash.WebhookSignature.generate_header(body, WEBHOOK_SECRET)
    with pytest.raises(json.JSONDecodeError):
        rayacash.Webhook.construct_event(body, header, WEBHOOK_SECRET)


@pytest.mark.parametrize(
    "body",
    [
        b'{"id":"evt_\xff","object":"event"}',
        # Un surrogate codificado (ED A0 80) no es UTF-8, y UTF-16 o UTF-32 tampoco: json.loads()
        # de los bytes los aceptaba. Node.js y PHP, no.
        b'{"id":"evt_\xed\xa0\x80","object":"event"}',
        '{"id":"evt_x","object":"event"}'.encode("utf-16"),
        '{"id":"evt_x","object":"event"}'.encode("utf-16-le"),
        '{"id":"evt_x","object":"event"}'.encode("utf-32"),
    ],
    ids=["invalid-utf8", "surrogate", "utf16-bom", "utf16le", "utf32"],
)
def test_construct_event_needs_utf8(body: bytes) -> None:
    # Los dos son ValueError: lo que no es UTF-8, UnicodeDecodeError; los NUL de UTF-16 sin BOM
    # (que sí es UTF-8), el JSONDecodeError de un JSON inválido.
    header = rayacash.WebhookSignature.generate_header(body, WEBHOOK_SECRET)
    with pytest.raises((UnicodeDecodeError, json.JSONDecodeError)):
        rayacash.Webhook.construct_event(body, header, WEBHOOK_SECRET)


def test_construct_event_accepts_a_utf8_bom() -> None:
    body = b'\xef\xbb\xbf{"id":"evt_x","object":"event"}'
    header = rayacash.WebhookSignature.generate_header(body, WEBHOOK_SECRET)
    assert rayacash.Webhook.construct_event(body, header, WEBHOOK_SECRET).id == "evt_x"


def test_generate_header_with_explicit_timestamp() -> None:
    header = rayacash.WebhookSignature.generate_header(
        WEBHOOK_TEST_BODY, WEBHOOK_SECRET, timestamp=T
    )
    assert header == HEADER
    bad_timestamps: list[Any] = [-1, True, 1.5]
    for bad in bad_timestamps:
        with pytest.raises(ValueError, match="timestamp"):
            rayacash.WebhookSignature.generate_header(
                WEBHOOK_TEST_BODY, WEBHOOK_SECRET, timestamp=bad
            )


# --- Identidad: los eventos identity.verification.* ---------------------------------------------

IDENTITY_EVENTS: list[tuple[str, dict[str, Any]]] = [
    ("identity.verification.verified", EVENT_VERIFICATION_VERIFIED["data"]["object"]),
    ("identity.verification.declined", VERIFICATION_DECLINED),
    (
        "identity.verification.expired",
        {**VERIFICATION_PENDING, "status": "expired", "completed_at": "2026-10-25T18:00:00Z"},
    ),
    ("identity.verification.canceled", EVENT_VERIFICATION_CANCELED["data"]["object"]),
]


@pytest.mark.parametrize(
    ("event_type", "verification"), IDENTITY_EVENTS, ids=[name for name, _ in IDENTITY_EVENTS]
)
def test_construct_event_with_an_identity_verification(
    event_type: str, verification: dict[str, Any]
) -> None:
    data = {**EVENT_VERIFICATION_VERIFIED, "type": event_type, "data": {"object": verification}}
    body = json.dumps(data).encode()
    header = rayacash.WebhookSignature.generate_header(body, WEBHOOK_SECRET)
    event = rayacash.Webhook.construct_event(body, header, WEBHOOK_SECRET)
    assert type(event) is rayacash.Event
    assert event.type == event_type
    assert type(event.data.object) is rayacash.IdentityVerification
    assert event.data.object.status == event_type.rsplit(".", 1)[1]
    assert event.data.object.person is None  # los eventos nunca traen person
    assert event.to_dict() == data


def test_event_type_lists_the_identity_events() -> None:
    names = get_args(rayacash.EventType)
    assert [name for name in names if name.startswith("identity.")] == [
        name for name, _ in IDENTITY_EVENTS
    ]
    # Antes de los invoice.* (Facturador), de los psp.* (Raya PSP), de webhook.test y de los
    # checkout.* legacy, que van al final.
    canceled = names.index("identity.verification.canceled")
    assert canceled + 1 == names.index("invoice.issued")
    assert canceled < names.index("psp.customer.activated") < names.index("webhook.test")


# --- Facturador: los eventos invoice.* ----------------------------------------------------------

# Los 3 tipos, en el orden del catálogo de la API (webhooks/events.py, grupo «Facturador», antes del
# de Raya PSP), con la factura de cada uno.
INVOICE_EVENTS: list[tuple[str, dict[str, Any]]] = [
    ("invoice.issued", facturador.INVOICE_ISSUED),
    ("invoice.rejected", facturador.INVOICE_REJECTED),
    ("invoice.failed", facturador.INVOICE_FAILED),
]


@pytest.mark.parametrize(
    ("event_type", "invoice"), INVOICE_EVENTS, ids=[name for name, _ in INVOICE_EVENTS]
)
def test_construct_event_with_an_invoice(event_type: str, invoice: dict[str, Any]) -> None:
    data = {**facturador.EVENT_INVOICE_ISSUED, "type": event_type, "data": {"object": invoice}}
    body = json.dumps(data).encode()
    header = rayacash.WebhookSignature.generate_header(body, WEBHOOK_SECRET)
    event = rayacash.Webhook.construct_event(body, header, WEBHOOK_SECRET)
    assert type(event) is rayacash.Event
    assert event.type == event_type
    assert type(event.data.object) is rayacash.Invoice
    # El status de la factura es el del evento: issued, rejected o failed.
    assert event.data.object.status == event_type.rsplit(".", 1)[1]
    assert event.to_dict() == data


def test_an_issued_invoice_event_brings_the_cae() -> None:
    body = json.dumps(facturador.EVENT_INVOICE_ISSUED).encode()
    header = rayacash.WebhookSignature.generate_header(body, WEBHOOK_SECRET)
    event = rayacash.Webhook.construct_event(body, header, WEBHOOK_SECRET)
    invoice = event.data.object
    assert isinstance(invoice, rayacash.Invoice)
    assert (invoice.point_of_sale, invoice.number, invoice.cae) == (5, 1234, facturador.CAE)
    assert event.livemode is True  # el Facturador emite solo en tu cuenta real


def test_rejected_and_failed_invoice_events_bring_the_reason() -> None:
    for event_data, code in (
        (facturador.EVENT_INVOICE_REJECTED, "arca_rejected"),
        (facturador.EVENT_INVOICE_FAILED, "not_issued"),
    ):
        body = json.dumps(event_data).encode()
        header = rayacash.WebhookSignature.generate_header(body, WEBHOOK_SECRET)
        invoice = rayacash.Webhook.construct_event(body, header, WEBHOOK_SECRET).data.object
        assert isinstance(invoice, rayacash.Invoice)
        assert invoice.failure_reason is not None
        assert invoice.failure_reason.code == code
        assert invoice.failure_reason.message == facturador.FAILURE_MESSAGES[code]


def test_event_type_lists_the_invoice_events() -> None:
    names = get_args(rayacash.EventType)
    assert [name for name in names if name.startswith("invoice.")] == [
        name for name, _ in INVOICE_EVENTS
    ]
    # Después de los identity.* y antes de los psp.*.
    issued = names.index("invoice.issued")
    assert names[issued : issued + 3] == ("invoice.issued", "invoice.rejected", "invoice.failed")
    assert names[issued - 1] == "identity.verification.canceled"
    assert names[issued + 3] == "psp.customer.activated"


# --- Raya PSP: los eventos psp.* -----------------------------------------------------------------

# Los 12 tipos, en el orden del catálogo de la API (webhooks/events.py, PSP_EVENT_TYPES), con el
# data.object de cada uno.
PSP_EVENTS: list[tuple[str, dict[str, Any], type[rayacash.RayaObject]]] = [
    ("psp.customer.activated", psp.CUSTOMER_ACTIVE, rayacash.PspCustomer),
    ("psp.customer.updated", psp.CUSTOMER_WITH_BALANCE, rayacash.PspCustomer),
    ("psp.customer.failed", psp.CUSTOMER_FAILED, rayacash.PspCustomer),
    ("psp.customer.rejected", psp.CUSTOMER_REJECTED, rayacash.PspCustomer),
    ("psp.customer.blocked", psp.CUSTOMER_BLOCKED, rayacash.PspCustomer),
    ("psp.customer.unblocked", psp.CUSTOMER_WITH_BALANCE, rayacash.PspCustomer),
    ("psp.customer.closed", psp.CUSTOMER_CLOSED, rayacash.PspCustomer),
    ("psp.transfer.received", psp.TRANSFER_INBOUND, rayacash.PspTransfer),
    ("psp.transfer.sent", psp.TRANSFER_OUTBOUND_COMPLETED, rayacash.PspTransfer),
    ("psp.transfer.failed", psp.TRANSFER_FAILED, rayacash.PspTransfer),
    ("psp.document_request.created", psp.DOCUMENT_REQUEST_OPEN, rayacash.PspDocumentRequest),
    ("psp.document_request.closed", psp.DOCUMENT_REQUEST_CLOSED, rayacash.PspDocumentRequest),
]


@pytest.mark.parametrize(
    ("event_type", "obj", "cls"), PSP_EVENTS, ids=[name for name, _, _ in PSP_EVENTS]
)
def test_construct_event_with_a_psp_object(
    event_type: str, obj: dict[str, Any], cls: type[rayacash.RayaObject]
) -> None:
    data = {**psp.EVENT_CUSTOMER_ACTIVATED, "type": event_type, "data": {"object": obj}}
    body = json.dumps(data).encode()
    header = rayacash.WebhookSignature.generate_header(body, WEBHOOK_SECRET)
    event = rayacash.Webhook.construct_event(body, header, WEBHOOK_SECRET)
    assert type(event) is rayacash.Event
    assert event.type == event_type
    assert type(event.data.object) is cls
    assert event.data.object["object"] == event_type.rsplit(".", 1)[0]
    assert event.to_dict() == data


def test_a_blocked_customer_keeps_receiving() -> None:
    # Un cliente bloqueado sigue recibiendo: llega como psp.transfer.received.
    body = json.dumps(psp.EVENT_TRANSFER_RECEIVED).encode()
    header = rayacash.WebhookSignature.generate_header(body, WEBHOOK_SECRET)
    event = rayacash.Webhook.construct_event(body, header, WEBHOOK_SECRET)
    transfer = event.data.object
    assert isinstance(transfer, rayacash.PspTransfer)
    assert (transfer.direction, transfer.status) == ("inbound", "completed")
    assert type(transfer.counterparty) is rayacash.PspTransfer.Counterparty


def test_event_type_lists_the_psp_events() -> None:
    names = get_args(rayacash.EventType)
    assert [name for name in names if name.startswith("psp.")] == [
        name for name, _, _ in PSP_EVENTS
    ]
    assert len(PSP_EVENTS) == 12
    # Después de los identity.*, antes de webhook.test y de los checkout.* legacy.
    assert names.index("psp.document_request.closed") + 1 == names.index("webhook.test")
    assert names[-4:] == (
        "checkout.created",
        "checkout.succeeded",
        "checkout.failed",
        "checkout.refunded",
    )


# --- Links de pago: el payment.succeeded de un pago de un link -----------------------------------


def test_construct_event_with_a_payment_of_a_link() -> None:
    # Sin tipos de evento nuevos: es el payment.succeeded de siempre, con el link en metadata.
    data = links.EVENT_LINK_PAYMENT_SUCCEEDED
    body = json.dumps(data).encode()
    header = rayacash.WebhookSignature.generate_header(body, WEBHOOK_SECRET)
    event = rayacash.Webhook.construct_event(body, header, WEBHOOK_SECRET)
    assert event.type == "payment.succeeded"
    assert event.livemode is True  # los links de pago no existen en un sandbox
    payment = event.data.object
    assert isinstance(payment, rayacash.Payment)
    # quantity es un número, tal como lo manda la API.
    assert payment.metadata == {
        "payment_link": links.LINK_ID,
        "item": links.LINK_ITEM_ID,
        "quantity": 1,
    }
    assert event.to_dict() == data
    assert not [name for name in get_args(rayacash.EventType) if "link" in name]


# --- Cuentas dedicadas: los eventos dedicated_account.* -----------------------------------------

# Los 4 tipos, en el orden del catálogo de la API (webhooks/events.py, grupo «Cuentas dedicadas»,
# justo después del de los pagos), con el data.object de cada uno y el status que trae.
DEDICATED_ACCOUNT_EVENTS: list[tuple[str, dict[str, Any], type[rayacash.RayaObject], str]] = [
    ("dedicated_account.created", dedicated.ACCOUNT_ACTIVE, rayacash.DedicatedAccount, "active"),
    (
        "dedicated_account.transfer_received",
        dedicated.TRANSFER_RECEIVED,
        rayacash.DedicatedAccountTransfer,
        "received",
    ),
    (
        "dedicated_account.transfer_returned",
        dedicated.TRANSFER_RETURNED,
        rayacash.DedicatedAccountTransfer,
        "returned",
    ),
    ("dedicated_account.closed", dedicated.ACCOUNT_CLOSED, rayacash.DedicatedAccount, "closed"),
]


@pytest.mark.parametrize(
    ("event_type", "obj", "cls", "status"),
    DEDICATED_ACCOUNT_EVENTS,
    ids=[name for name, _, _, _ in DEDICATED_ACCOUNT_EVENTS],
)
def test_construct_event_with_a_dedicated_account_object(
    event_type: str, obj: dict[str, Any], cls: type[rayacash.RayaObject], status: str
) -> None:
    data = dedicated.event("evt_6Pw3Kz8Nd1Vq5Hx2Rm9Tb4Lc", event_type, obj)
    body = json.dumps(data).encode()
    header = rayacash.WebhookSignature.generate_header(body, WEBHOOK_SECRET)
    event = rayacash.Webhook.construct_event(body, header, WEBHOOK_SECRET)
    assert type(event) is rayacash.Event
    assert event.type == event_type
    assert type(event.data.object) is cls
    assert event.data.object["object"] == cls.OBJECT_NAME
    assert event.data.object["status"] == status
    assert event.livemode is True  # las cuentas dedicadas no existen en un sandbox
    assert event.to_dict() == data


def test_a_dedicated_account_transfer_event_brings_the_payer_and_the_reason() -> None:
    for event_data, reason in (
        (dedicated.EVENT_TRANSFER_RECEIVED, None),
        (dedicated.EVENT_TRANSFER_RETURNED, "amount_mismatch"),
    ):
        body = json.dumps(event_data).encode()
        header = rayacash.WebhookSignature.generate_header(body, WEBHOOK_SECRET)
        transfer = rayacash.Webhook.construct_event(body, header, WEBHOOK_SECRET).data.object
        assert isinstance(transfer, rayacash.DedicatedAccountTransfer)
        assert transfer.return_reason == reason
        assert transfer.dedicated_account == dedicated.CVU
        assert transfer.payer is not None
        assert type(transfer.payer) is rayacash.DedicatedAccountTransfer.Payer
        assert transfer.payer.tax_id == dedicated.PAYER_TAX_ID
        # Para deduplicar: el id de la transferencia (dat_…), no el del evento.
        assert transfer.id.startswith("dat_")
        # external_reference y metadata son los de la cuenta.
        assert (transfer.external_reference, transfer.metadata) == (
            "cliente-8812",
            {"cliente_id": "8812"},
        )


def test_event_type_lists_the_dedicated_account_events() -> None:
    names = get_args(rayacash.EventType)
    assert [name for name in names if name.startswith("dedicated_account.")] == [
        name for name, _, _, _ in DEDICATED_ACCOUNT_EVENTS
    ]
    # Justo después de los payment.* y antes de los connect.order.*.
    created = names.index("dedicated_account.created")
    assert names[created - 1] == "payment.refunded"
    assert names[created : created + 4] == tuple(name for name, _, _, _ in DEDICATED_ACCOUNT_EVENTS)
    assert names[created + 4] == "connect.order.created"
    assert len(names) == len(set(names))


@pytest.mark.parametrize("closed_first", [False, True], ids=["received-primero", "closed-primero"])
def test_a_used_single_use_dedicated_account_sends_its_transfer_and_its_closing(
    closed_first: bool,
) -> None:
    # Una cuenta de un solo uso se cierra sola con la primera transferencia que aceptamos: llegan
    # dedicated_account.transfer_received y dedicated_account.closed, en cualquier orden, sin
    # tipos de evento nuevos. El cierre trae la cuenta con closed_by en single_use y closed_at en
    # el momento en que aceptamos la transferencia.
    pair = [dedicated.EVENT_SINGLE_USE_TRANSFER_RECEIVED, dedicated.EVENT_SINGLE_USE_CLOSED]
    if closed_first:
        pair.reverse()
    received: dict[str, Any] = {}
    for data in pair:
        body = json.dumps(data).encode()
        header = rayacash.WebhookSignature.generate_header(body, WEBHOOK_SECRET)
        event = rayacash.Webhook.construct_event(body, header, WEBHOOK_SECRET)
        assert event.to_dict() == data
        received[event.type] = event.data.object
    assert set(received) == {"dedicated_account.transfer_received", "dedicated_account.closed"}
    transfer = received["dedicated_account.transfer_received"]
    account = received["dedicated_account.closed"]
    assert type(transfer) is rayacash.DedicatedAccountTransfer
    assert type(account) is rayacash.DedicatedAccount
    assert (transfer.status, transfer.dedicated_account) == ("received", account.cvu)
    assert (account.status, account.single_use, account.closed_by) == (
        "closed",
        True,
        "single_use",
    )
    assert account.closed_at == transfer.created_at
    assert transfer.id == dedicated.SINGLE_USE_RECEIVED_ID
    assert (transfer.external_reference, transfer.metadata) == (
        account.external_reference,
        account.metadata,
    )

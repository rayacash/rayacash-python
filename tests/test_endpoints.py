"""Los 56 endpoints, en sync y en async: método, ruta, query, body y headers exactos."""

from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from types import MappingProxyType
from typing import Any

import httpx
import pytest

import rayacash
from rayacash._dedicated_account_service import DedicatedAccountService
from rayacash._merchant_service import MerchantService
from rayacash._payment_link_service import PaymentLinkService
from rayacash._product_service import ProductService
from rayacash._reconciliation_service import ReconciliationService
from tests import fixtures_dedicated_accounts as dedicated
from tests import fixtures_facturador as facturador
from tests import fixtures_merchants as merchants
from tests import fixtures_payment_links as links
from tests import fixtures_psp as psp
from tests import fixtures_reconciliations as reconciliations
from tests.fixtures import (
    BALANCE,
    OPEN_PAYMENT_ID,
    PAYMENT_ID,
    PAYMENT_OPEN_PENDING,
    PAYMENT_OPEN_SUCCEEDED,
    PAYMENT_PENDING,
    PAYMENT_REFUNDED,
    PAYMENT_SUCCEEDED,
    TRANSFER_INBOUND,
    TRANSFER_LIST,
    TRANSFER_OUTBOUND_PENDING,
)
from tests.fixtures_apps import (
    ACCESS_TOKEN,
    APP_CLIENT_ID,
    APP_CLIENT_SECRET,
    AUTH_CODE,
    NOTIFICATION_URL,
    OAUTH_TOKEN,
    ORDER_ID,
    ORDER_PENDING,
    ORDER_REFUNDED,
    ORDER_SUCCEEDED,
    PAYOUT_COMPLETED,
    PAYOUT_DESTINATION,
    PAYOUT_ID,
    PAYOUT_LIST,
    PAYOUT_ORIGIN_ACCOUNT,
    PAYOUT_PENDING,
    REDIRECT_URI,
    USER,
    USER_ID,
)
from tests.fixtures_identity import (
    BIOMETRIC_ID,
    NEXT_CURSOR,
    VERIFICATION_BIOMETRIC_VERIFIED,
    VERIFICATION_CANCELED,
    VERIFICATION_DECLINED,
    VERIFICATION_FILES,
    VERIFICATION_ID,
    VERIFICATION_LIST,
    VERIFICATION_PENDING,
    VERIFICATION_VERIFIED,
)
from tests.fixtures_sandbox import (
    SANDBOX_KEY,
    SANDBOX_ORDER_ID,
    SANDBOX_ORDER_SUCCEEDED,
    SANDBOX_PAYMENT_FAILED,
    SANDBOX_PAYMENT_ID,
    SANDBOX_PAYMENT_OPEN_PENDING,
    SANDBOX_PAYMENT_OPEN_SUCCEEDED,
    SANDBOX_PAYMENT_OVERPAID,
    SANDBOX_PAYMENT_SUCCEEDED,
)
from tests.helpers import OTHER_KEY, TEST_KEY, Caller, MockAPI

IDEMPOTENCY_KEY = "9b2f6c4e-1d3a-4e8b-a5c7-0f9e8d7c6b5a"


def test_balance_retrieve(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add(200, BALANCE)
    balance = call(client.balance, "retrieve")
    assert type(balance) is rayacash.Balance
    assert balance.available == 152340.5
    assert balance.currency == "ARS"
    request = api.last
    assert (request.method, str(request.url)) == ("GET", "https://api.raya.cash/v1/balance")
    assert request.content == b""
    assert "idempotency-key" not in request.headers
    assert balance.last_response is not None
    assert balance.last_response.request_id == "req_test00000000000000000001"
    assert balance.last_response.http_status == 200
    assert balance.last_response.idempotency_key is None


def test_transfer_create(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add(201, TRANSFER_OUTBOUND_PENDING)
    transfer = call(
        client.transfers,
        "create",
        amount=Decimal("25000.00"),
        destination="0000123380736153041182",
        idempotency_key=IDEMPOTENCY_KEY,
    )
    assert type(transfer) is rayacash.Transfer
    assert transfer.status == "pending"
    assert transfer.counterparty.name == "Proveedora Ejemplo S. A."
    request = api.last
    assert (request.method, str(request.url)) == ("POST", "https://api.raya.cash/v1/transfers")
    assert request.content == b'{"amount":25000,"destination":"0000123380736153041182"}'
    assert request.headers["content-type"] == "application/json"
    assert request.headers["idempotency-key"] == IDEMPOTENCY_KEY
    assert transfer.last_response is not None
    assert transfer.last_response.idempotency_key == IDEMPOTENCY_KEY


@pytest.mark.parametrize(
    ("amount", "expected"), [(25000.5, b"25000.5"), ("25000.50", b"25000.5"), (1, b"1")]
)
def test_transfer_amount_forms(
    client: rayacash.RayaClient, api: MockAPI, amount: object, expected: bytes
) -> None:
    api.add(201, TRANSFER_OUTBOUND_PENDING)
    client.transfers.create(amount=amount, destination="proveedor.ejemplo", idempotency_key="k")  # type: ignore[arg-type]
    assert api.last.content == b'{"amount":' + expected + b',"destination":"proveedor.ejemplo"}'


def test_transfer_create_requires_an_idempotency_key(
    client: rayacash.RayaClient, api: MockAPI
) -> None:
    with pytest.raises(TypeError):
        client.transfers.create(amount=1, destination="x")  # type: ignore[call-arg]
    with pytest.raises(TypeError, match="idempotency_key"):
        client.transfers.create(amount=1, destination="x", idempotency_key=None)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="idempotency_key"):
        client.transfers.create(amount=1, destination="x", idempotency_key="con espacios")
    with pytest.raises(TypeError, match="destination"):
        client.transfers.create(amount=1, destination=123, idempotency_key="k")  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="amount"):
        client.transfers.create(amount=True, destination="x", idempotency_key="k")
    assert api.requests == []


def test_transfer_retrieve(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add(200, TRANSFER_INBOUND)
    transfer = call(client.transfers, "retrieve", TRANSFER_INBOUND["id"])
    assert type(transfer) is rayacash.Transfer
    assert transfer.direction == "inbound"
    assert transfer.net_amount == 48169.59
    assert (api.last.method, api.last.url.path) == (
        "GET",
        f"/v1/transfers/{TRANSFER_INBOUND['id']}",
    )


def test_ids_are_encoded_and_never_empty(client: rayacash.RayaClient, api: MockAPI) -> None:
    api.add(404, {"error": {"code": "TRANSFER_NOT_FOUND", "message": "x", "data": None}})
    with pytest.raises(rayacash.NotFoundError):
        client.transfers.retrieve("../balance")
    assert api.last.url.raw_path == b"/v1/transfers/..%2Fbalance"
    with pytest.raises(ValueError, match="transfer_id"):
        client.transfers.retrieve("")
    with pytest.raises(ValueError, match="payment_id"):
        client.payments.refund(" ")
    with pytest.raises(ValueError, match="user_id"):
        client.users.retrieve("")
    with pytest.raises(ValueError, match="order_id"):
        client.connect.orders.refund(" ")
    with pytest.raises(TypeError, match="order_id"):
        client.connect.orders.retrieve(None)  # type: ignore[call-overload]
    with pytest.raises(ValueError, match="payout_id"):
        client.connect.payouts.retrieve(" ")
    with pytest.raises(TypeError, match="payout_id"):
        client.connect.payouts.retrieve(None)  # type: ignore[arg-type]


@pytest.mark.parametrize("value", [".", ".."])
def test_dot_segment_ids_fail_before_sending(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, value: str
) -> None:
    # httpx resolvía los segmentos: transfers.retrieve(".") pedía la lista y refund(".."),
    # /v1/refund.
    with pytest.raises(ValueError, match=r'^transfer_id no puede ser "\." ni "\.\."\.$'):
        call(client.transfers, "retrieve", value)
    with pytest.raises(ValueError, match=r'^payment_id no puede ser "\." ni "\.\."\.$'):
        call(client.payments, "retrieve", value)
    with pytest.raises(ValueError, match=r'^payment_id no puede ser "\." ni "\.\."\.$'):
        call(client.payments, "refund", value)
    with pytest.raises(ValueError, match=r'^user_id no puede ser "\." ni "\.\."\.$'):
        call(client.users, "retrieve", value)
    with pytest.raises(ValueError, match=r'^order_id no puede ser "\." ni "\.\."\.$'):
        call(client.connect.orders, "retrieve", value)
    with pytest.raises(ValueError, match=r'^order_id no puede ser "\." ni "\.\."\.$'):
        call(client.connect.orders, "refund", value)
    with pytest.raises(ValueError, match=r'^payout_id no puede ser "\." ni "\.\."\.$'):
        call(client.connect.payouts, "retrieve", value)
    assert api.requests == []


def test_transfer_list(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add(200, TRANSFER_LIST)
    page = call(
        client.transfers,
        "list",
        direction="inbound",
        created_gte=datetime(2026, 10, 23, 3, tzinfo=timezone.utc),
        created_lt="2026-10-24T00:00:00-03:00",
        limit=2,
    )
    assert type(page) is rayacash.ListObject
    assert [type(t) for t in page] == [rayacash.Transfer, rayacash.Transfer]
    assert page.has_more is True
    request = api.last
    assert (request.method, request.url.path) == ("GET", "/v1/transfers")
    assert dict(request.url.params) == {
        "direction": "inbound",
        "created_gte": "2026-10-23T03:00:00+00:00",
        "created_lt": "2026-10-24T00:00:00-03:00",
        "limit": "2",
    }


def test_transfer_list_without_filters(client: rayacash.RayaClient, api: MockAPI) -> None:
    api.add(200, {**TRANSFER_LIST, "has_more": False, "next_cursor": None})
    client.transfers.list()
    assert str(api.last.url) == "https://api.raya.cash/v1/transfers"


def test_payment_create(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add(201, PAYMENT_PENDING)
    payment = call(
        client.payments,
        "create",
        amount=15000,
        description="Pedido #1042",
        external_reference="pedido-1042",
        return_url="https://tienda.example.com/pedidos/1042",
        metadata={"cliente_id": "8812"},
    )
    assert type(payment) is rayacash.Payment
    assert payment.bank_transfer.cvu == "0000123322813466534007"
    assert payment.checkout_url.endswith(PAYMENT_ID)
    request = api.last
    assert (request.method, request.url.path) == ("POST", "/v1/payments")
    assert api.last_json() == {
        "amount": 15000,
        "description": "Pedido #1042",
        "external_reference": "pedido-1042",
        "return_url": "https://tienda.example.com/pedidos/1042",
        "metadata": {"cliente_id": "8812"},
    }
    # Sin clave propia, generamos un UUID v4 para esta llamada.
    assert uuid.UUID(request.headers["idempotency-key"]).version == 4


def test_each_call_without_a_key_gets_its_own(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    # Una clave por llamada (no por cliente ni por proceso): dos pagos iguales son dos pagos.
    for _ in range(2):
        api.add(201, PAYMENT_PENDING)
        call(client.payments, "create", amount=15000)
    for _ in range(2):
        api.add(200, PAYMENT_REFUNDED)
        call(client.payments, "refund", PAYMENT_ID)
    keys = [request.headers["idempotency-key"] for request in api.requests]
    assert len(set(keys)) == 4
    assert all(uuid.UUID(key).version == 4 for key in keys)


def test_payment_create_sends_only_what_you_pass(client: rayacash.RayaClient, api: MockAPI) -> None:
    api.add(201, PAYMENT_PENDING)
    client.payments.create(amount=Decimal("15000.50"), idempotency_key="pedido-1042-pago")
    assert api.last.content == b'{"amount":15000.5}'
    assert api.last.headers["idempotency-key"] == "pedido-1042-pago"
    with pytest.raises(TypeError, match="metadata"):
        client.payments.create(amount=1, metadata=[("a", "b")])  # type: ignore[arg-type]


def test_payment_create_without_an_amount_is_an_open_amount_payment(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    # Sin amount (o con None), un pago de monto abierto: amount no viaja y el body queda en {}
    # (nunca sin body), que la API toma igual que {"amount": null}, también para la idempotencia.
    api.add(201, PAYMENT_OPEN_PENDING)
    payment = call(client.payments, "create", idempotency_key="donacion-731-pago")
    request = api.last
    assert (request.method, request.url.path) == ("POST", "/v1/payments")
    assert request.content == b"{}"
    assert request.headers["content-type"] == "application/json"
    assert request.headers["idempotency-key"] == "donacion-731-pago"
    api.add(201, PAYMENT_OPEN_PENDING)
    call(client.payments, "create", amount=None, merchant=None)
    assert api.last.content == b"{}"
    assert uuid.UUID(api.last.headers["idempotency-key"]).version == 4
    api.add(201, PAYMENT_OPEN_PENDING)
    call(
        client.payments,
        "create",
        amount=None,
        description="Donación",
        external_reference="donacion-731",
    )
    assert (
        api.last.content == b'{"description":"Donaci\\u00f3n","external_reference":"donacion-731"}'
    )
    # El pago: amount en None mientras está pending y la página de pago de monto abierto.
    assert type(payment) is rayacash.Payment
    assert payment.status == "pending"
    assert payment.amount is None
    assert payment.amount_received is None
    assert payment.checkout_url == f"https://raya.cash/pago/{OPEN_PAYMENT_ID}"
    assert payment.to_dict() == PAYMENT_OPEN_PENDING
    assert len(api.requests) == 3


def test_payment_create_with_amount_zero_is_sent_and_the_api_rejects_it(
    client: rayacash.RayaClient, api: MockAPI
) -> None:
    # 0 no es monto abierto: viaja tal cual y responde la API (los 4xx no se reintentan).
    api.add_error(
        400,
        "PARAMETER_INVALID",
        "amount tiene que ser un número con hasta 2 decimales (por ejemplo, 1500 o 1500.5).",
        {"field": "amount"},
    )
    with pytest.raises(rayacash.InvalidRequestError) as info:
        client.payments.create(amount=0)
    assert info.value.code == "PARAMETER_INVALID"
    assert info.value.param == "amount"
    assert api.last.content == b'{"amount":0}'
    assert len(api.requests) == 1


def test_payment_create_validates_the_amount_it_gets_and_the_other_amounts_stay_required(
    client: rayacash.RayaClient, api: MockAPI
) -> None:
    # El de un pago, si viene, pasa por la misma validación que siempre.
    invalid: tuple[object, ...] = (True, "1500,50", float("nan"), {})
    for amount in invalid:
        with pytest.raises((TypeError, ValueError), match=r"^amount "):
            client.payments.create(amount=amount)  # type: ignore[arg-type]
    # El None se resuelve en payments.create: canonical_amount (la comparten las transferencias,
    # los payouts, las facturas y Raya PSP) lo sigue rechazando, sin mandar nada.
    pesos = r"^amount tiene que ser un número en pesos"
    with pytest.raises(TypeError, match=pesos):
        client.transfers.create(amount=None, destination="alias.prueba", idempotency_key="k")  # type: ignore[arg-type]
    with pytest.raises(TypeError, match=pesos):
        client.connect.payouts.create(
            amount=None,  # type: ignore[arg-type]
            destination=PAYOUT_DESTINATION,
            idempotency_key="k",
        )
    with pytest.raises(TypeError, match=pesos):
        client.invoices.create(dni="12345678", amount=None, idempotency_key="k")  # type: ignore[arg-type]
    with pytest.raises(TypeError, match=pesos):
        client.psp.transfers.create(
            customer=psp.CUSTOMER_ID,
            amount=None,  # type: ignore[arg-type]
            destination="alias.prueba",
            idempotency_key="k",
        )
    assert api.requests == []


def test_an_open_amount_payment_once_paid_has_the_received_amount(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    # La primera transferencia es su monto: amount es igual a amount_received.
    api.add(200, PAYMENT_OPEN_SUCCEEDED)
    payment = call(client.payments, "retrieve", OPEN_PAYMENT_ID)
    assert type(payment) is rayacash.Payment
    assert payment.status == "succeeded"
    assert payment.amount == payment.amount_received == 2750.5
    assert payment.failure_code is None
    assert payment.to_dict() == PAYMENT_OPEN_SUCCEEDED


def test_payment_retrieve(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add(200, PAYMENT_SUCCEEDED)
    payment = call(client.payments, "retrieve", PAYMENT_ID)
    assert payment.status == "succeeded"
    assert payment.payer.account == "0000123300602983525937"
    assert (api.last.method, api.last.url.path) == ("GET", f"/v1/payments/{PAYMENT_ID}")


def test_payment_refund(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add(200, PAYMENT_REFUNDED)
    payment = call(client.payments, "refund", PAYMENT_ID, idempotency_key="reembolso-1")
    assert payment.status == "refunded"
    request = api.last
    assert (request.method, request.url.path) == ("POST", f"/v1/payments/{PAYMENT_ID}/refund")
    assert request.content == b""  # el reembolso va sin body
    assert "content-type" not in request.headers
    assert request.headers["content-length"] == "0"
    assert request.headers["idempotency-key"] == "reembolso-1"


def test_errors_come_with_the_request_id(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    api.add_error(422, "INSUFFICIENT_BALANCE", "El monto supera tu saldo disponible.")
    with pytest.raises(rayacash.UnprocessableEntityError) as info:
        call(
            client.transfers,
            "create",
            amount=10**9,
            destination="alias.prueba",
            idempotency_key="k",
        )
    error = info.value
    assert error.code == "INSUFFICIENT_BALANCE"
    assert error.request_id == "req_test00000000000000000001"
    assert error.idempotency_key == "k"
    assert len(api.requests) == 1  # los 4xx no se reintentan


# --- Raya Connect: oauth.token, users.retrieve y connect.orders.* -------------------------------

ITEM = {"title": "Pedido 1042", "quantity": 1, "unit_price": 45000}


def test_oauth_token(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add(200, OAUTH_TOKEN)
    token = call(client.oauth, "token", APP_CLIENT_ID, APP_CLIENT_SECRET, AUTH_CODE, REDIRECT_URI)
    assert type(token) is rayacash.OAuthToken
    assert token.access_token == ACCESS_TOKEN
    assert token.user_id == USER_ID
    assert token.token_type == "Bearer"
    assert token.scope == "orders profile"
    assert token.expires_in is None
    assert token.refresh_token is None
    request = api.last
    assert (request.method, str(request.url)) == ("POST", "https://api.raya.cash/v1/oauth/token")
    # La única request sin Authorization: la app se identifica en el body. Y sin Idempotency-Key:
    # el code se canjea una sola vez.
    assert "authorization" not in request.headers
    assert "idempotency-key" not in request.headers
    assert request.headers["content-type"] == "application/json"
    assert api.last_json() == {
        "client_id": APP_CLIENT_ID,
        "client_secret": APP_CLIENT_SECRET,
        "grant_type": "authorization_code",
        "code": AUTH_CODE,
        "redirect_uri": REDIRECT_URI,
    }
    assert token.last_response is not None
    assert token.last_response.idempotency_key is None
    assert token.last_response.request_id == "req_test00000000000000000001"


def test_oauth_token_needs_no_key_and_the_token_works_as_one(api: MockAPI, call: Caller) -> None:
    client = api.client(None)  # sin api_key ni RAYA_SECRET_KEY (conftest la borra)
    api.add(200, OAUTH_TOKEN)
    token = call(
        client.oauth,
        "token",
        client_id=APP_CLIENT_ID,
        client_secret=APP_CLIENT_SECRET,
        code=AUTH_CODE,
        redirect_uri=REDIRECT_URI,
    )
    assert "authorization" not in api.last.headers
    assert api.last_json()["grant_type"] == "authorization_code"
    # Con lo que vino, un cliente que opera por esa cuenta.
    connected = api.client(token.access_token)
    api.add(200, USER)
    user = call(connected.users, "retrieve", token.user_id)
    assert type(user) is rayacash.User
    assert api.last.headers["authorization"] == f"Bearer {ACCESS_TOKEN}"
    # Y el mismo cliente sin clave sigue sin poder hacer las demás requests.
    with pytest.raises(rayacash.AuthenticationError) as info:
        client.users.retrieve("me")
    assert info.value.code == "API_KEY_MISSING"
    assert len(api.requests) == 2


def test_oauth_token_errors_come_without_idempotency_key(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    api.add_error(400, "OAUTH_GRANT_INVALID", "El code no es válido.")
    with pytest.raises(rayacash.InvalidRequestError) as info:
        call(client.oauth, "token", APP_CLIENT_ID, APP_CLIENT_SECRET, "usado", REDIRECT_URI)
    assert info.value.code == "OAUTH_GRANT_INVALID"
    assert info.value.idempotency_key is None
    api.add_error(401, "OAUTH_CLIENT_INVALID", "El client_id o el client_secret no son válidos.")
    with pytest.raises(rayacash.AuthenticationError) as denied:
        call(client.oauth, "token", APP_CLIENT_ID, "raya_cs_live_otra", AUTH_CODE, REDIRECT_URI)
    assert denied.value.code == "OAUTH_CLIENT_INVALID"
    assert denied.value.http_status == 401
    assert denied.value.idempotency_key is None


@pytest.mark.parametrize(
    ("kwargs", "name"),
    [
        ({"client_id": 7650337728110670}, "client_id"),
        ({"client_secret": None}, "client_secret"),
        ({"code": b"c0d3"}, "code"),
        ({"redirect_uri": ["https://tienda.example.com/raya/callback"]}, "redirect_uri"),
    ],
)
def test_oauth_token_rejects_non_strings(
    client: rayacash.RayaClient, api: MockAPI, kwargs: dict[str, object], name: str
) -> None:
    params: dict[str, object] = {
        "client_id": APP_CLIENT_ID,
        "client_secret": APP_CLIENT_SECRET,
        "code": AUTH_CODE,
        "redirect_uri": REDIRECT_URI,
        **kwargs,
    }
    with pytest.raises(TypeError, match=f"^{name} tiene que ser un str"):
        client.oauth.token(**params)  # type: ignore[arg-type]
    assert api.requests == []


def test_oauth_token_hint_names_the_client_secret_of_a_sandbox_app(
    client: rayacash.RayaClient, api: MockAPI
) -> None:
    # La pista del client_secret nombra también el de una app de un sandbox.
    with pytest.raises(TypeError) as info:
        client.oauth.token(
            client_id=APP_CLIENT_ID,
            client_secret=None,  # type: ignore[arg-type]
            code=AUTH_CODE,
            redirect_uri=REDIRECT_URI,
        )
    assert str(info.value) == (
        "client_secret tiene que ser un str (raya_cs_live_…, de Developers › Apps, o "
        "raya_cs_test_…, el de una app de un sandbox), no NoneType."
    )
    assert api.requests == []


def test_user_retrieve(connected: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add(200, USER)
    user = call(connected.users, "retrieve", USER_ID)
    assert type(user) is rayacash.User
    assert user.type == "personal"
    assert user.identification is not None
    assert user.identification.type == "DNI"
    assert user.identification.number == "34567890"
    assert user.address is not None
    assert user.address.city == "Rosario"
    assert user.merchant is not None
    assert user.merchant.name == "Almacén Ejemplo"
    assert user.business is None
    request = api.last
    assert (request.method, request.url.path) == ("GET", f"/v1/users/{USER_ID}")
    assert request.headers["authorization"] == f"Bearer {ACCESS_TOKEN}"
    assert request.content == b""
    assert "idempotency-key" not in request.headers


def test_user_retrieve_me(connected: rayacash.RayaClient, api: MockAPI) -> None:
    api.add(200, USER)
    assert connected.users.retrieve("me").id == USER_ID
    assert str(api.last.url) == "https://api.raya.cash/v1/users/me"


def test_user_not_found(connected: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add_error(404, "USER_NOT_FOUND", "No encontramos ese usuario.")
    with pytest.raises(rayacash.NotFoundError) as info:
        call(connected.users, "retrieve", "5b1e7c3a-9d2f-4e6b-8a0c-7f3d1b9e2c54")
    assert info.value.code == "USER_NOT_FOUND"


def test_connect_order_create(connected: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add(201, ORDER_PENDING)
    order = call(
        connected.connect.orders,
        "create",
        items=[ITEM],
        fee=500,
        external_reference="pedido-1042",
        back_urls={
            "success": "https://tienda.example.com/pedidos/1042",
            "failure": "https://tienda.example.com/pedidos/1042/error",
        },
        auto_return="approved",
        notification_url=NOTIFICATION_URL,
        metadata={"pedido_id": "1042"},
    )
    assert type(order) is rayacash.ConnectOrder
    assert order.object == "connect.order"
    assert order.status == "pending"
    assert order.fee == 500
    assert order.net_amount == 44500
    assert order.account == USER_ID
    assert order["items"][0].unit_price == 45000
    assert order.bank_transfer.cvu == "0000123390456538582824"
    assert order.checkout_url == f"https://raya.cash/checkout/{ORDER_ID}"  # la página no cambia
    request = api.last
    assert (request.method, request.url.path) == ("POST", "/v1/connect/orders")
    assert request.headers["authorization"] == f"Bearer {ACCESS_TOKEN}"
    assert api.last_json() == {
        "items": [ITEM],
        "fee": 500,
        "external_reference": "pedido-1042",
        "metadata": {"pedido_id": "1042"},
        "back_urls": {
            "success": "https://tienda.example.com/pedidos/1042",
            "failure": "https://tienda.example.com/pedidos/1042/error",
        },
        "auto_return": "approved",
        "notification_url": NOTIFICATION_URL,
    }
    # Sin clave propia, generamos un UUID v4 para esta llamada, como en payments.create.
    assert uuid.UUID(request.headers["idempotency-key"]).version == 4
    assert order.last_response is not None
    assert order.last_response.idempotency_key == request.headers["idempotency-key"]


def test_connect_order_create_sends_only_what_you_pass_and_exact_amounts(
    connected: rayacash.RayaClient, api: MockAPI
) -> None:
    api.add(201, ORDER_PENDING)
    connected.connect.orders.create(items=[ITEM], idempotency_key="pedido-1042-connect")
    assert (
        api.last.content == b'{"items":[{"title":"Pedido 1042","quantity":1,"unit_price":45000}]}'
    )
    assert api.last.headers["idempotency-key"] == "pedido-1042-connect"

    api.add(201, ORDER_PENDING)
    connected.connect.orders.create(
        items=[
            {"title": "Café", "quantity": 2, "unit_price": Decimal("1500.50")},
            {"title": "Medialunas", "quantity": 6, "unit_price": "350.00"},
        ],
        fee=Decimal("100.00"),
        description="Desayuno",
        expires_in=3600,
    )
    assert api.last.content == (
        b'{"items":[{"title":"Caf\\u00e9","quantity":2,"unit_price":1500.5},'
        b'{"title":"Medialunas","quantity":6,"unit_price":350}],'
        b'"fee":100,"description":"Desayuno","expires_in":3600}'
    )


def test_connect_order_create_each_call_gets_its_own_key(
    connected: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    for _ in range(2):
        api.add(201, ORDER_PENDING)
        call(connected.connect.orders, "create", items=[ITEM])
    for _ in range(2):
        api.add(200, ORDER_REFUNDED)
        call(connected.connect.orders, "refund", ORDER_ID)
    keys = [request.headers["idempotency-key"] for request in api.requests]
    assert len(set(keys)) == 4
    assert all(uuid.UUID(key).version == 4 for key in keys)


@pytest.mark.parametrize(
    ("kwargs", "error", "message"),
    [
        ({"items": {"title": "x", "quantity": 1, "unit_price": 1}}, TypeError, "^items tiene"),
        ({"items": "Pedido 1042"}, TypeError, "^items tiene"),
        ({"items": ["Pedido 1042"]}, TypeError, r"^items\[0\] tiene"),
        ({"items": [ITEM, {**ITEM, "unit_price": True}]}, TypeError, r"^items\[1\]\.unit_price"),
        ({"items": [{**ITEM, "unit_price": float("inf")}]}, ValueError, r"^items\[0\]\.unit_price"),
        ({"items": [{**ITEM, "unit_price": "45.000,50"}]}, ValueError, r"^items\[0\]\.unit_price"),
        ({"items": [ITEM], "fee": True}, TypeError, "^fee"),
        ({"items": [ITEM], "fee": "quinientos"}, ValueError, "^fee"),
        ({"items": [ITEM], "metadata": [("a", "b")]}, TypeError, "^metadata"),
        ({"items": [ITEM], "back_urls": "https://tienda.example.com"}, TypeError, "^back_urls"),
        ({"items": [ITEM], "expires_in": 600.0}, TypeError, "^expires_in"),
        ({"items": [ITEM], "expires_in": True}, TypeError, "^expires_in"),
        ({"items": [ITEM], "idempotency_key": "con espacios"}, ValueError, "idempotency_key"),
    ],
)
def test_connect_order_create_rejects_bad_shapes_before_sending(
    connected: rayacash.RayaClient,
    api: MockAPI,
    kwargs: dict[str, object],
    error: type[Exception],
    message: str,
) -> None:
    with pytest.raises(error, match=message):
        connected.connect.orders.create(**kwargs)  # type: ignore[arg-type]
    assert api.requests == []


def test_connect_order_items_travel_as_given_and_the_api_validates_them(
    connected: rayacash.RayaClient, api: MockAPI
) -> None:
    # Una clave de más o un unit_price que falta no se validan acá: la API responde con el campo.
    api.add_error(400, "PARAMETER_UNKNOWN", "Parámetro desconocido.", {"field": "items[0].sku"})
    with pytest.raises(rayacash.InvalidRequestError) as info:
        connected.connect.orders.create(items=[{**ITEM, "sku": "A-1"}])
    assert info.value.param == "items[0].sku"
    assert api.last_json()["items"][0]["sku"] == "A-1"
    api.add_error(400, "PARAMETER_MISSING", "Falta unit_price.", {"field": "items[0].unit_price"})
    with pytest.raises(rayacash.InvalidRequestError) as info:
        connected.connect.orders.create(items=[{"title": "Pedido 1042", "quantity": 1}])
    assert info.value.param == "items[0].unit_price"
    assert api.last_json()["items"] == [{"title": "Pedido 1042", "quantity": 1}]


def test_connect_order_create_without_merchant(
    connected: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    api.add_error(
        403,
        "CONNECTED_ACCOUNT_NOT_CONFIGURED",
        "La cuenta conectada todavía no configuró su negocio en Raya.",
    )
    with pytest.raises(rayacash.PermissionDeniedError) as info:
        call(connected.connect.orders, "create", items=[ITEM], fee=500)
    assert info.value.code == "CONNECTED_ACCOUNT_NOT_CONFIGURED"
    assert len(api.requests) == 1  # los 4xx no se reintentan


def test_connect_order_retrieve(connected: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add(200, ORDER_SUCCEEDED)
    order = call(connected.connect.orders, "retrieve", ORDER_ID)
    assert type(order) is rayacash.ConnectOrder
    assert order.status == "succeeded"
    assert order.amount_received == 45000
    assert order.payer is not None
    assert order.payer.account == "0000123300602983525937"
    assert order.paid_at == "2026-10-24T16:07:41Z"
    assert (api.last.method, api.last.url.path) == ("GET", f"/v1/connect/orders/{ORDER_ID}")
    assert api.last.content == b""


def test_connect_order_refund(connected: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add(200, ORDER_REFUNDED)
    order = call(connected.connect.orders, "refund", ORDER_ID, idempotency_key="reembolso-1")
    assert order.status == "refunded"
    assert order.refunded_at == "2026-10-24T17:20:00Z"
    request = api.last
    assert (request.method, request.url.path) == (
        "POST",
        f"/v1/connect/orders/{ORDER_ID}/refund",
    )
    assert request.content == b""  # el reembolso va sin body
    assert "content-type" not in request.headers
    assert request.headers["content-length"] == "0"
    assert request.headers["idempotency-key"] == "reembolso-1"
    assert request.headers["authorization"] == f"Bearer {ACCESS_TOKEN}"


def test_connect_order_not_found(
    connected: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    api.add_error(404, "ORDER_NOT_FOUND", "No encontramos ese pago.")
    with pytest.raises(rayacash.NotFoundError) as info:
        call(connected.connect.orders, "retrieve", PAYMENT_ID)
    assert info.value.code == "ORDER_NOT_FOUND"
    assert api.last.url.path == f"/v1/connect/orders/{PAYMENT_ID}"


def test_revoked_token_is_an_authentication_error(
    connected: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    api.add_error(
        401,
        "ACCESS_TOKEN_REVOKED",
        "La cuenta desconectó tu aplicación: el access_token ya no sirve.",
        headers={"WWW-Authenticate": 'Bearer realm="api"'},
    )
    with pytest.raises(rayacash.AuthenticationError) as info:
        call(connected.connect.orders, "retrieve", ORDER_ID)
    assert info.value.code == "ACCESS_TOKEN_REVOKED"
    assert info.value.headers["www-authenticate"] == 'Bearer realm="api"'
    assert len(api.requests) == 1


# --- Raya Connect: connect.payouts.*, con la clave secreta (no con el access_token) -------------


def test_connect_payout_create(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add(201, PAYOUT_PENDING)
    payout = call(
        client.connect.payouts,
        "create",
        amount=Decimal("60000.00"),
        destination=PAYOUT_DESTINATION,
        idempotency_key=IDEMPOTENCY_KEY,
    )
    assert type(payout) is rayacash.ConnectPayout
    assert payout.object == "connect.payout"
    assert payout.status == "pending"
    assert payout.amount == 60000
    assert payout.processing_fee == 870.25
    assert payout.net_amount == 59129.75
    assert payout.origin.account == PAYOUT_ORIGIN_ACCOUNT
    assert payout.origin.alias == "raya.cash.ejemplo"
    assert payout.origin.name == "Tienda Ejemplo"
    assert payout.counterparty.name == "Ana Ejemplo"
    assert payout.counterparty.tax_id == "20345678902"
    assert payout.counterparty.account == PAYOUT_DESTINATION
    assert payout.reference is None
    request = api.last
    assert (request.method, str(request.url)) == (
        "POST",
        "https://api.raya.cash/v1/connect/payouts",
    )
    # El body es exactamente amount y destination: la API rechaza cualquier otro parámetro.
    assert request.content == b'{"amount":60000,"destination":"0000123305838495183140"}'
    assert request.headers["content-type"] == "application/json"
    assert request.headers["idempotency-key"] == IDEMPOTENCY_KEY
    # Con la clave secreta, a diferencia de connect.orders: la plata sale de tu saldo.
    assert request.headers["authorization"] == f"Bearer {TEST_KEY}"
    assert payout.last_response is not None
    assert payout.last_response.idempotency_key == IDEMPOTENCY_KEY


@pytest.mark.parametrize(
    ("amount", "expected"),
    [(60000.5, b"60000.5"), ("60000.50", b"60000.5"), (Decimal("870.25"), b"870.25"), (1, b"1")],
)
def test_connect_payout_amount_forms(
    client: rayacash.RayaClient, api: MockAPI, amount: object, expected: bytes
) -> None:
    api.add(201, PAYOUT_PENDING)
    client.connect.payouts.create(amount=amount, destination="ana.ejemplo", idempotency_key="k")  # type: ignore[arg-type]
    assert api.last.content == b'{"amount":' + expected + b',"destination":"ana.ejemplo"}'


def test_connect_payout_create_requires_an_idempotency_key(
    client: rayacash.RayaClient, api: MockAPI
) -> None:
    with pytest.raises(TypeError):
        client.connect.payouts.create(amount=1, destination="x")  # type: ignore[call-arg]
    with pytest.raises(TypeError, match=r"connect\.payouts\.create necesita idempotency_key"):
        client.connect.payouts.create(amount=1, destination="x", idempotency_key=None)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="idempotency_key"):
        client.connect.payouts.create(amount=1, destination="x", idempotency_key="con espacios")
    with pytest.raises(TypeError, match="destination"):
        client.connect.payouts.create(amount=1, destination=123, idempotency_key="k")  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="amount"):
        client.connect.payouts.create(amount=True, destination="x", idempotency_key="k")
    assert api.requests == []


def test_connect_payout_create_takes_only_amount_and_destination(
    client: rayacash.RayaClient, api: MockAPI
) -> None:
    # El body de la API es exactamente {amount, destination}: un parámetro de más no existe.
    with pytest.raises(TypeError, match="external_reference"):
        client.connect.payouts.create(
            amount=1,
            destination="x",
            idempotency_key="k",
            external_reference="liquidacion-2087",  # type: ignore[call-arg]
        )
    assert api.requests == []


def test_connect_payout_retrieve(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add(200, PAYOUT_COMPLETED)
    payout = call(client.connect.payouts, "retrieve", PAYOUT_ID)
    assert type(payout) is rayacash.ConnectPayout
    assert payout.status == "completed"
    assert payout.reference == "M7Q2X9T4K1V6N3B8R5W0ZD"
    request = api.last
    assert (request.method, request.url.path) == ("GET", f"/v1/connect/payouts/{PAYOUT_ID}")
    assert request.content == b""
    assert "idempotency-key" not in request.headers
    assert request.headers["authorization"] == f"Bearer {TEST_KEY}"


def test_connect_payout_list(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add(200, PAYOUT_LIST)
    page = call(
        client.connect.payouts,
        "list",
        status="completed",
        created_gte=datetime(2026, 10, 24, 3, tzinfo=timezone.utc),
        created_lt="2026-10-25T00:00:00-03:00",
        limit=10,
        cursor="c1",
    )
    assert type(page) is rayacash.ListObject
    assert [type(payout) for payout in page] == [rayacash.ConnectPayout]
    assert page.has_more is False
    assert page.data[0].status == "completed"
    request = api.last
    assert (request.method, request.url.path) == ("GET", "/v1/connect/payouts")
    assert dict(request.url.params) == {
        "status": "completed",
        "created_gte": "2026-10-24T03:00:00+00:00",
        "created_lt": "2026-10-25T00:00:00-03:00",
        "limit": "10",
        "cursor": "c1",
    }
    assert request.headers["authorization"] == f"Bearer {TEST_KEY}"
    assert "idempotency-key" not in request.headers


def test_connect_payout_list_without_filters(client: rayacash.RayaClient, api: MockAPI) -> None:
    api.add(200, PAYOUT_LIST)
    client.connect.payouts.list()
    assert str(api.last.url) == "https://api.raya.cash/v1/connect/payouts"


def test_connect_payout_list_has_no_direction_filter(
    client: rayacash.RayaClient, api: MockAPI
) -> None:
    # Un payout siempre sale: direction (de transfers.list) no es un filtro de este endpoint.
    with pytest.raises(TypeError, match="direction"):
        client.connect.payouts.list(direction="outbound")  # type: ignore[call-arg]
    assert api.requests == []


def test_connect_payout_origin_unavailable(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    api.add_error(
        403,
        "PAYOUT_ORIGIN_UNAVAILABLE",
        "Para enviar payouts, primero configurá el descriptor del comercio en "
        "Configuración › Negocio.",
    )
    with pytest.raises(rayacash.PermissionDeniedError) as info:
        call(
            client.connect.payouts,
            "create",
            amount=60000,
            destination=PAYOUT_DESTINATION,
            idempotency_key=IDEMPOTENCY_KEY,
        )
    assert info.value.code == "PAYOUT_ORIGIN_UNAVAILABLE"
    assert info.value.http_status == 403
    assert info.value.data is None
    assert info.value.idempotency_key == IDEMPOTENCY_KEY
    assert len(api.requests) == 1  # los 4xx no se reintentan


def test_connect_payouts_not_activated(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    # La cuenta todavía no los activó (o no aprobamos su solicitud): 403, sin descontar nada.
    message = (
        "Los payouts todavía no están activados para tu cuenta. Activalos o mirá el estado de tu "
        "solicitud en Negocios › Connect › Transferencias."
    )
    api.add_error(403, "PAYOUTS_NOT_ACTIVATED", message)
    with pytest.raises(rayacash.PermissionDeniedError) as info:
        call(
            client.connect.payouts,
            "create",
            amount=60000,
            destination=PAYOUT_DESTINATION,
            idempotency_key=IDEMPOTENCY_KEY,
        )
    assert info.value.code == "PAYOUTS_NOT_ACTIVATED"
    assert info.value.http_status == 403
    assert info.value.message == message
    assert info.value.data is None
    assert info.value.retry_after is None
    assert info.value.idempotency_key == IDEMPOTENCY_KEY
    assert (api.last.method, api.last.url.path) == ("POST", "/v1/connect/payouts")
    assert api.last.headers["idempotency-key"] == IDEMPOTENCY_KEY
    assert len(api.requests) == 1  # un 403 no se reintenta


def test_connect_payout_not_found(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add_error(404, "PAYOUT_NOT_FOUND", "No encontramos ese payout.")
    with pytest.raises(rayacash.NotFoundError) as info:
        call(client.connect.payouts, "retrieve", PAYMENT_ID)
    assert info.value.code == "PAYOUT_NOT_FOUND"
    assert info.value.http_status == 404
    assert info.value.message == "No encontramos ese payout."
    assert info.value.data is None
    assert api.last.url.path == f"/v1/connect/payouts/{PAYMENT_ID}"
    assert len(api.requests) == 1


def test_connect_payout_insufficient_balance_is_not_retried(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    api.add_error(422, "INSUFFICIENT_BALANCE", "El monto supera tu saldo disponible.")
    with pytest.raises(rayacash.UnprocessableEntityError) as info:
        call(client.connect.payouts, "create", amount=10**9, destination="x", idempotency_key="k")
    assert info.value.code == "INSUFFICIENT_BALANCE"
    assert info.value.idempotency_key == "k"
    assert len(api.requests) == 1


def test_connect_payout_create_retries_with_the_same_key(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    # Un corte en el medio no manda dos veces: el reintento lleva la misma Idempotency-Key.
    api.fail_with(httpx.ConnectError("cortado"))
    api.add(201, PAYOUT_PENDING)
    payout = call(
        client.connect.payouts,
        "create",
        amount=60000,
        destination=PAYOUT_DESTINATION,
        idempotency_key=IDEMPOTENCY_KEY,
    )
    assert payout.status == "pending"
    assert [r.headers["idempotency-key"] for r in api.requests] == [IDEMPOTENCY_KEY] * 2


# --- Identidad: identity.verifications.*, con la clave secreta ---------------------------------

VERIFICATIONS_URL = "https://api.raya.cash/v1/identity/verifications"


def test_identity_verification_create(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    api.add(201, VERIFICATION_PENDING)
    verification = call(
        client.identity.verifications,
        "create",
        expires_in=86400,
        return_url="https://tienda.example.com/cuenta",
        metadata={"plan": "pro"},
        external_reference="cliente-8812",
        type="document",
    )
    assert type(verification) is rayacash.IdentityVerification
    assert verification.object == "identity.verification"
    assert verification.status == "pending"
    assert verification.url == f"https://raya.cash/identity/{VERIFICATION_ID}"
    request = api.last
    assert (request.method, str(request.url)) == ("POST", VERIFICATIONS_URL)
    # El body va en el orden del contrato (identity/api_params.py), no en el de los kwargs.
    assert request.content == (
        b'{"type":"document","external_reference":"cliente-8812","metadata":{"plan":"pro"},'
        b'"return_url":"https://tienda.example.com/cuenta","expires_in":86400}'
    )
    assert request.headers["content-type"] == "application/json"
    assert request.headers["authorization"] == f"Bearer {TEST_KEY}"
    # Sin clave propia, generamos un UUID v4 para esta llamada, como en payments.create.
    key = request.headers["idempotency-key"]
    assert uuid.UUID(key).version == 4
    assert verification.last_response is not None
    assert verification.last_response.idempotency_key == key
    assert verification.last_response.http_status == 201


def test_identity_verification_create_biometric_sends_its_reference(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    api.add(201, VERIFICATION_BIOMETRIC_VERIFIED)
    verification = call(
        client.identity.verifications, "create", type="biometric", reference=VERIFICATION_ID
    )
    assert api.last.content == b'{"type":"biometric","reference":"idv_3kT9vQ2mXw7Lp0aBcD4eF6gH"}'
    assert verification.id == BIOMETRIC_ID
    assert verification.type == "biometric"
    assert verification.reference == VERIFICATION_ID


def test_identity_verification_create_sends_only_what_you_pass(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    api.add(201, VERIFICATION_PENDING)
    call(
        client.identity.verifications,
        "create",
        type="document",
        external_reference=None,
        metadata=None,
        return_url=None,
        expires_in=None,
        reference=None,
        idempotency_key="alta-cliente-8812",
    )
    assert api.last.content == b'{"type":"document"}'
    assert api.last.headers["idempotency-key"] == "alta-cliente-8812"


@pytest.mark.parametrize(
    ("kwargs", "error", "message"),
    [
        (
            {"metadata": [("plan", "pro")]},
            TypeError,
            "^metadata tiene que ser un dict de str a str",
        ),
        ({"metadata": "plan=pro"}, TypeError, "^metadata tiene que ser un dict"),
        ({"metadata": {1: "pro"}}, TypeError, "tienen que ser str"),
        ({"expires_in": 86400.0}, TypeError, "^expires_in tiene que ser un int"),
        ({"expires_in": "86400"}, TypeError, "^expires_in tiene que ser un int"),
        ({"expires_in": True}, TypeError, "^expires_in tiene que ser un int"),
        ({"idempotency_key": "con espacios"}, ValueError, "^idempotency_key"),
        ({"idempotency_key": ""}, ValueError, "^idempotency_key"),
        ({"idempotency_key": 1234}, TypeError, "^idempotency_key"),
        # Un parámetro que no existe, y la idempotency key con el nombre de Node.js.
        ({"expires": 3600}, TypeError, "expires"),
        ({"idempotencyKey": "k"}, TypeError, "idempotencyKey"),
    ],
)
def test_identity_verification_create_rejects_bad_shapes_before_sending(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    kwargs: dict[str, object],
    error: type[Exception],
    message: str,
) -> None:
    with pytest.raises(error, match=message):
        call(client.identity.verifications, "create", type="document", **kwargs)
    assert api.requests == []


def test_identity_verification_create_leaves_the_rest_to_the_api(
    client: rayacash.RayaClient, api: MockAPI
) -> None:
    # Sin type (o un type que no existe) la request sale igual: la API responde con el campo.
    api.add_error(400, "PARAMETER_MISSING", "Falta el parámetro type.", {"field": "type"})
    with pytest.raises(rayacash.InvalidRequestError) as info:
        client.identity.verifications.create(type=None)  # type: ignore[arg-type]
    assert info.value.code == "PARAMETER_MISSING"
    assert info.value.param == "type"
    assert api.last.content == b"{}"
    api.add_error(
        400,
        "PARAMETER_INVALID",
        "reference solo se usa con type biometric.",
        {"field": "reference"},
    )
    with pytest.raises(rayacash.InvalidRequestError) as info:
        client.identity.verifications.create(type="document", reference=VERIFICATION_ID)
    assert info.value.param == "reference"
    assert api.last_json() == {"type": "document", "reference": VERIFICATION_ID}
    assert len(api.requests) == 2  # los 4xx no se reintentan


def test_identity_verification_retrieve(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    api.add(200, VERIFICATION_VERIFIED)
    verification = call(client.identity.verifications, "retrieve", VERIFICATION_ID)
    assert type(verification) is rayacash.IdentityVerification
    assert verification.status == "verified"
    assert verification.person is not None
    assert verification.person.first_name == "María Laura"
    assert verification.person.document["copy"] == "A"
    assert verification.checks.registry.face_match == "hit"
    assert verification.amount == 1000
    request = api.last
    assert (request.method, str(request.url)) == ("GET", f"{VERIFICATIONS_URL}/{VERIFICATION_ID}")
    assert request.content == b""
    assert "content-type" not in request.headers
    assert "idempotency-key" not in request.headers
    assert request.headers["authorization"] == f"Bearer {TEST_KEY}"


def test_identity_verification_declined_has_its_reason(
    client: rayacash.RayaClient, api: MockAPI
) -> None:
    api.add(200, VERIFICATION_DECLINED)
    verification = client.identity.verifications.retrieve(VERIFICATION_ID)
    assert verification.status == "declined"
    assert verification.decline_reason is not None
    assert verification.decline_reason.code == "registry_data_mismatch"
    assert verification.person is None
    assert verification.amount is None


def test_identity_verification_options_per_call(
    client: rayacash.RayaClient, api: MockAPI, sleeps: list[float]
) -> None:
    api.add_error(503, "TEMPORARILY_UNAVAILABLE", headers={"Retry-After": "5"})
    with pytest.raises(rayacash.APIError) as info:
        client.identity.verifications.retrieve(
            VERIFICATION_ID,
            options={"api_key": OTHER_KEY, "timeout": 10, "max_network_retries": 0},
        )
    assert info.value.code == "TEMPORARILY_UNAVAILABLE"
    assert api.last.headers["authorization"] == f"Bearer {OTHER_KEY}"
    assert api.last.extensions["timeout"]["read"] == 10.0
    assert len(api.requests) == 1
    assert sleeps == []


@pytest.mark.parametrize("method", ["retrieve", "cancel", "files"])
@pytest.mark.parametrize(
    ("value", "message"),
    [
        ("", "no puede estar vacío"),
        ("   ", "no puede estar vacío"),
        (".", r'no puede ser "\." ni "\.\."'),
        ("..", r'no puede ser "\." ni "\.\."'),
    ],
)
def test_identity_verification_ids_fail_before_sending(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    method: str,
    value: str,
    message: str,
) -> None:
    with pytest.raises(ValueError, match=rf"^verification_id {message}\.$"):
        call(client.identity.verifications, method, value)
    assert api.requests == []


def test_identity_verification_ids_are_strings_and_are_encoded(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    for method in ("retrieve", "cancel", "files"):
        with pytest.raises(TypeError, match=r"^verification_id tiene que ser un str, no int\.$"):
            call(client.identity.verifications, method, 1234)
    assert api.requests == []
    api.add(200, VERIFICATION_PENDING)
    call(client.identity.verifications, "retrieve", "../cancel")
    assert api.last.url.raw_path == b"/v1/identity/verifications/..%2Fcancel"
    api.add(200, VERIFICATION_CANCELED)
    call(client.identity.verifications, "cancel", "idv_x/../files")
    assert api.last.url.raw_path == b"/v1/identity/verifications/idv_x%2F..%2Ffiles/cancel"


def test_identity_verification_list(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    api.add(200, VERIFICATION_LIST)
    page = call(
        client.identity.verifications,
        "list",
        cursor="c1",
        limit=50,
        created_lt="2026-10-25T00:00:00-03:00",
        created_gte=datetime(2026, 11, 10, 3, tzinfo=timezone.utc),
        external_reference="cliente 8812",
        type="document",
        status="verified",
    )
    assert type(page) is rayacash.ListObject
    assert [type(verification) for verification in page] == [rayacash.IdentityVerification] * 2
    assert page.data[0].id == BIOMETRIC_ID
    assert page.has_more is True
    assert page.next_cursor == NEXT_CURSOR
    request = api.last
    assert (request.method, request.url.path) == ("GET", "/v1/identity/verifications")
    # La query exacta: en el orden del contrato, y el datetime en ISO 8601 con su zona.
    assert request.url.query == (
        b"status=verified&type=document&external_reference=cliente+8812"
        b"&created_gte=2026-11-10T03%3A00%3A00%2B00%3A00"
        b"&created_lt=2026-10-25T00%3A00%3A00-03%3A00&limit=50&cursor=c1"
    )
    assert dict(request.url.params) == {
        "status": "verified",
        "type": "document",
        "external_reference": "cliente 8812",
        "created_gte": "2026-11-10T03:00:00+00:00",
        "created_lt": "2026-10-25T00:00:00-03:00",
        "limit": "50",
        "cursor": "c1",
    }
    assert request.content == b""
    assert "idempotency-key" not in request.headers


def test_identity_verification_list_without_filters(
    client: rayacash.RayaClient, api: MockAPI
) -> None:
    api.add(200, {**VERIFICATION_LIST, "has_more": False, "next_cursor": None})
    client.identity.verifications.list()
    assert str(api.last.url) == VERIFICATIONS_URL


@pytest.mark.parametrize(
    ("kwargs", "error", "message"),
    [
        ({"created_gte": datetime(2026, 11, 10)}, ValueError, "^created_gte necesita zona"),
        ({"created_lt": datetime(2026, 11, 11)}, ValueError, "^created_lt necesita zona"),
        ({"status": True}, TypeError, "^status no puede ser un bool"),
        ({"limit": 1.5}, TypeError, "^limit no acepta un float"),
        ({"limit": True}, TypeError, "^limit no puede ser un bool"),
        ({"type": ["document"]}, TypeError, "^type no acepta un list"),
        # Un filtro que no existe (direction es de transfers.list).
        ({"estado": "verified"}, TypeError, "estado"),
        ({"direction": "inbound"}, TypeError, "direction"),
    ],
)
def test_identity_verification_list_rejects_bad_filters_before_sending(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    kwargs: dict[str, object],
    error: type[Exception],
    message: str,
) -> None:
    with pytest.raises(error, match=message):
        call(client.identity.verifications, "list", **kwargs)
    assert api.requests == []


def test_identity_verification_cancel(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    api.add(200, VERIFICATION_CANCELED)
    verification = call(client.identity.verifications, "cancel", VERIFICATION_ID)
    assert type(verification) is rayacash.IdentityVerification
    assert verification.status == "canceled"
    request = api.last
    assert (request.method, str(request.url)) == (
        "POST",
        f"{VERIFICATIONS_URL}/{VERIFICATION_ID}/cancel",
    )
    assert request.content == b""  # cancelar va sin body
    assert "content-type" not in request.headers
    assert request.headers["content-length"] == "0"
    key = request.headers["idempotency-key"]
    assert uuid.UUID(key).version == 4
    assert verification.last_response is not None
    assert verification.last_response.idempotency_key == key


def test_identity_verification_cancel_with_your_key(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    api.add(200, VERIFICATION_CANCELED)
    verification = call(
        client.identity.verifications, "cancel", VERIFICATION_ID, idempotency_key="cancelar-8812"
    )
    assert api.last.headers["idempotency-key"] == "cancelar-8812"
    assert verification.last_response.idempotency_key == "cancelar-8812"
    with pytest.raises(ValueError, match=r"^idempotency_key tiene que tener de 1 a 255"):
        call(
            client.identity.verifications, "cancel", VERIFICATION_ID, idempotency_key="con espacios"
        )
    assert len(api.requests) == 1


def test_identity_verification_files(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    api.add(200, VERIFICATION_FILES)
    files = call(client.identity.verifications, "files", VERIFICATION_ID)
    assert type(files) is rayacash.IdentityVerificationFiles
    assert files.object == "identity.verification_files"
    assert type(files.front) is rayacash.IdentityVerificationFiles.File
    assert files.front.url == VERIFICATION_FILES["front"]["url"]
    assert files.selfie is not None
    assert files.selfie.expires_at == "2026-10-24T18:25:00Z"
    request = api.last
    assert (request.method, str(request.url)) == (
        "GET",
        f"{VERIFICATIONS_URL}/{VERIFICATION_ID}/files",
    )
    assert request.content == b""
    assert "idempotency-key" not in request.headers


def test_identity_verification_gets_take_no_idempotency_key(
    client: rayacash.RayaClient, api: MockAPI
) -> None:
    verifications: Any = client.identity.verifications  # llamadas que el type checker ya rechaza
    for method in ("retrieve", "files"):
        with pytest.raises(TypeError, match="idempotency_key"):
            getattr(verifications, method)(VERIFICATION_ID, idempotency_key="k")
    assert api.requests == []


def test_identity_verification_each_post_without_a_key_gets_its_own(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    # Una clave por llamada (no por cliente ni por proceso): dos altas iguales son dos altas.
    for _ in range(2):
        api.add(201, VERIFICATION_PENDING)
        call(client.identity.verifications, "create", type="document")
    for _ in range(2):
        api.add(200, VERIFICATION_CANCELED)
        call(client.identity.verifications, "cancel", VERIFICATION_ID)
    keys = [request.headers["idempotency-key"] for request in api.requests]
    assert len(set(keys)) == 4
    assert all(uuid.UUID(key).version == 4 for key in keys)


def test_identity_verification_create_retries_with_the_same_key(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    # La clave que generamos se reusa en el reintento: un corte nunca crea dos verificaciones.
    api.fail_with(httpx.ConnectError("cortado"))
    api.add(201, VERIFICATION_PENDING)
    verification = call(client.identity.verifications, "create", type="document")
    keys = [request.headers["idempotency-key"] for request in api.requests]
    assert len(keys) == 2
    assert keys[0] == keys[1]
    assert verification.last_response.idempotency_key == keys[0]


def test_identity_verification_not_found(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    api.add_error(404, "VERIFICATION_NOT_FOUND", "No encontramos esa verificación.")
    with pytest.raises(rayacash.NotFoundError) as info:
        call(client.identity.verifications, "retrieve", VERIFICATION_ID)
    assert info.value.code == "VERIFICATION_NOT_FOUND"
    assert info.value.http_status == 404
    assert info.value.message == "No encontramos esa verificación."
    assert info.value.request_id == "req_test00000000000000000001"
    assert info.value.data is None
    assert len(api.requests) == 1


def test_identity_verification_not_cancelable(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, sleeps: list[float]
) -> None:
    api.add_error(
        409,
        "VERIFICATION_NOT_CANCELABLE",
        "Solo podés cancelar verificaciones pending o in_progress.",
        {"status": "processing"},
    )
    with pytest.raises(rayacash.ConflictError) as info:
        call(client.identity.verifications, "cancel", VERIFICATION_ID, idempotency_key="c-1")
    assert type(info.value) is rayacash.ConflictError  # no es un IdempotencyError
    assert info.value.code == "VERIFICATION_NOT_CANCELABLE"
    assert info.value.data == {"status": "processing"}
    assert info.value.idempotency_key == "c-1"
    assert len(api.requests) == 1  # no se reintenta
    assert sleeps == []


def test_identity_verification_limit_is_not_retried(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, sleeps: list[float]
) -> None:
    # El tope de verificaciones de la cuenta: 429 con Retry-After: 3600, más de lo que esperamos.
    api.add_error(
        429,
        "RATE_LIMITED",
        "Llegaste al máximo de verificaciones por día.",
        {"limit": "daily"},
        headers={"Retry-After": "3600"},
    )
    with pytest.raises(rayacash.RateLimitError) as info:
        call(client.identity.verifications, "create", type="document")
    assert info.value.retry_after == 3600
    assert info.value.data == {"limit": "daily"}
    assert len(api.requests) == 1
    assert sleeps == []


def test_identity_is_not_available_in_the_sandbox_yet(api: MockAPI, call: Caller) -> None:
    # Una clave de prueba llega a la API, que responde 403: Identidad todavía no está disponible
    # en el sandbox.
    client = api.client(SANDBOX_KEY)
    api.add_error(
        403,
        "SANDBOX_NOT_SUPPORTED",
        "Este endpoint todavía no está disponible en un sandbox.",
    )
    with pytest.raises(rayacash.PermissionDeniedError) as info:
        call(client.identity.verifications, "create", type="document")
    assert info.value.code == "SANDBOX_NOT_SUPPORTED"
    assert info.value.http_status == 403
    assert len(api.requests) == 1


# --- Sandbox: test_helpers.payments.simulate_transfer, con la clave secreta de prueba ----------

SIMULATE_PATH = f"/v1/test/payments/{SANDBOX_PAYMENT_ID}/simulate_transfer"
NOT_PENDING_MESSAGE = "Solo podés simular la transferencia de un pago pendiente."


def test_simulate_transfer(api: MockAPI, call: Caller) -> None:
    sandbox = api.client(SANDBOX_KEY)
    api.add(200, SANDBOX_PAYMENT_SUCCEEDED)
    payment = call(sandbox.test_helpers.payments, "simulate_transfer", SANDBOX_PAYMENT_ID)
    assert type(payment) is rayacash.Payment
    assert payment.status == "succeeded"
    assert payment.amount_received == payment.amount == 2500
    assert payment.payer is not None
    assert payment.payer.name == "Pagador de prueba"  # siempre el mismo
    assert payment.bank_transfer.cvu.startswith("00000002")
    assert payment.bank_transfer.alias == "sandbox.no.transferir"
    assert payment.checkout_url == f"https://raya.cash/sandbox/pay/{SANDBOX_PAYMENT_ID}"
    request = api.last
    assert (request.method, str(request.url)) == ("POST", "https://api.raya.cash" + SIMULATE_PATH)
    # Sin amount no va body, como en un reembolso: el monto exacto del pago.
    assert request.content == b""
    assert "content-type" not in request.headers
    assert request.headers["content-length"] == "0"
    assert request.headers["authorization"] == f"Bearer {SANDBOX_KEY}"
    # Sin Idempotency-Key: el endpoint no la usa (simular otra vez responde PAYMENT_NOT_PENDING).
    assert "idempotency-key" not in request.headers
    assert payment.last_response is not None
    assert payment.last_response.idempotency_key is None
    assert payment.last_response.request_id == "req_test00000000000000000001"


def test_simulate_transfer_with_another_amount(api: MockAPI, call: Caller) -> None:
    sandbox = api.client(SANDBOX_KEY)
    # Menos que el pago: failed con amount_mismatch (en un sandbox no se devuelve solo).
    api.add(200, SANDBOX_PAYMENT_FAILED)
    payment = call(
        sandbox.test_helpers.payments, "simulate_transfer", SANDBOX_PAYMENT_ID, amount=1000
    )
    assert type(payment) is rayacash.Payment
    assert payment.status == "failed"
    assert payment.failure_code == "amount_mismatch"
    assert payment.amount_received == 1000
    assert payment.paid_at is None
    assert api.last.content == b'{"amount":1000}'
    assert api.last.headers["content-type"] == "application/json"
    assert "idempotency-key" not in api.last.headers
    # Más que el pago: succeeded, con amount_received en lo simulado.
    api.add(200, SANDBOX_PAYMENT_OVERPAID)
    payment = call(
        sandbox.test_helpers.payments,
        "simulate_transfer",
        SANDBOX_PAYMENT_ID,
        amount=Decimal("4000.00"),
    )
    assert payment.status == "succeeded"
    assert payment.amount_received == 4000
    assert api.last.content == b'{"amount":4000}'
    assert "idempotency-key" not in api.last.headers


def test_simulate_transfer_of_an_open_amount_payment_needs_an_amount(
    api: MockAPI, call: Caller
) -> None:
    sandbox = api.client(SANDBOX_KEY)
    api.add(201, SANDBOX_PAYMENT_OPEN_PENDING)
    payment = call(sandbox.payments, "create", description="Donación")
    assert payment.amount is None
    assert payment.checkout_url == f"https://raya.cash/sandbox/pay/{SANDBOX_PAYMENT_ID}"
    # Sin amount va sin body, como siempre: no hay monto exacto que simular y responde la API.
    api.add_error(400, "PARAMETER_MISSING", "Falta el parámetro amount.", {"field": "amount"})
    with pytest.raises(rayacash.InvalidRequestError) as info:
        call(sandbox.test_helpers.payments, "simulate_transfer", SANDBOX_PAYMENT_ID)
    assert info.value.code == "PARAMETER_MISSING"
    assert info.value.param == "amount"
    assert info.value.http_status == 400
    assert api.last.content == b""
    # Con amount, succeeded por lo simulado (nunca failed): amount y amount_received en ese monto.
    api.add(200, SANDBOX_PAYMENT_OPEN_SUCCEEDED)
    paid = call(
        sandbox.test_helpers.payments, "simulate_transfer", SANDBOX_PAYMENT_ID, amount="1500.50"
    )
    assert api.last.content == b'{"amount":1500.5}'
    assert "idempotency-key" not in api.last.headers
    assert type(paid) is rayacash.Payment
    assert paid.status == "succeeded"
    assert paid.failure_code is None
    assert paid.amount == paid.amount_received == 1500.5
    assert paid.to_dict() == SANDBOX_PAYMENT_OPEN_SUCCEEDED
    assert len(api.requests) == 3  # el 400 no se reintenta


@pytest.mark.parametrize(
    ("amount", "expected"),
    [
        (1000, b"1000"),
        (1000.5, b"1000.5"),
        (Decimal("1000.50"), b"1000.5"),
        ("1000.50", b"1000.5"),
        (None, None),
    ],
)
def test_simulate_transfer_amount_forms(
    api: MockAPI, amount: rayacash.Amount | None, expected: bytes | None
) -> None:
    api.add(200, SANDBOX_PAYMENT_FAILED)
    api.client(SANDBOX_KEY).test_helpers.payments.simulate_transfer(
        SANDBOX_PAYMENT_ID, amount=amount
    )
    # Un número JSON exacto, como el amount de payments.create. Con None, sin body.
    assert api.last.content == (b'{"amount":' + expected + b"}" if expected else b"")


def test_simulate_transfer_of_a_connect_order(api: MockAPI, call: Caller) -> None:
    # El id de una orden de una app del sandbox, con la clave secreta de prueba de la cuenta dueña
    # de la app (no con el access_token del usuario de prueba): vuelve el connect.order.
    sandbox = api.client(SANDBOX_KEY)
    api.add(200, SANDBOX_ORDER_SUCCEEDED)
    order = call(sandbox.test_helpers.payments, "simulate_transfer", SANDBOX_ORDER_ID)
    assert type(order) is rayacash.ConnectOrder
    assert order.object == "connect.order"
    assert order.status == "succeeded"
    assert (order.fee, order.net_amount) == (10, 1490)
    assert type(order["items"][0]) is rayacash.ConnectOrder.Item
    request = api.last
    assert (request.method, request.url.path) == (
        "POST",
        f"/v1/test/payments/{SANDBOX_ORDER_ID}/simulate_transfer",
    )
    assert request.content == b""
    assert request.headers["authorization"] == f"Bearer {SANDBOX_KEY}"
    assert "idempotency-key" not in request.headers


def test_simulate_transfer_of_a_payment_that_is_not_pending(
    api: MockAPI, call: Caller, sleeps: list[float]
) -> None:
    api.add_error(409, "PAYMENT_NOT_PENDING", NOT_PENDING_MESSAGE, {"status": "succeeded"})
    with pytest.raises(rayacash.ConflictError) as info:
        call(api.client(SANDBOX_KEY).test_helpers.payments, "simulate_transfer", SANDBOX_PAYMENT_ID)
    assert type(info.value) is rayacash.ConflictError  # no es un IdempotencyError
    assert info.value.code == "PAYMENT_NOT_PENDING"
    assert info.value.http_status == 409
    assert info.value.message == NOT_PENDING_MESSAGE
    assert info.value.data == {"status": "succeeded"}
    assert info.value.idempotency_key is None
    assert len(api.requests) == 1  # no se reintenta
    assert sleeps == []


def test_simulate_transfer_of_an_unknown_payment(api: MockAPI, call: Caller) -> None:
    # Un id de otro sandbox, de un pago real o que no existe: los tres dan lo mismo.
    api.add_error(404, "PAYMENT_NOT_FOUND", "No encontramos ese pago.")
    with pytest.raises(rayacash.NotFoundError) as info:
        call(api.client(SANDBOX_KEY).test_helpers.payments, "simulate_transfer", PAYMENT_ID)
    assert info.value.code == "PAYMENT_NOT_FOUND"
    assert info.value.http_status == 404
    assert info.value.data is None
    assert api.last.url.path == f"/v1/test/payments/{PAYMENT_ID}/simulate_transfer"
    assert len(api.requests) == 1


def test_simulate_transfer_with_a_real_key_is_sandbox_only(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    # El SDK no decide por la clave: la manda, y la API responde que el helper es solo del sandbox.
    message = "Este endpoint solo funciona en un sandbox: usá una credencial de prueba."
    api.add_error(403, "SANDBOX_ONLY", message)
    with pytest.raises(rayacash.PermissionDeniedError) as info:
        call(client.test_helpers.payments, "simulate_transfer", PAYMENT_ID)
    assert info.value.code == "SANDBOX_ONLY"
    assert info.value.http_status == 403
    assert info.value.message == message
    assert api.last.headers["authorization"] == f"Bearer {TEST_KEY}"
    assert len(api.requests) == 1


def test_simulate_transfer_retries_a_cut_without_an_idempotency_key(
    api: MockAPI, call: Caller, sleeps: list[float]
) -> None:
    # Sin Idempotency-Key, un corte igual se reintenta. Si el primer intento llegó y simuló, el
    # reintento responde PAYMENT_NOT_PENDING: el pago nunca se simula dos veces.
    api.fail_with(httpx.ReadTimeout("lento"))
    api.add_error(409, "PAYMENT_NOT_PENDING", NOT_PENDING_MESSAGE, {"status": "succeeded"})
    with pytest.raises(rayacash.ConflictError) as info:
        call(api.client(SANDBOX_KEY).test_helpers.payments, "simulate_transfer", SANDBOX_PAYMENT_ID)
    assert info.value.code == "PAYMENT_NOT_PENDING"
    assert info.value.idempotency_key is None
    assert len(api.requests) == 2
    assert all("idempotency-key" not in request.headers for request in api.requests)
    assert sleeps == [0.5]


def test_simulate_transfer_connection_errors_promise_no_idempotency_key(api: MockAPI) -> None:
    for _ in range(3):
        api.fail_with(httpx.ConnectError("sin red"))
    with pytest.raises(rayacash.APIConnectionError) as info:
        api.client(SANDBOX_KEY).test_helpers.payments.simulate_transfer(SANDBOX_PAYMENT_ID)
    assert info.value.code == "NETWORK_ERROR"
    assert info.value.idempotency_key is None
    assert "Idempotency-Key" not in info.value.message
    assert len(api.requests) == 3


def test_simulate_transfer_rejects_bad_input_before_sending(api: MockAPI, call: Caller) -> None:
    payments = api.client(SANDBOX_KEY).test_helpers.payments
    with pytest.raises(ValueError, match=r"^payment_id no puede estar vacío"):
        call(payments, "simulate_transfer", " ")
    for value in (".", ".."):
        with pytest.raises(ValueError, match=r'^payment_id no puede ser "\." ni "\.\."\.$'):
            call(payments, "simulate_transfer", value)
    with pytest.raises(TypeError, match=r"^payment_id tiene que ser un str"):
        call(payments, "simulate_transfer", None)
    with pytest.raises(TypeError, match=r"^amount no puede ser un bool"):
        call(payments, "simulate_transfer", SANDBOX_PAYMENT_ID, amount=True)
    with pytest.raises(ValueError, match=r"^amount 'mil' no es un número"):
        call(payments, "simulate_transfer", SANDBOX_PAYMENT_ID, amount="mil")
    with pytest.raises(ValueError, match=r"^amount tiene que ser un número finito"):
        call(payments, "simulate_transfer", SANDBOX_PAYMENT_ID, amount=float("nan"))
    # Sin idempotency_key: ni como parámetro ni en options.
    with pytest.raises(TypeError, match="idempotency_key"):
        call(payments, "simulate_transfer", SANDBOX_PAYMENT_ID, idempotency_key="k")
    with pytest.raises(TypeError, match="idempotency_key"):
        call(payments, "simulate_transfer", SANDBOX_PAYMENT_ID, options={"idempotency_key": "k"})
    assert api.requests == []


def test_simulate_transfer_encodes_the_id(api: MockAPI) -> None:
    api.add_error(404, "PAYMENT_NOT_FOUND", "No encontramos ese pago.")
    with pytest.raises(rayacash.NotFoundError):
        api.client(SANDBOX_KEY).test_helpers.payments.simulate_transfer("../balance")
    assert api.last.url.raw_path == b"/v1/test/payments/..%2Fbalance/simulate_transfer"


def test_simulate_transfer_with_the_key_per_call(client: rayacash.RayaClient, api: MockAPI) -> None:
    # Un cliente con la clave real puede pasar la de prueba para una sola llamada.
    api.add(200, SANDBOX_PAYMENT_SUCCEEDED)
    client.test_helpers.payments.simulate_transfer(
        SANDBOX_PAYMENT_ID, options={"api_key": SANDBOX_KEY, "timeout": 10}
    )
    assert api.last.headers["authorization"] == f"Bearer {SANDBOX_KEY}"
    assert api.last.extensions["timeout"]["read"] == 10.0
    assert "idempotency-key" not in api.last.headers


def test_simulate_transfer_needs_a_payment_or_an_order(api: MockAPI, call: Caller) -> None:
    api.add(200, BALANCE)
    payments = api.client(SANDBOX_KEY).test_helpers.payments
    with pytest.raises(rayacash.APIError, match="no es un Payment ni un ConnectOrder") as info:
        call(payments, "simulate_transfer", SANDBOX_PAYMENT_ID)
    # Con la respuesta, como todo error de la API.
    error = info.value
    assert error.code == "INVALID_RESPONSE"
    assert error.http_status == 200
    assert error.request_id == "req_test00000000000000000001"
    assert error.headers["raya-request-id"] == error.request_id
    assert error.http_body is not None
    assert json.loads(error.http_body) == BALANCE
    assert error.idempotency_key is None
    assert len(api.requests) == 1


def test_simulate_transfer_without_object_is_a_payment(api: MockAPI) -> None:
    # La clase sale de object; sin object, Payment es el respaldo (como en los otros SDKs).
    body = {key: value for key, value in SANDBOX_PAYMENT_SUCCEEDED.items() if key != "object"}
    api.add(200, body)
    payment = api.client(SANDBOX_KEY).test_helpers.payments.simulate_transfer(SANDBOX_PAYMENT_ID)
    assert type(payment) is rayacash.Payment
    assert payment.to_dict() == body


# --- Raya PSP: psp.customers.*, psp.transfers.* y psp.balance, con la clave secreta -----------

PSP_CUSTOMERS_URL = "https://api.raya.cash/v1/psp/customers"
PSP_TRANSFERS_URL = "https://api.raya.cash/v1/psp/transfers"
PSP_CUSTOMER_ACTIONS = ["block", "unblock", "close", "recreate"]
# El orden de CREATE_FIELDS de la API (pspexternal/api_params.py): el del body de create.
PSP_CREATE_FIELDS = [
    "identity_verification",
    "tax_id",
    "name",
    "person_type",
    "document_front_url",
    "document_back_url",
    "selfie_url",
    "external_reference",
    "metadata",
]
# Las tres formas de crear un cliente: con Identidad alcanza la verificación; sin ella, los datos
# de una persona humana con sus fotos (psp.PHOTOS_BODY) o los de una persona jurídica.
PSP_IDENTITY_PROOF: dict[str, Any] = {"identity_verification": VERIFICATION_ID}
PSP_COMPANY: dict[str, Any] = {
    "tax_id": psp.COMPANY_TAX_ID,
    "name": psp.COMPANY_NAME,
    "person_type": "J",
}
# La pista de los TypeError de tax_id y name, que solo se piden sin identity_verification.
PSP_IDENTITY_HINT = (
    " Si tu cliente se verificó con Raya Identity, mandá solo identity_verification."
)
# El 400 de la API si identity_verification viene con algún dato o foto (en data.field, el primero
# de esos campos en el orden de CREATE_FIELDS).
PSP_ONLY_THE_VERIFICATION = (
    "Con identity_verification no mandes tax_id, name, person_type ni fotos: los tomamos de la "
    "verificación."
)


def test_psp_customer_create(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    # Con Identidad alcanza la verificación: el CUIL, el nombre y el sexo salen de ahí.
    api.add(201, psp.CUSTOMER_ACTIVE)
    customer = call(
        client.psp.customers,
        "create",
        metadata={"plan": "pro"},
        external_reference="cliente-8812",
        identity_verification=VERIFICATION_ID,
    )
    assert type(customer) is rayacash.PspCustomer
    assert customer.object == "psp.customer"
    assert customer.id == psp.CUSTOMER_ID
    assert customer.status == "active"
    assert customer.balance == 0
    assert type(customer.cvu) is rayacash.PspCustomer.Cvu
    assert customer.cvu.account == psp.CUSTOMER_ACCOUNT
    assert customer.cvu.alias == "maria_ejemplo"
    assert customer.identity_verification == VERIFICATION_ID
    # Lo que no mandaste vuelve en la respuesta: el CUIL y el nombre de la verificación.
    assert (customer.tax_id, customer.name, customer.person_type) == (
        psp.TAX_ID,
        psp.CUSTOMER_NAME,
        "F",
    )
    request = api.last
    assert (request.method, str(request.url)) == ("POST", PSP_CUSTOMERS_URL)
    # El body va en el orden de la API (CREATE_FIELDS de api_params.py), no en el de los kwargs.
    assert request.content == (
        b'{"identity_verification":"idv_3kT9vQ2mXw7Lp0aBcD4eF6gH",'
        b'"external_reference":"cliente-8812","metadata":{"plan":"pro"}}'
    )
    assert api.last_json() == psp.CREATE_BODY
    assert request.headers["content-type"] == "application/json"
    assert request.headers["authorization"] == f"Bearer {TEST_KEY}"
    # Sin clave propia, generamos un UUID v4 para esta llamada, como en payments.create.
    key = request.headers["idempotency-key"]
    assert uuid.UUID(key).version == 4
    assert customer.last_response is not None
    assert customer.last_response.idempotency_key == key
    assert customer.last_response.http_status == 201


def test_psp_customer_create_with_the_photos_is_202_verifying(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    # Sin Identidad (tu propio KYC u otro proveedor), una persona humana lleva sus datos y las tres
    # fotos, sin gender: el sexo lo leemos del frente del DNI.
    api.add(202, psp.CUSTOMER_VERIFYING)
    customer = call(
        client.psp.customers,
        "create",
        external_reference="cliente-8812",
        selfie_url=psp.PHOTO_URLS["selfie_url"],
        document_back_url=psp.PHOTO_URLS["document_back_url"],
        document_front_url=psp.PHOTO_URLS["document_front_url"],
        person_type="F",
        name=psp.CUSTOMER_NAME,
        tax_id=psp.TAX_ID,
        idempotency_key="alta-cliente-8812",
    )
    assert type(customer) is rayacash.PspCustomer
    assert customer.status == "verifying"
    assert customer.cvu is None
    assert customer.identity_verification is None
    assert customer.last_response is not None
    assert customer.last_response.http_status == 202
    assert api.last_json() == psp.PHOTOS_BODY
    assert list(api.last_json()) == [
        "tax_id",
        "name",
        "person_type",
        "document_front_url",
        "document_back_url",
        "selfie_url",
        "external_reference",
    ]
    assert api.last.headers["idempotency-key"] == "alta-cliente-8812"


def test_psp_customer_create_of_a_company_stays_in_review(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    # Una persona jurídica no lleva prueba biométrica: la API valida el CUIT contra el Registro
    # Nacional de Sociedades y la deja en revisión (202 verifying).
    api.add(202, psp.COMPANY_VERIFYING)
    company = call(
        client.psp.customers,
        "create",
        external_reference="cliente-8813",
        person_type="J",
        name=psp.COMPANY_NAME,
        tax_id=psp.COMPANY_TAX_ID,
    )
    assert company.person_type == "J"
    assert company.status == "verifying"
    assert company.metadata == {}
    assert api.last.content == (
        b'{"tax_id":"30712345672","name":"Distribuidora Ejemplo S. A.","person_type":"J",'
        b'"external_reference":"cliente-8813"}'
    )


def test_psp_customer_create_sends_the_body_in_the_order_of_the_api(
    client: rayacash.RayaClient, api: MockAPI
) -> None:
    # Con todo junto (la API lo rechaza: identity_verification va sola), el orden sigue siendo el
    # de CREATE_FIELDS, con identity_verification primero.
    api.add(201, psp.CUSTOMER_ACTIVE)
    customers: Any = client.psp.customers  # una llamada que el type checker ya rechaza
    customers.create(
        metadata={"plan": "pro"},
        external_reference="cliente-8812",
        **psp.PHOTO_URLS,
        person_type="F",
        name=psp.CUSTOMER_NAME,
        tax_id=psp.TAX_ID,
        identity_verification=VERIFICATION_ID,
    )
    assert list(api.last_json()) == PSP_CREATE_FIELDS


def test_psp_customer_create_sends_only_what_you_pass(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    api.add(201, psp.CUSTOMER_ACTIVE)
    call(
        client.psp.customers,
        "create",
        **PSP_IDENTITY_PROOF,
        tax_id=None,
        name=None,
        person_type=None,
        document_front_url=None,
        document_back_url=None,
        selfie_url=None,
        external_reference=None,
        metadata=None,
        idempotency_key=None,
    )
    assert api.last_json() == PSP_IDENTITY_PROOF
    assert uuid.UUID(api.last.headers["idempotency-key"]).version == 4


@pytest.mark.parametrize(
    ("base", "kwargs", "error", "message"),
    [
        # identity_verification, si viene, es el id de la verificación: un str, no el objeto.
        (
            {},
            {"identity_verification": 1234},
            TypeError,
            r"^identity_verification tiene que ser un string con el id de una verificación de "
            r"Identidad \(idv_…\), no int\.$",
        ),
        (
            psp.PHOTOS_BODY,
            {
                "identity_verification": rayacash.IdentityVerification.construct_from(
                    VERIFICATION_VERIFIED
                )
            },
            TypeError,
            r"^identity_verification tiene que ser un string .*, no IdentityVerification\.$",
        ),
        # Sin identity_verification, tax_id y name son str obligatorios, con la pista de Identidad.
        (
            {},
            {},
            TypeError,
            r"^tax_id tiene que ser un str: el CUIL o CUIT de tu cliente, 11 dígitos sin guiones\."
            + re.escape(PSP_IDENTITY_HINT)
            + "$",
        ),
        (psp.PHOTOS_BODY, {"tax_id": 27123456781}, TypeError, "^tax_id tiene que ser un str"),
        (PSP_COMPANY, {"tax_id": None}, TypeError, "^tax_id tiene que ser un str"),
        (
            PSP_COMPANY,
            {"identity_verification": None, "tax_id": 30712345672},
            TypeError,
            "^tax_id tiene que ser un str",
        ),
        (
            PSP_COMPANY,
            {"name": None},
            TypeError,
            r"^name tiene que ser un str: el nombre y apellido de tu cliente, o su razón social\."
            + re.escape(PSP_IDENTITY_HINT)
            + "$",
        ),
        (psp.PHOTOS_BODY, {"name": ["María", "Ejemplo"]}, TypeError, "^name tiene que ser un str"),
        (
            PSP_IDENTITY_PROOF,
            {"metadata": [("plan", "pro")]},
            TypeError,
            "^metadata tiene que ser un dict de str a str",
        ),
        (psp.PHOTOS_BODY, {"metadata": "plan=pro"}, TypeError, "^metadata tiene que ser un dict"),
        (PSP_COMPANY, {"metadata": {1: "pro"}}, TypeError, "tienen que ser str"),
        (PSP_IDENTITY_PROOF, {"idempotency_key": "con espacios"}, ValueError, "^idempotency_key"),
        (PSP_IDENTITY_PROOF, {"idempotency_key": ""}, ValueError, "^idempotency_key"),
        (PSP_IDENTITY_PROOF, {"idempotency_key": 1234}, TypeError, "^idempotency_key"),
        # Sin términos ni gender: la API no los recibe (y respondería PARAMETER_UNKNOWN).
        (
            PSP_IDENTITY_PROOF,
            {"terms_accepted_at": "2026-10-24T13:05:00-03:00"},
            TypeError,
            "terms_accepted_at",
        ),
        (psp.PHOTOS_BODY, {"gender": "F"}, TypeError, "gender"),
        # Los nombres de Node.js no son de Python.
        (
            PSP_IDENTITY_PROOF,
            {"identityVerification": VERIFICATION_ID},
            TypeError,
            "identityVerification",
        ),
        (PSP_COMPANY, {"taxId": psp.TAX_ID}, TypeError, "taxId"),
        (PSP_IDENTITY_PROOF, {"idempotencyKey": "k"}, TypeError, "idempotencyKey"),
    ],
)
def test_psp_customer_create_rejects_bad_shapes_before_sending(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    base: dict[str, object],
    kwargs: dict[str, object],
    error: type[Exception],
    message: str,
) -> None:
    with pytest.raises(error, match=message):
        call(client.psp.customers, "create", **{**base, **kwargs})
    assert api.requests == []


@pytest.mark.parametrize(
    ("kwargs", "code", "message", "field"),
    [
        # Con identity_verification, un dato o una foto de más (aunque no sea un str: con la
        # verificación, el SDK no mira tax_id ni name).
        (
            {**PSP_IDENTITY_PROOF, "tax_id": psp.TAX_ID},
            "PARAMETER_INVALID",
            PSP_ONLY_THE_VERIFICATION,
            "tax_id",
        ),
        (
            {**PSP_IDENTITY_PROOF, "name": ["María", "Ejemplo"]},
            "PARAMETER_INVALID",
            PSP_ONLY_THE_VERIFICATION,
            "name",
        ),
        (
            {**PSP_IDENTITY_PROOF, "person_type": "F", **psp.PHOTO_URLS},
            "PARAMETER_INVALID",
            PSP_ONLY_THE_VERIFICATION,
            "person_type",
        ),
        # La verificación tiene que dar un CUIL válido y no ser de la persona titular de tu cuenta.
        (
            PSP_IDENTITY_PROOF,
            "PARAMETER_INVALID",
            "Esa verificación no tiene un CUIL válido: creá el cliente con tax_id, name, "
            "person_type y las fotos.",
            "identity_verification",
        ),
        (
            PSP_IDENTITY_PROOF,
            "PARAMETER_INVALID",
            "identity_verification no puede ser de la persona titular de tu cuenta.",
            "identity_verification",
        ),
        # Uno vacío es un str y viaja: para la API es como no mandarlo, y faltan los datos.
        (
            {"identity_verification": ""},
            "PARAMETER_MISSING",
            "Falta el parámetro tax_id.",
            "tax_id",
        ),
        # Sin identity_verification: una persona humana sin las fotos, una jurídica con fotos, sin
        # person_type o con uno que no coincide con el CUIL o CUIT.
        (
            {"tax_id": psp.TAX_ID, "name": psp.CUSTOMER_NAME, "person_type": "F"},
            "PARAMETER_MISSING",
            "Falta el parámetro document_front_url.",
            "document_front_url",
        ),
        (
            {**PSP_COMPANY, **psp.PHOTO_URLS},
            "PARAMETER_INVALID",
            "document_front_url solo se usa con person_type F.",
            "document_front_url",
        ),
        (
            {"tax_id": psp.TAX_ID, "name": psp.CUSTOMER_NAME, "person_type": None},
            "PARAMETER_MISSING",
            "Falta el parámetro person_type.",
            "person_type",
        ),
        (
            {**PSP_COMPANY, "person_type": "F", **psp.PHOTO_URLS},
            "PARAMETER_INVALID",
            "person_type no coincide con tax_id: un CUIL de persona humana empieza con 20, 23, 24 "
            "o 27 y un CUIT de persona jurídica, con 30, 33 o 34.",
            "person_type",
        ),
    ],
)
def test_psp_customer_create_leaves_the_rest_to_the_api(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    kwargs: dict[str, Any],
    code: str,
    message: str,
    field: str,
) -> None:
    # La coherencia entre identity_verification, los datos, person_type y las fotos la valida la
    # API y responde con data.field: el SDK no duplica sus reglas y manda lo que vino.
    api.add_error(400, code, message, {"field": field})
    with pytest.raises(rayacash.InvalidRequestError) as info:
        call(client.psp.customers, "create", **kwargs)
    assert info.value.code == code
    assert info.value.message == message
    assert info.value.param == field
    sent = {name: value for name, value in kwargs.items() if value is not None}
    assert api.last_json() == sent
    assert list(api.last_json()) == [name for name in PSP_CREATE_FIELDS if name in sent]
    assert len(api.requests) == 1  # los 4xx no se reintentan


@pytest.mark.parametrize(
    ("kwargs", "status", "code", "data", "cls"),
    [
        (PSP_IDENTITY_PROOF, 403, "PSP_NOT_ACTIVATED", None, rayacash.PermissionDeniedError),
        # Ya tenés un cliente con ese CUIL o CUIT, o ya usaste esa verificación para otro.
        (
            PSP_IDENTITY_PROOF,
            409,
            "CUSTOMER_ALREADY_EXISTS",
            {"customer": psp.CUSTOMER_ID},
            rayacash.ConflictError,
        ),
        (
            psp.PHOTOS_BODY,
            409,
            "CUSTOMER_ALREADY_EXISTS",
            {"customer": psp.CUSTOMER_ID},
            rayacash.ConflictError,
        ),
        # Solo una persona jurídica: su razón social no es la del Registro Nacional de Sociedades.
        (
            PSP_COMPANY,
            422,
            "CUSTOMER_DATA_MISMATCH",
            {"field": "name"},
            rayacash.UnprocessableEntityError,
        ),
        (PSP_COMPANY, 422, "TAX_ID_NOT_REGISTERED", None, rayacash.UnprocessableEntityError),
    ],
)
def test_psp_customer_create_errors_are_not_retried(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    sleeps: list[float],
    kwargs: dict[str, Any],
    status: int,
    code: str,
    data: dict[str, Any] | None,
    cls: type[rayacash.RayaError],
) -> None:
    api.add_error(status, code, psp.ERROR_MESSAGES[code], data)
    with pytest.raises(cls) as info:
        call(client.psp.customers, "create", **kwargs, idempotency_key="alta-8812")
    assert type(info.value) is cls  # un 409 de estos no es un IdempotencyError
    assert info.value.code == code
    assert info.value.message == psp.ERROR_MESSAGES[code]
    assert info.value.http_status == status
    assert info.value.data == data
    assert info.value.idempotency_key == "alta-8812"
    assert len(api.requests) == 1
    assert sleeps == []


def test_psp_customer_create_retries_bank_unavailable_with_the_same_key(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, sleeps: list[float]
) -> None:
    # El banco no respondió antes del alta: no se creó nada. Retry-After: 60 todavía se espera, y
    # el reintento lleva la misma Idempotency-Key.
    for _ in range(2):
        api.add_error(
            503,
            "BANK_UNAVAILABLE",
            "No pudimos completar la operación. Probá de nuevo en unos minutos.",
            headers={"Retry-After": "60"},
        )
    api.add(201, psp.CUSTOMER_ACTIVE)
    customer = call(client.psp.customers, "create", **PSP_IDENTITY_PROOF)
    assert customer.status == "active"
    keys = [request.headers["idempotency-key"] for request in api.requests]
    assert len(keys) == 3
    assert len(set(keys)) == 1
    assert sleeps == [60.0, 60.0]


def test_psp_customer_limit_is_not_retried(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, sleeps: list[float]
) -> None:
    # El tope de clientes de tu cuenta: 429 con Retry-After: 3600, más de lo que esperamos.
    api.add_error(
        429,
        "RATE_LIMITED",
        "Llegaste al máximo de clientes de tu cuenta.",
        {"limit": "customers_live_per_owner"},
        headers={"Retry-After": "3600"},
    )
    with pytest.raises(rayacash.RateLimitError) as info:
        call(client.psp.customers, "create", **PSP_IDENTITY_PROOF)
    assert info.value.retry_after == 3600
    assert info.value.data == {"limit": "customers_live_per_owner"}
    assert len(api.requests) == 1
    assert sleeps == []


def test_psp_customer_retrieve(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add(200, psp.CUSTOMER_WITH_BALANCE)
    customer = call(client.psp.customers, "retrieve", psp.CUSTOMER_ID)
    assert type(customer) is rayacash.PspCustomer
    assert customer.balance == 23649.5
    assert customer.metadata == {"plan": "pro"}
    request = api.last
    assert (request.method, str(request.url)) == (
        "GET",
        f"{PSP_CUSTOMERS_URL}/{psp.CUSTOMER_ID}",
    )
    assert request.content == b""
    assert "content-type" not in request.headers
    assert "idempotency-key" not in request.headers
    assert request.headers["authorization"] == f"Bearer {TEST_KEY}"


def test_psp_customer_rejected_and_failed_have_their_reason(
    client: rayacash.RayaClient, api: MockAPI
) -> None:
    api.add(200, psp.CUSTOMER_REJECTED)
    rejected = client.psp.customers.retrieve(psp.CUSTOMER_ID)
    assert rejected.status == "rejected"
    assert type(rejected.decline_reason) is rayacash.PspCustomer.DeclineReason
    assert rejected.decline_reason.code == "face_mismatch"
    api.add(200, psp.CUSTOMER_FAILED)
    failed = client.psp.customers.retrieve(psp.CUSTOMER_ID)
    assert failed.decline_reason is not None
    assert failed.decline_reason.code == "bank_rejected"
    assert failed.cvu is None


def test_psp_customer_not_found(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add_error(404, "CUSTOMER_NOT_FOUND", psp.ERROR_MESSAGES["CUSTOMER_NOT_FOUND"])
    with pytest.raises(rayacash.NotFoundError) as info:
        call(client.psp.customers, "retrieve", psp.COMPANY_ID)
    assert info.value.code == "CUSTOMER_NOT_FOUND"
    assert info.value.http_status == 404
    assert info.value.message == "No encontramos ese cliente."
    assert info.value.data is None
    assert info.value.param is None
    assert len(api.requests) == 1


@pytest.mark.parametrize("method", ["retrieve", "retrieve_balance", *PSP_CUSTOMER_ACTIONS])
@pytest.mark.parametrize(
    ("value", "message"),
    [
        ("", "no puede estar vacío"),
        ("   ", "no puede estar vacío"),
        (".", r'no puede ser "\." ni "\.\."'),
        ("..", r'no puede ser "\." ni "\.\."'),
    ],
)
def test_psp_customer_ids_fail_before_sending(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    method: str,
    value: str,
    message: str,
) -> None:
    with pytest.raises(ValueError, match=rf"^customer_id {message}\.$"):
        call(client.psp.customers, method, value)
    assert api.requests == []


def test_psp_ids_are_strings_and_are_encoded(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    for method in ("retrieve", "retrieve_balance", *PSP_CUSTOMER_ACTIONS):
        with pytest.raises(TypeError, match=r"^customer_id tiene que ser un str, no int\.$"):
            call(client.psp.customers, method, 1234)
    with pytest.raises(TypeError, match=r"^transfer_id tiene que ser un str, no int\.$"):
        call(client.psp.transfers, "retrieve", 1234)
    assert api.requests == []
    # Un id sin el formato pspc_ no se valida acá: lo responde la API (404). Viaja codificado.
    api.add(200, psp.CUSTOMER_ACTIVE)
    call(client.psp.customers, "retrieve", "../balance")
    assert api.last.url.raw_path == b"/v1/psp/customers/..%2Fbalance"
    api.add(200, psp.CUSTOMER_BLOCKED)
    call(client.psp.customers, "block", "pspc_x/../close")
    assert api.last.url.raw_path == b"/v1/psp/customers/pspc_x%2F..%2Fclose/block"
    api.add(200, psp.TRANSFER_INBOUND)
    call(client.psp.transfers, "retrieve", "pspt x")
    assert api.last.url.raw_path == b"/v1/psp/transfers/pspt%20x"


def test_psp_customer_list(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add(200, psp.CUSTOMER_LIST)
    page = call(
        client.psp.customers,
        "list",
        cursor="c1",
        limit=50,
        created_lt="2026-10-25T00:00:00-03:00",
        created_gte=datetime(2026, 10, 24, 3, tzinfo=timezone.utc),
        external_reference="cliente 8812",
        status="active",
    )
    assert type(page) is rayacash.ListObject
    assert [type(customer) for customer in page] == [rayacash.PspCustomer] * 2
    assert [customer.id for customer in page] == [psp.COMPANY_ID, psp.CUSTOMER_ID]
    assert page.data[0].person_type == "J"
    assert page.has_more is False
    assert page.next_cursor is None
    request = api.last
    assert (request.method, request.url.path) == ("GET", "/v1/psp/customers")
    # La query exacta: en el orden de la API, y el datetime en ISO 8601 con su zona.
    assert request.url.query == (
        b"status=active&external_reference=cliente+8812"
        b"&created_gte=2026-10-24T03%3A00%3A00%2B00%3A00"
        b"&created_lt=2026-10-25T00%3A00%3A00-03%3A00&limit=50&cursor=c1"
    )
    assert request.content == b""
    assert "idempotency-key" not in request.headers


def test_psp_customer_list_without_filters(client: rayacash.RayaClient, api: MockAPI) -> None:
    api.add(200, {**psp.CUSTOMER_LIST, "has_more": False, "next_cursor": None})
    client.psp.customers.list()
    assert str(api.last.url) == PSP_CUSTOMERS_URL


@pytest.mark.parametrize(
    ("kwargs", "error", "message"),
    [
        ({"created_gte": datetime(2026, 10, 24)}, ValueError, "^created_gte necesita zona"),
        ({"created_lt": datetime(2026, 10, 25)}, ValueError, "^created_lt necesita zona"),
        ({"status": True}, TypeError, "^status no puede ser un bool"),
        ({"limit": 1.5}, TypeError, "^limit no acepta un float"),
        ({"external_reference": ["cliente-8812"]}, TypeError, "^external_reference no acepta"),
        # Sin filtro por CUIL (sería un dato personal en la URL) ni por dirección.
        ({"tax_id": psp.TAX_ID}, TypeError, "tax_id"),
        ({"direction": "inbound"}, TypeError, "direction"),
    ],
)
def test_psp_customer_list_rejects_bad_filters_before_sending(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    kwargs: dict[str, object],
    error: type[Exception],
    message: str,
) -> None:
    with pytest.raises(error, match=message):
        call(client.psp.customers, "list", **kwargs)
    assert api.requests == []


def test_psp_customer_retrieve_balance(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    api.add(200, psp.CUSTOMER_BALANCE)
    balance = call(client.psp.customers, "retrieve_balance", psp.CUSTOMER_ID)
    assert type(balance) is rayacash.PspCustomerBalance
    assert balance.object == "psp.customer_balance"
    assert balance.customer == psp.CUSTOMER_ID
    assert balance.available == 23649.5
    assert balance.transferable == 23649.5
    request = api.last
    assert (request.method, str(request.url)) == (
        "GET",
        f"{PSP_CUSTOMERS_URL}/{psp.CUSTOMER_ID}/balance",
    )
    assert request.content == b""
    assert "idempotency-key" not in request.headers


@pytest.mark.parametrize("action", PSP_CUSTOMER_ACTIONS)
def test_psp_customer_actions(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, action: str
) -> None:
    api.add(200, psp.CUSTOMER_BLOCKED)
    customer = call(client.psp.customers, action, psp.CUSTOMER_ID)
    assert type(customer) is rayacash.PspCustomer
    request = api.last
    assert (request.method, str(request.url)) == (
        "POST",
        f"{PSP_CUSTOMERS_URL}/{psp.CUSTOMER_ID}/{action}",
    )
    assert request.content == b""  # las acciones van sin body
    assert "content-type" not in request.headers
    assert request.headers["content-length"] == "0"
    assert request.headers["authorization"] == f"Bearer {TEST_KEY}"
    key = request.headers["idempotency-key"]
    assert uuid.UUID(key).version == 4
    assert customer.last_response is not None
    assert customer.last_response.idempotency_key == key


@pytest.mark.parametrize("action", PSP_CUSTOMER_ACTIONS)
def test_psp_customer_actions_with_your_key(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, action: str
) -> None:
    api.add(200, psp.CUSTOMER_ACTIVE)
    customer = call(client.psp.customers, action, psp.CUSTOMER_ID, idempotency_key=f"{action}-1")
    assert api.last.headers["idempotency-key"] == f"{action}-1"
    assert customer.last_response is not None
    assert customer.last_response.idempotency_key == f"{action}-1"
    with pytest.raises(ValueError, match=r"^idempotency_key tiene que tener de 1 a 255"):
        call(client.psp.customers, action, psp.CUSTOMER_ID, idempotency_key="con espacios")
    # Sin body: no hay parámetros para mandar.
    with pytest.raises(TypeError, match="reason"):
        call(client.psp.customers, action, psp.CUSTOMER_ID, reason="mora")
    assert len(api.requests) == 1


def test_psp_customer_block_close_and_recreate(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    api.add(200, psp.CUSTOMER_BLOCKED)
    blocked = call(client.psp.customers, "block", psp.CUSTOMER_ID)
    assert blocked.status == "blocked"
    assert blocked.blocked_by == "account"
    api.add(200, psp.CUSTOMER_CLOSED)
    closed = call(client.psp.customers, "close", psp.CUSTOMER_ID)
    assert closed.status == "closed"
    assert closed.cvu is not None
    assert closed.cvu.status == "closing"  # hasta que el banco confirma la baja
    assert closed.cvu.closed_at == "2026-10-24T16:40:03Z"
    assert closed.balance == 23649.5  # dar de baja el CVU conserva el saldo
    # Recrear: el mismo id y el mismo saldo, con un CVU y un alias nuevos (200, como la API; el
    # 201 es solo del alta).
    api.add(200, psp.CUSTOMER_RECREATED)
    recreated = call(client.psp.customers, "recreate", psp.CUSTOMER_ID)
    assert (recreated.id, recreated.status, recreated.balance) == (
        psp.CUSTOMER_ID,
        "active",
        23649.5,
    )
    assert recreated.cvu is not None
    assert recreated.cvu.account == psp.RECREATED_ACCOUNT
    assert recreated.cvu.alias == "maria_ejemplo_nuevo"
    assert recreated.last_response is not None
    assert recreated.last_response.http_status == 200
    # También puede quedar pending mientras terminamos de crear el CVU: 202.
    api.add(202, {**psp.CUSTOMER_PENDING, "balance": 23649.5})
    recreated = call(client.psp.customers, "recreate", psp.CUSTOMER_ID)
    assert recreated.status == "pending"
    assert recreated.id == psp.CUSTOMER_ID
    assert recreated.last_response is not None
    assert recreated.last_response.http_status == 202


def test_psp_customer_recreate_documents_the_statuses_of_the_api(
    client: rayacash.RayaClient,
) -> None:
    # help() y el editor muestran el docstring: 200 con active o failed y 202 con pending, como
    # la API (POST /v1/psp/customers/:id/recreate). El 201 es solo del alta (create).
    doc = " ".join((client.psp.customers.recreate.__doc__ or "").split())
    assert (
        "Vuelve ``active`` (``200``, con el CVU y el alias), ``failed`` (``200``) o ``pending`` "
        "(``202``, mientras lo terminamos de crear"
    ) in doc
    assert "``201``" not in doc


def test_psp_customer_unblock_with_a_raya_block_is_a_conflict(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, sleeps: list[float]
) -> None:
    # Un bloqueo de Raya solo lo levanta Raya: 409 con el estado, sin el motivo.
    api.add_error(
        409,
        "CUSTOMER_STATUS_CONFLICT",
        psp.ERROR_MESSAGES["CUSTOMER_STATUS_CONFLICT"],
        {"status": "blocked", "blocked_by": "raya"},
    )
    with pytest.raises(rayacash.ConflictError) as info:
        call(client.psp.customers, "unblock", psp.CUSTOMER_ID, idempotency_key="u-1")
    assert type(info.value) is rayacash.ConflictError  # no es un IdempotencyError
    assert info.value.code == "CUSTOMER_STATUS_CONFLICT"
    assert info.value.data == {"status": "blocked", "blocked_by": "raya"}
    assert info.value.idempotency_key == "u-1"
    assert len(api.requests) == 1  # no se reintenta
    assert sleeps == []


def test_psp_gets_take_no_idempotency_key(client: rayacash.RayaClient, api: MockAPI) -> None:
    customers: Any = client.psp.customers  # llamadas que el type checker ya rechaza
    for method in ("retrieve", "retrieve_balance"):
        with pytest.raises(TypeError, match="idempotency_key"):
            getattr(customers, method)(psp.CUSTOMER_ID, idempotency_key="k")
    transfers: Any = client.psp.transfers
    with pytest.raises(TypeError, match="idempotency_key"):
        transfers.retrieve(psp.OUTBOUND_ID, idempotency_key="k")
    balance: Any = client.psp.balance
    with pytest.raises(TypeError, match="idempotency_key"):
        balance.retrieve(idempotency_key="k")
    assert api.requests == []


def test_psp_each_post_without_a_key_gets_its_own(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    # Una clave por llamada (no por cliente ni por proceso): dos altas iguales son dos altas.
    for _ in range(2):
        api.add(201, psp.CUSTOMER_ACTIVE)
        call(client.psp.customers, "create", **PSP_IDENTITY_PROOF)
    for action in PSP_CUSTOMER_ACTIONS:
        api.add(200, psp.CUSTOMER_ACTIVE)
        call(client.psp.customers, action, psp.CUSTOMER_ID)
    keys = [request.headers["idempotency-key"] for request in api.requests]
    assert len(set(keys)) == 6
    assert all(uuid.UUID(key).version == 4 for key in keys)


def test_psp_transfer_create(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add(201, psp.TRANSFER_OUTBOUND_PENDING)
    transfer = call(
        client.psp.transfers,
        "create",
        idempotency_key=IDEMPOTENCY_KEY,
        destination=psp.SUPPLIER_ACCOUNT,
        amount=Decimal("18350.50"),
        customer=psp.CUSTOMER_ID,
    )
    assert type(transfer) is rayacash.PspTransfer
    assert transfer.object == "psp.transfer"
    assert transfer.customer == psp.CUSTOMER_ID
    assert transfer.direction == "outbound"
    assert transfer.status == "pending"
    assert (transfer.amount, transfer.fee, transfer.net_amount) == (18350.5, 61.37, 18289.13)
    assert transfer.account == psp.CUSTOMER_ACCOUNT
    assert type(transfer.counterparty) is rayacash.PspTransfer.Counterparty
    assert transfer.counterparty.name == "Proveedora Ejemplo S. A."
    assert transfer.counterparty.account == psp.SUPPLIER_ACCOUNT
    assert transfer.reference is None
    request = api.last
    assert (request.method, str(request.url)) == ("POST", PSP_TRANSFERS_URL)
    # El body es exactamente customer, amount y destination, en ese orden.
    assert request.content == (
        b'{"customer":"pspc_7Hq2Lm9Xw4Tz1Bv8Nc3Kd6Rf","amount":18350.5,'
        b'"destination":"0000123380736153041182"}'
    )
    assert request.headers["content-type"] == "application/json"
    assert request.headers["idempotency-key"] == IDEMPOTENCY_KEY
    assert request.headers["authorization"] == f"Bearer {TEST_KEY}"
    assert transfer.last_response is not None
    assert transfer.last_response.idempotency_key == IDEMPOTENCY_KEY
    assert transfer.last_response.http_status == 201


def test_psp_transfer_to_a_raya_account_comes_completed(
    client: rayacash.RayaClient, api: MockAPI
) -> None:
    # Entre dos clientes de tu cuenta no hay comisión; a una cuenta de Raya vuelve completed.
    internal = {
        **psp.TRANSFER_OUTBOUND_PENDING,
        "status": "completed",
        "fee": 0,
        "net_amount": 18350.5,
        "counterparty": {
            "name": psp.COMPANY_NAME,
            "tax_id": psp.COMPANY_TAX_ID,
            "account": psp.COMPANY_ACCOUNT,
            "alias": None,
        },
    }
    api.add(201, internal)
    transfer = client.psp.transfers.create(
        customer=psp.CUSTOMER_ID,
        amount=18350.5,
        destination=psp.COMPANY_ACCOUNT,
        idempotency_key="k",
    )
    assert transfer.status == "completed"
    assert transfer.fee == 0
    assert transfer.reference is None


@pytest.mark.parametrize(
    ("amount", "expected"),
    [(18350.5, b"18350.5"), ("18350.50", b"18350.5"), (Decimal("61.37"), b"61.37"), (1, b"1")],
)
def test_psp_transfer_amount_forms(
    client: rayacash.RayaClient, api: MockAPI, amount: object, expected: bytes
) -> None:
    api.add(201, psp.TRANSFER_OUTBOUND_PENDING)
    client.psp.transfers.create(
        customer=psp.CUSTOMER_ID,
        amount=amount,  # type: ignore[arg-type]
        destination="proveedor.ejemplo",
        idempotency_key="k",
    )
    assert api.last.content == (
        b'{"customer":"pspc_7Hq2Lm9Xw4Tz1Bv8Nc3Kd6Rf","amount":'
        + expected
        + b',"destination":"proveedor.ejemplo"}'
    )


def test_psp_transfer_create_requires_an_idempotency_key(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    transfers: Any = client.psp.transfers  # llamadas que el type checker ya rechaza
    params: dict[str, Any] = {"customer": psp.CUSTOMER_ID, "amount": 1, "destination": "x"}
    with pytest.raises(TypeError, match="idempotency_key"):
        call(transfers, "create", **params)
    with pytest.raises(
        TypeError,
        match=(
            r"^psp\.transfers\.create necesita idempotency_key: generá un UUID v4 con "
            r"str\(uuid\.uuid4\(\)\), guardalo con la transferencia antes de llamar y reusalo "
            r"en cada reintento: psp\.transfers\.create\(customer=customer, amount=amount, "
            r"destination=destination, idempotency_key=idempotency_key\)\.$"
        ),
    ):
        call(transfers, "create", **params, idempotency_key=None)
    with pytest.raises(ValueError, match=r"^idempotency_key"):
        call(transfers, "create", **params, idempotency_key="con espacios")
    with pytest.raises(TypeError, match=r"^idempotency_key tiene que ser un str"):
        call(transfers, "create", **params, idempotency_key=1234)
    assert api.requests == []


@pytest.mark.parametrize(
    ("kwargs", "error", "message"),
    [
        ({"customer": 1234}, TypeError, "^customer tiene que ser un str"),
        ({"customer": None}, TypeError, "^customer tiene que ser un str"),
        ({"destination": 123}, TypeError, "^destination tiene que ser un str"),
        ({"destination": None}, TypeError, "^destination tiene que ser un str"),
        ({"amount": True}, TypeError, "^amount no puede ser un bool"),
        ({"amount": "18.350,50"}, ValueError, "no es un número"),
        ({"amount": float("nan")}, ValueError, "^amount tiene que ser un número finito"),
        # El body es exactamente {customer, amount, destination}.
        ({"description": "Proveedor"}, TypeError, "description"),
        ({"external_reference": "pago-2087"}, TypeError, "external_reference"),
    ],
)
def test_psp_transfer_create_rejects_bad_shapes_before_sending(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    kwargs: dict[str, object],
    error: type[Exception],
    message: str,
) -> None:
    params = {
        "customer": psp.CUSTOMER_ID,
        "amount": 1,
        "destination": "proveedor.ejemplo",
        "idempotency_key": "k",
        **kwargs,
    }
    with pytest.raises(error, match=message):
        call(client.psp.transfers, "create", **params)
    assert api.requests == []


def test_psp_transfer_create_retries_with_the_same_key(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    # Un corte en el medio no transfiere dos veces: el reintento lleva la misma Idempotency-Key.
    api.fail_with(httpx.ConnectError("cortado"))
    api.add(201, psp.TRANSFER_OUTBOUND_PENDING)
    transfer = call(
        client.psp.transfers,
        "create",
        customer=psp.CUSTOMER_ID,
        amount=18350.5,
        destination=psp.SUPPLIER_ACCOUNT,
        idempotency_key=IDEMPOTENCY_KEY,
    )
    assert transfer.status == "pending"
    assert [r.headers["idempotency-key"] for r in api.requests] == [IDEMPOTENCY_KEY] * 2


@pytest.mark.parametrize(
    ("status", "code", "message", "data", "cls"),
    [
        # Tu saldo manda: se chequea primero, aunque el cliente tenga saldo.
        (
            422,
            "INSUFFICIENT_BALANCE",
            "No tenés saldo suficiente para esta operación.",
            None,
            rayacash.UnprocessableEntityError,
        ),
        (
            422,
            "CUSTOMER_INSUFFICIENT_BALANCE",
            psp.ERROR_MESSAGES["CUSTOMER_INSUFFICIENT_BALANCE"],
            None,
            rayacash.UnprocessableEntityError,
        ),
        (
            422,
            "DESTINATION_NOT_SUPPORTED",
            "La cuenta de destino es la misma que la de origen.",
            None,
            rayacash.UnprocessableEntityError,
        ),
        (
            404,
            "CUSTOMER_NOT_FOUND",
            psp.ERROR_MESSAGES["CUSTOMER_NOT_FOUND"],
            {"field": "customer"},
            rayacash.NotFoundError,
        ),
        (
            409,
            "CUSTOMER_STATUS_CONFLICT",
            psp.ERROR_MESSAGES["CUSTOMER_STATUS_CONFLICT"],
            {"status": "blocked", "blocked_by": "account"},
            rayacash.ConflictError,
        ),
        (
            403,
            "PSP_NOT_ACTIVATED",
            psp.ERROR_MESSAGES["PSP_NOT_ACTIVATED"],
            None,
            rayacash.PermissionDeniedError,
        ),
        (
            403,
            "TRANSFERS_BLOCKED",
            "Tu cuenta no puede enviar transferencias en este momento. Escribinos a "
            "soporte@raya.cash.",
            None,
            rayacash.PermissionDeniedError,
        ),
    ],
)
def test_psp_transfer_errors_are_not_retried(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    sleeps: list[float],
    status: int,
    code: str,
    message: str,
    data: dict[str, Any] | None,
    cls: type[rayacash.RayaError],
) -> None:
    api.add_error(status, code, message, data)
    with pytest.raises(cls) as info:
        call(
            client.psp.transfers,
            "create",
            customer=psp.CUSTOMER_ID,
            amount=10**9,
            destination=psp.SUPPLIER_ACCOUNT,
            idempotency_key="k",
        )
    assert type(info.value) is cls
    assert info.value.code == code
    assert info.value.message == message
    assert info.value.data == data
    assert info.value.idempotency_key == "k"
    assert len(api.requests) == 1
    assert sleeps == []


def test_psp_transfer_customer_not_found_names_the_field(
    client: rayacash.RayaClient, api: MockAPI
) -> None:
    api.add_error(
        404, "CUSTOMER_NOT_FOUND", psp.ERROR_MESSAGES["CUSTOMER_NOT_FOUND"], {"field": "customer"}
    )
    with pytest.raises(rayacash.NotFoundError) as info:
        client.psp.transfers.create(
            customer=psp.COMPANY_ID, amount=1, destination="x", idempotency_key="k"
        )
    assert info.value.param == "customer"  # NotFoundError es un InvalidRequestError


def test_psp_transfer_retrieve(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add(200, psp.TRANSFER_OUTBOUND_COMPLETED)
    transfer = call(client.psp.transfers, "retrieve", psp.OUTBOUND_ID)
    assert type(transfer) is rayacash.PspTransfer
    assert transfer.status == "completed"
    assert transfer.reference == "P3W7K1N9X5Q2T8R4V6Z0MC"
    request = api.last
    assert (request.method, str(request.url)) == (
        "GET",
        f"{PSP_TRANSFERS_URL}/{psp.OUTBOUND_ID}",
    )
    assert request.content == b""
    assert "idempotency-key" not in request.headers


def test_psp_transfer_not_found(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add_error(404, "TRANSFER_NOT_FOUND", "No encontramos esa transferencia.")
    with pytest.raises(rayacash.NotFoundError) as info:
        call(client.psp.transfers, "retrieve", psp.INBOUND_ID)
    assert info.value.code == "TRANSFER_NOT_FOUND"
    assert info.value.data is None
    assert len(api.requests) == 1


def test_psp_transfer_list(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add(200, psp.TRANSFER_LIST)
    page = call(
        client.psp.transfers,
        "list",
        cursor="c1",
        limit=10,
        created_lt="2026-10-25T00:00:00-03:00",
        created_gte=datetime(2026, 10, 24, 3, tzinfo=timezone.utc),
        status="completed",
        direction="inbound",
        customer=psp.CUSTOMER_ID,
    )
    assert type(page) is rayacash.ListObject
    assert [type(transfer) for transfer in page] == [rayacash.PspTransfer] * 2
    assert [transfer.direction for transfer in page] == ["outbound", "inbound"]
    assert page.data[1].description == "Varios"  # el concepto que informó el banco
    assert page.has_more is False
    assert page.next_cursor is None
    request = api.last
    assert (request.method, request.url.path) == ("GET", "/v1/psp/transfers")
    assert request.url.query == (
        b"customer=pspc_7Hq2Lm9Xw4Tz1Bv8Nc3Kd6Rf&direction=inbound&status=completed"
        b"&created_gte=2026-10-24T03%3A00%3A00%2B00%3A00"
        b"&created_lt=2026-10-25T00%3A00%3A00-03%3A00&limit=10&cursor=c1"
    )
    assert request.content == b""
    assert "idempotency-key" not in request.headers


def test_psp_transfer_list_without_filters(client: rayacash.RayaClient, api: MockAPI) -> None:
    api.add(200, {**psp.TRANSFER_LIST, "has_more": False, "next_cursor": None})
    client.psp.transfers.list()
    assert str(api.last.url) == PSP_TRANSFERS_URL


@pytest.mark.parametrize(
    ("kwargs", "error", "message"),
    [
        ({"created_gte": datetime(2026, 10, 24)}, ValueError, "^created_gte necesita zona"),
        ({"customer": [psp.CUSTOMER_ID]}, TypeError, "^customer no acepta un list"),
        ({"direction": True}, TypeError, "^direction no puede ser un bool"),
        ({"limit": 1.5}, TypeError, "^limit no acepta un float"),
        ({"account": psp.CUSTOMER_ACCOUNT}, TypeError, "account"),
    ],
)
def test_psp_transfer_list_rejects_bad_filters_before_sending(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    kwargs: dict[str, object],
    error: type[Exception],
    message: str,
) -> None:
    with pytest.raises(error, match=message):
        call(client.psp.transfers, "list", **kwargs)
    assert api.requests == []


def test_psp_balance_retrieve(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add(200, psp.PSP_BALANCE)
    balance = call(client.psp.balance, "retrieve")
    assert type(balance) is rayacash.PspBalance
    assert balance.object == "psp.balance"
    assert balance.available == 640200.5
    assert balance.customers_balance == 512875.25
    assert balance.currency == "ARS"
    request = api.last
    assert (request.method, str(request.url)) == ("GET", "https://api.raya.cash/v1/psp/balance")
    assert request.content == b""
    assert "idempotency-key" not in request.headers
    assert request.headers["authorization"] == f"Bearer {TEST_KEY}"


def test_psp_balance_takes_no_filters(client: rayacash.RayaClient, api: MockAPI) -> None:
    balance: Any = client.psp.balance
    with pytest.raises(TypeError, match="customer"):
        balance.retrieve(customer=psp.CUSTOMER_ID)
    assert api.requests == []


def test_psp_options_per_call(
    client: rayacash.RayaClient, api: MockAPI, sleeps: list[float]
) -> None:
    api.add_error(503, "TEMPORARILY_UNAVAILABLE", headers={"Retry-After": "5"})
    with pytest.raises(rayacash.APIError) as info:
        client.psp.customers.retrieve(
            psp.CUSTOMER_ID,
            options={"api_key": OTHER_KEY, "timeout": 10, "max_network_retries": 0},
        )
    assert info.value.code == "TEMPORARILY_UNAVAILABLE"
    assert api.last.headers["authorization"] == f"Bearer {OTHER_KEY}"
    assert api.last.extensions["timeout"]["read"] == 10.0
    assert len(api.requests) == 1
    assert sleeps == []


def test_psp_api_unavailable_is_not_retried(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, sleeps: list[float]
) -> None:
    # Raya PSP apagado (o pausado) responde 503 API_UNAVAILABLE: un interruptor, no un corte.
    api.add_error(
        503,
        "API_UNAVAILABLE",
        "La API no está disponible en este momento. Probá de nuevo más tarde.",
    )
    with pytest.raises(rayacash.APIError) as info:
        call(client.psp.balance, "retrieve")
    assert info.value.code == "API_UNAVAILABLE"
    assert len(api.requests) == 1
    assert sleeps == []


def test_psp_is_not_available_in_the_sandbox_yet(api: MockAPI, call: Caller) -> None:
    # Una clave de prueba llega a la API, que responde 403: Raya PSP todavía no está disponible
    # en el sandbox.
    client = api.client(SANDBOX_KEY)
    api.add_error(
        403,
        "SANDBOX_NOT_SUPPORTED",
        "Este endpoint todavía no está disponible en un sandbox.",
    )
    with pytest.raises(rayacash.PermissionDeniedError) as info:
        call(client.psp.customers, "create", **PSP_IDENTITY_PROOF)
    assert info.value.code == "SANDBOX_NOT_SUPPORTED"
    assert api.last.headers["authorization"] == f"Bearer {SANDBOX_KEY}"
    assert len(api.requests) == 1


# --- Facturador: invoices.create, invoices.retrieve e invoices.list, con la clave secreta -------

INVOICES_URL = "https://api.raya.cash/v1/invoices"
INVOICE_PARAMS: dict[str, Any] = {"dni": facturador.DNI, "amount": 15000, "idempotency_key": "k"}


def _normalized_dni(value: str) -> str:
    """Lo que hace la API con el dni antes de validarlo: le saca espacios, puntos, guiones y los
    ceros de adelante."""
    return re.sub(r"[\s.\-]", "", value).lstrip("0")


def test_invoice_create(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    # 202: la creamos pending y la emitimos en ARCA en segundo plano.
    api.add(202, facturador.INVOICE_PENDING)
    invoice = call(
        client.invoices,
        "create",
        idempotency_key=IDEMPOTENCY_KEY,
        metadata={"pedido": "1042"},
        amount=15000,
        dni=facturador.DNI,
    )
    assert type(invoice) is rayacash.Invoice
    assert invoice.object == "invoice"
    assert invoice.id == facturador.INVOICE_ID
    assert invoice.status == "pending"
    assert invoice.type == "B"
    assert (invoice.amount, invoice.net_amount, invoice.vat_amount) == (15000, 12396.69, 2603.31)
    assert (invoice.dni, invoice.point_of_sale, invoice.concept) == (
        facturador.DNI,
        5,
        "products",
    )
    # Mientras ARCA no la emite, sin número ni CAE.
    assert (invoice.number, invoice.cae, invoice.issued_on, invoice.issued_at) == (None,) * 4
    assert invoice.failure_reason is None
    assert invoice.arca_messages == []
    assert invoice.metadata == {"pedido": "1042"}
    request = api.last
    assert (request.method, str(request.url)) == ("POST", INVOICES_URL)
    # El body va en el orden de la API (dni, amount, metadata), no en el de los kwargs.
    assert request.content == b'{"dni":"12345678","amount":15000,"metadata":{"pedido":"1042"}}'
    assert api.last_json() == facturador.CREATE_BODY
    assert request.headers["content-type"] == "application/json"
    assert request.headers["authorization"] == f"Bearer {TEST_KEY}"
    assert request.headers["idempotency-key"] == IDEMPOTENCY_KEY
    assert invoice.last_response is not None
    assert invoice.last_response.idempotency_key == IDEMPOTENCY_KEY
    assert invoice.last_response.http_status == 202


def test_invoice_create_sends_only_what_you_pass(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    api.add(202, {**facturador.INVOICE_PENDING, "metadata": {}})
    invoice = call(client.invoices, "create", **INVOICE_PARAMS, metadata=None)
    assert api.last.content == b'{"dni":"12345678","amount":15000}'
    assert invoice.metadata == {}


@pytest.mark.parametrize(
    ("amount", "expected"),
    [
        (15000, b"15000"),
        (15000.5, b"15000.5"),
        ("15000.50", b"15000.5"),
        (Decimal("1210.00"), b"1210"),
        (Decimal("99999999.99"), b"99999999.99"),
    ],
)
def test_invoice_amount_forms(
    client: rayacash.RayaClient, api: MockAPI, amount: object, expected: bytes
) -> None:
    api.add(202, facturador.INVOICE_PENDING)
    client.invoices.create(dni=facturador.DNI, amount=amount, idempotency_key="k")  # type: ignore[arg-type]
    assert api.last.content == b'{"dni":"12345678","amount":' + expected + b"}"


def test_invoice_create_requires_an_idempotency_key(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    # Como en las transferencias: un reintento sin la misma clave emitiría otra factura.
    invoices: Any = client.invoices  # llamadas que el type checker ya rechaza
    params: dict[str, Any] = {"dni": facturador.DNI, "amount": 15000}
    with pytest.raises(TypeError, match="idempotency_key"):
        call(invoices, "create", **params)
    with pytest.raises(
        TypeError,
        match=(
            r"^invoices\.create necesita idempotency_key: generá un UUID v4 con "
            r"str\(uuid\.uuid4\(\)\), guardalo con la venta antes de llamar y reusalo en cada "
            r"reintento: invoices\.create\(dni=dni, amount=amount, "
            r"idempotency_key=idempotency_key\)\.$"
        ),
    ):
        call(invoices, "create", **params, idempotency_key=None)
    with pytest.raises(ValueError, match=r"^idempotency_key tiene que tener de 1 a 255"):
        call(invoices, "create", **params, idempotency_key="con espacios")
    with pytest.raises(ValueError, match=r"^idempotency_key"):
        call(invoices, "create", **params, idempotency_key="")
    with pytest.raises(TypeError, match=r"^idempotency_key tiene que ser un str"):
        call(invoices, "create", **params, idempotency_key=1234)
    assert api.requests == []


@pytest.mark.parametrize(
    ("kwargs", "error", "message"),
    [
        # dni es texto (la API no acepta un número): el SDK lo frena antes de mandar.
        (
            {"dni": 12345678},
            TypeError,
            r"^dni tiene que ser un DNI de 6 a 8 dígitos, como texto "
            r'\(por ejemplo, "12345678"\)\.$',
        ),
        (
            {"dni": None},
            TypeError,
            r"^dni tiene que ser un DNI de 6 a 8 dígitos, como texto "
            r'\(por ejemplo, "12345678"\)\.$',
        ),
        ({"amount": True}, TypeError, "^amount no puede ser un bool"),
        ({"amount": None}, TypeError, "^amount tiene que ser un número en pesos"),
        ({"amount": "15.000,50"}, ValueError, "no es un número"),
        ({"amount": float("nan")}, ValueError, "^amount tiene que ser un número finito"),
        (
            {"metadata": [("pedido", "1042")]},
            TypeError,
            "^metadata tiene que ser un dict de str a str",
        ),
        ({"metadata": "pedido=1042"}, TypeError, "^metadata tiene que ser un dict"),
        ({"metadata": {1042: "pedido"}}, TypeError, "tienen que ser str"),
        # El tipo, el punto de venta y el concepto salen de Negocios › Facturador.
        ({"type": "B"}, TypeError, "type"),
        ({"point_of_sale": 5}, TypeError, "point_of_sale"),
        ({"concept": "services"}, TypeError, "concept"),
        # Los nombres de Node.js no son de Python.
        ({"idempotencyKey": "k"}, TypeError, "idempotencyKey"),
    ],
)
def test_invoice_create_rejects_bad_shapes_before_sending(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    kwargs: dict[str, object],
    error: type[Exception],
    message: str,
) -> None:
    with pytest.raises(error, match=message):
        call(client.invoices, "create", **{**INVOICE_PARAMS, **kwargs})
    assert api.requests == []


@pytest.mark.parametrize("dni", ["12.345.678", " 12345678 ", "12-345-678", "0012345678"])
def test_invoice_create_sends_the_dni_as_you_pass_it(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, dni: str
) -> None:
    # La API le saca los puntos, los espacios, los guiones y los ceros de adelante: el SDK no
    # duplica la regla y la factura vuelve con el DNI limpio.
    assert facturador.DNI_PATTERN.fullmatch(_normalized_dni(dni))
    api.add(202, facturador.INVOICE_PENDING)
    invoice = call(client.invoices, "create", **{**INVOICE_PARAMS, "dni": dni})
    assert api.last_json()["dni"] == dni
    assert invoice.dni == facturador.DNI


@pytest.mark.parametrize("dni", ["", "1234", "123456789", "DNI 12345678", "12345678a", "000000"])
def test_invoice_create_leaves_the_dni_digits_to_the_api(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, dni: str
) -> None:
    # De 6 a 8 dígitos, sin ceros adelante (la regla de la API y de estos tests): lo que no la
    # cumple viaja igual y la API responde 400 PARAMETER_INVALID con el campo.
    assert not facturador.DNI_PATTERN.fullmatch(_normalized_dni(dni))
    api.add_error(400, "PARAMETER_INVALID", facturador.DNI_INVALID_MESSAGE, {"field": "dni"})
    with pytest.raises(rayacash.InvalidRequestError) as info:
        call(client.invoices, "create", **{**INVOICE_PARAMS, "dni": dni})
    assert type(info.value) is rayacash.InvalidRequestError
    assert info.value.code == "PARAMETER_INVALID"
    assert info.value.message == facturador.DNI_INVALID_MESSAGE
    assert info.value.param == "dni"
    assert api.last_json()["dni"] == dni
    assert len(api.requests) == 1  # los 4xx no se reintentan


@pytest.mark.parametrize("reason", facturador.NOT_READY_REASONS)
def test_invoice_create_when_the_facturador_is_not_ready(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, sleeps: list[float], reason: str
) -> None:
    message = facturador.ERROR_MESSAGES["FACTURADOR_NOT_READY"]
    api.add_error(403, "FACTURADOR_NOT_READY", message, {"reason": reason})
    with pytest.raises(rayacash.PermissionDeniedError) as info:
        call(client.invoices, "create", **{**INVOICE_PARAMS, "idempotency_key": "venta-1042"})
    assert type(info.value) is rayacash.PermissionDeniedError
    assert info.value.code == "FACTURADOR_NOT_READY"
    assert info.value.http_status == 403
    assert info.value.message == message
    assert info.value.data == {"reason": reason}
    assert info.value.idempotency_key == "venta-1042"
    assert len(api.requests) == 1  # no se reintenta
    assert sleeps == []


@pytest.mark.parametrize(
    ("status", "code", "message", "data", "cls"),
    [
        (
            400,
            "PARAMETER_INVALID",
            "amount tiene que ser un número con hasta 2 decimales.",
            {"field": "amount"},
            rayacash.InvalidRequestError,
        ),
        # La misma clave con otro dni o monto: es otra venta y lleva otra clave.
        (
            409,
            "IDEMPOTENCY_KEY_REUSED",
            "Ya usaste esta Idempotency-Key con otros datos. Usá una clave nueva para cada "
            "operación.",
            None,
            rayacash.IdempotencyError,
        ),
        (
            403,
            "API_NOT_ENABLED",
            "La API todavía no está habilitada para tu cuenta. Escribinos a soporte@raya.cash.",
            None,
            rayacash.PermissionDeniedError,
        ),
    ],
)
def test_invoice_create_errors_are_not_retried(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    sleeps: list[float],
    status: int,
    code: str,
    message: str,
    data: dict[str, Any] | None,
    cls: type[rayacash.RayaError],
) -> None:
    api.add_error(status, code, message, data)
    with pytest.raises(cls) as info:
        call(client.invoices, "create", **INVOICE_PARAMS)
    assert type(info.value) is cls
    assert info.value.code == code
    assert info.value.message == message
    assert info.value.data == data
    assert info.value.idempotency_key == "k"
    assert len(api.requests) == 1
    assert sleeps == []


def test_invoice_create_retries_with_the_same_key(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    # Un corte en el medio no emite dos facturas: el reintento lleva la misma Idempotency-Key y la
    # API devuelve el mismo 202.
    api.fail_with(httpx.ConnectError("cortado"))
    api.add(202, facturador.INVOICE_PENDING)
    invoice = call(client.invoices, "create", **{**INVOICE_PARAMS, "idempotency_key": "venta-1"})
    assert invoice.id == facturador.INVOICE_ID
    assert [r.headers["idempotency-key"] for r in api.requests] == ["venta-1"] * 2
    assert api.requests[0].content == api.requests[1].content


def test_invoice_create_with_too_many_pending_is_not_retried(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, sleeps: list[float]
) -> None:
    # Demasiadas facturas sin emitir todavía: 429 con Retry-After: 300, más de lo que esperamos.
    api.add_error(429, "RATE_LIMITED", headers={"Retry-After": "300"})
    with pytest.raises(rayacash.RateLimitError) as info:
        call(client.invoices, "create", **INVOICE_PARAMS)
    assert info.value.retry_after == 300
    assert info.value.idempotency_key == "k"
    assert len(api.requests) == 1
    assert sleeps == []


def test_invoice_retrieve(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add(200, facturador.INVOICE_ISSUED)
    invoice = call(client.invoices, "retrieve", facturador.INVOICE_ID)
    assert type(invoice) is rayacash.Invoice
    assert invoice.status == "issued"
    # Emitida: con su número, su CAE y la fecha del comprobante en ARCA.
    assert (invoice.point_of_sale, invoice.number) == (5, 1234)
    assert invoice.cae == facturador.CAE
    assert (invoice.cae_expires_on, invoice.issued_on) == ("2026-11-28", "2026-11-18")
    assert invoice.issued_at == "2026-11-18T14:30:09Z"
    assert invoice.failure_reason is None
    request = api.last
    assert (request.method, str(request.url)) == ("GET", f"{INVOICES_URL}/{facturador.INVOICE_ID}")
    assert request.content == b""
    assert "content-type" not in request.headers
    assert "idempotency-key" not in request.headers
    assert request.headers["authorization"] == f"Bearer {TEST_KEY}"


def test_invoice_retrieve_a_factura_c(client: rayacash.RayaClient, api: MockAPI) -> None:
    # Monotributo: Factura C, sin IVA (el neto es el total).
    api.add(200, facturador.INVOICE_C_ISSUED)
    invoice = client.invoices.retrieve(facturador.INVOICE_C_ID)
    assert (invoice.type, invoice.concept) == ("C", "services")
    assert invoice.net_amount == invoice.amount == 15000
    assert invoice.vat_amount is None


def test_invoice_rejected_and_failed_have_their_reason(
    client: rayacash.RayaClient, api: MockAPI
) -> None:
    api.add(200, facturador.INVOICE_REJECTED)
    rejected = client.invoices.retrieve(facturador.INVOICE_ID)
    assert rejected.status == "rejected"
    assert type(rejected.failure_reason) is rayacash.Invoice.FailureReason
    assert rejected.failure_reason.code == "arca_rejected"
    assert rejected.failure_reason.message == facturador.FAILURE_MESSAGES["arca_rejected"]
    # Lo que dijo ARCA, tal cual.
    (message,) = rejected.arca_messages
    assert type(message) is rayacash.Invoice.ArcaMessage
    assert (message.type, message.code) == ("observation", 10015)
    assert (rejected.number, rejected.cae) == (None, None)
    api.add(200, facturador.INVOICE_FAILED)
    failed = client.invoices.retrieve(facturador.INVOICE_ID)
    assert failed.failure_reason is not None
    assert failed.failure_reason.code == "not_issued"
    assert failed.arca_messages == []


def test_invoice_not_found(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add_error(404, "INVOICE_NOT_FOUND", facturador.ERROR_MESSAGES["INVOICE_NOT_FOUND"])
    with pytest.raises(rayacash.NotFoundError) as info:
        call(client.invoices, "retrieve", facturador.PREVIOUS_ID)
    assert type(info.value) is rayacash.NotFoundError
    assert info.value.code == "INVOICE_NOT_FOUND"
    assert info.value.http_status == 404
    assert info.value.message == "No encontramos esa factura."
    assert info.value.data is None
    assert info.value.param is None
    assert len(api.requests) == 1


@pytest.mark.parametrize(
    ("value", "message"),
    [
        ("", "no puede estar vacío"),
        ("   ", "no puede estar vacío"),
        (".", r'no puede ser "\." ni "\.\."'),
        ("..", r'no puede ser "\." ni "\.\."'),
    ],
)
def test_invoice_ids_fail_before_sending(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, value: str, message: str
) -> None:
    with pytest.raises(ValueError, match=rf"^invoice_id {message}\.$"):
        call(client.invoices, "retrieve", value)
    assert api.requests == []


def test_invoice_ids_are_strings_and_are_encoded(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    with pytest.raises(TypeError, match=r"^invoice_id tiene que ser un str, no int\.$"):
        call(client.invoices, "retrieve", 1234)
    assert api.requests == []
    # Un id sin el formato inv_ no se valida acá: lo responde la API (404). Viaja codificado.
    api.add(200, facturador.INVOICE_ISSUED)
    call(client.invoices, "retrieve", "../balance")
    assert api.last.url.raw_path == b"/v1/invoices/..%2Fbalance"
    api.add(200, facturador.INVOICE_ISSUED)
    call(client.invoices, "retrieve", "inv x")
    assert api.last.url.raw_path == b"/v1/invoices/inv%20x"


def test_invoice_list(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add(200, facturador.INVOICE_LIST)
    page = call(
        client.invoices,
        "list",
        cursor="c1",
        limit=10,
        created_lt="2026-11-19T00:00:00-03:00",
        created_gte=datetime(2026, 11, 18, 3, tzinfo=timezone.utc),
        status="issued",
    )
    assert type(page) is rayacash.ListObject
    assert [type(invoice) for invoice in page] == [rayacash.Invoice] * 2
    assert [invoice.number for invoice in page] == [1234, 1233]  # de la más nueva a la más vieja
    assert page.has_more is False
    assert page.next_cursor is None
    request = api.last
    assert (request.method, request.url.path) == ("GET", "/v1/invoices")
    # La query exacta: en el orden de la API, y el datetime en ISO 8601 con su zona.
    assert request.url.query == (
        b"status=issued&created_gte=2026-11-18T03%3A00%3A00%2B00%3A00"
        b"&created_lt=2026-11-19T00%3A00%3A00-03%3A00&limit=10&cursor=c1"
    )
    assert request.content == b""
    assert "idempotency-key" not in request.headers


def test_invoice_list_without_filters(client: rayacash.RayaClient, api: MockAPI) -> None:
    api.add(200, facturador.INVOICE_LIST)
    client.invoices.list()
    assert str(api.last.url) == INVOICES_URL


@pytest.mark.parametrize(
    ("kwargs", "error", "message"),
    [
        ({"created_gte": datetime(2026, 11, 18)}, ValueError, "^created_gte necesita zona"),
        ({"created_lt": datetime(2026, 11, 19)}, ValueError, "^created_lt necesita zona"),
        ({"status": True}, TypeError, "^status no puede ser un bool"),
        ({"status": ["issued", "failed"]}, TypeError, "^status no acepta un list"),
        ({"limit": 1.5}, TypeError, "^limit no acepta un float"),
        # Sin filtro por DNI (sería un dato personal en la URL), ni por tipo o punto de venta.
        ({"dni": facturador.DNI}, TypeError, "dni"),
        ({"type": "B"}, TypeError, "type"),
        ({"point_of_sale": 5}, TypeError, "point_of_sale"),
    ],
)
def test_invoice_list_rejects_bad_filters_before_sending(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    kwargs: dict[str, object],
    error: type[Exception],
    message: str,
) -> None:
    with pytest.raises(error, match=message):
        call(client.invoices, "list", **kwargs)
    assert api.requests == []


def test_invoice_gets_take_no_idempotency_key(client: rayacash.RayaClient, api: MockAPI) -> None:
    invoices: Any = client.invoices  # llamadas que el type checker ya rechaza
    with pytest.raises(TypeError, match="idempotency_key"):
        invoices.retrieve(facturador.INVOICE_ID, idempotency_key="k")
    with pytest.raises(TypeError, match="idempotency_key"):
        invoices.list(idempotency_key="k")
    assert api.requests == []


def test_invoice_options_per_call(
    client: rayacash.RayaClient, api: MockAPI, sleeps: list[float]
) -> None:
    api.add_error(503, "TEMPORARILY_UNAVAILABLE", headers={"Retry-After": "5"})
    with pytest.raises(rayacash.APIError) as info:
        client.invoices.retrieve(
            facturador.INVOICE_ID,
            options={"api_key": OTHER_KEY, "timeout": 10, "max_network_retries": 0},
        )
    assert info.value.code == "TEMPORARILY_UNAVAILABLE"
    assert api.last.headers["authorization"] == f"Bearer {OTHER_KEY}"
    assert api.last.extensions["timeout"]["read"] == 10.0
    assert len(api.requests) == 1
    assert sleeps == []


def test_invoice_api_unavailable_is_not_retried(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, sleeps: list[float]
) -> None:
    # El Facturador apagado responde 503 API_UNAVAILABLE: un interruptor, no un corte.
    api.add_error(
        503,
        "API_UNAVAILABLE",
        "La API no está disponible en este momento. Probá de nuevo más tarde.",
    )
    with pytest.raises(rayacash.APIError) as info:
        call(client.invoices, "create", **INVOICE_PARAMS)
    assert info.value.code == "API_UNAVAILABLE"
    assert len(api.requests) == 1
    assert sleeps == []


def test_invoices_are_not_available_in_the_sandbox_yet(api: MockAPI, call: Caller) -> None:
    # Una clave de prueba llega a la API, que responde 403: el Facturador emite facturas reales en
    # ARCA y todavía no está disponible en el sandbox.
    client = api.client(SANDBOX_KEY)
    for method, args, kwargs in (
        ("create", (), INVOICE_PARAMS),
        ("retrieve", (facturador.INVOICE_ID,), {}),
        ("list", (), {}),
    ):
        api.add_error(
            403, "SANDBOX_NOT_SUPPORTED", "Este endpoint todavía no está disponible en un sandbox."
        )
        with pytest.raises(rayacash.PermissionDeniedError) as info:
            call(client.invoices, method, *args, **kwargs)
        assert info.value.code == "SANDBOX_NOT_SUPPORTED"
        assert api.last.headers["authorization"] == f"Bearer {SANDBOX_KEY}"
    assert len(api.requests) == 3


# --- Merchants: payments.merchants.* y el parámetro merchant de payments.create -----------------

MERCHANTS_URL = "https://api.raya.cash/v1/payments/merchants"
MERCHANT_URL = f"{MERCHANTS_URL}/{merchants.MERCHANT_ID}"
MERCHANT_ACTIONS = ["deactivate", "reactivate"]
MERCHANT_PARAMS: dict[str, Any] = {
    "name": merchants.NAME,
    "descriptor": merchants.DESCRIPTOR,
    "tax_id": merchants.TAX_ID,
}
API_NOT_ENABLED_MESSAGE = (
    "La API todavía no está habilitada para tu cuenta. Escribinos a soporte@raya.cash."
)
# El banco no respondió: 503 con Retry-After: 120, más de lo que el SDK espera.
BANK_UNAVAILABLE_MESSAGE = "No pudimos completar la operación. Probá de nuevo en unos minutos."


def test_merchants_hang_from_payments(client: rayacash.RayaClient) -> None:
    # client.payments.merchants, no client.merchants: son los merchants a cuyo nombre cobrás.
    assert type(client.payments.merchants) is MerchantService
    assert not hasattr(client, "merchants")


def test_merchant_create(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add(201, merchants.MERCHANT_ACTIVE)
    merchant = call(
        client.payments.merchants,
        "create",
        idempotency_key=IDEMPOTENCY_KEY,
        tax_id=merchants.TAX_ID,
        descriptor=merchants.DESCRIPTOR,
        name=merchants.NAME,
    )
    assert type(merchant) is rayacash.Merchant
    assert merchant.object == "merchant"
    assert merchant.id == merchants.MERCHANT_ID
    assert (merchant.name, merchant.descriptor, merchant.tax_id) == (
        merchants.NAME,
        merchants.DESCRIPTOR,
        merchants.TAX_ID,
    )
    assert (merchant.status, merchant.deactivated_by) == ("active", None)
    assert merchant.created_at == "2026-11-27T14:00:00Z"
    request = api.last
    assert (request.method, str(request.url)) == ("POST", MERCHANTS_URL)
    # El body va en el orden de la API (name, descriptor, tax_id), no en el de los kwargs.
    assert request.content == (
        b'{"name":"Panader\\u00eda Ejemplo","descriptor":"PANADERIA EJEMPLO",'
        b'"tax_id":"30715986423"}'
    )
    assert list(api.last_json().items()) == list(merchants.CREATE_BODY.items())
    assert request.headers["content-type"] == "application/json"
    assert request.headers["authorization"] == f"Bearer {TEST_KEY}"
    assert request.headers["idempotency-key"] == IDEMPOTENCY_KEY
    assert merchant.last_response is not None
    assert merchant.last_response.http_status == 201
    assert merchant.last_response.idempotency_key == IDEMPOTENCY_KEY


def test_merchant_create_without_a_key_gets_one_per_call(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    # Como payments.create: sin idempotency_key, un UUID v4 por llamada (dos altas iguales son dos
    # altas), el mismo en cada reintento de esa llamada.
    for _ in range(2):
        api.add(201, merchants.MERCHANT_ACTIVE)
        call(client.payments.merchants, "create", **MERCHANT_PARAMS)
    keys = [request.headers["idempotency-key"] for request in api.requests]
    assert len(set(keys)) == 2
    assert all(uuid.UUID(key).version == 4 for key in keys)


@pytest.mark.parametrize(
    ("kwargs", "error", "message"),
    [
        # Los tres son texto: el SDK frena lo que nunca puede andar y nombra el tipo.
        (
            {"name": None},
            TypeError,
            r"^name tiene que ser un str: el nombre de tu merchant, de 2 a 120 caracteres, "
            r"no NoneType\.$",
        ),
        ({"name": 1042}, TypeError, r"^name tiene que ser un str: .*, no int\.$"),
        (
            {"descriptor": b"PANADERIA EJEMPLO"},
            TypeError,
            r"^descriptor tiene que ser un str: el nombre que ve quien paga, de 3 a 40 "
            r"caracteres, no bytes\.$",
        ),
        (
            {"tax_id": 30715986423},
            TypeError,
            r"^tax_id tiene que ser un str: su CUIL o CUIT, 11 dígitos sin guiones, no int\.$",
        ),
        # En el orden de la API: name antes que descriptor, y descriptor antes que tax_id.
        ({"name": 1, "descriptor": 2, "tax_id": 3}, TypeError, r"^name tiene que ser un str"),
        ({"descriptor": 2, "tax_id": 3}, TypeError, r"^descriptor tiene que ser un str"),
        # Lo que el alta no recibe: status y deactivated_by los pone la API.
        ({"status": "inactive"}, TypeError, "status"),
        ({"external_reference": "comercio-1"}, TypeError, "external_reference"),
        ({"metadata": {"plan": "pro"}}, TypeError, "metadata"),
        # Los nombres de Node.js no son de Python.
        ({"taxId": merchants.TAX_ID}, TypeError, "taxId"),
        ({"idempotencyKey": "k"}, TypeError, "idempotencyKey"),
        ({"idempotency_key": "con espacios"}, ValueError, r"^idempotency_key tiene que tener"),
    ],
)
def test_merchant_create_rejects_bad_shapes_before_sending(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    kwargs: dict[str, object],
    error: type[Exception],
    message: str,
) -> None:
    with pytest.raises(error, match=message):
        call(client.payments.merchants, "create", **{**MERCHANT_PARAMS, **kwargs})
    assert api.requests == []


def test_merchant_create_needs_the_three_fields(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    service: Any = client.payments.merchants  # llamadas que el type checker ya rechaza
    for missing in MERCHANT_PARAMS:
        params = {key: value for key, value in MERCHANT_PARAMS.items() if key != missing}
        with pytest.raises(TypeError, match=missing):
            call(service, "create", **params)
    assert api.requests == []


def test_merchant_create_sends_the_descriptor_as_you_pass_it(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    # La API lo guarda en mayúsculas y sin tildes: el SDK no repite la regla.
    api.add(201, merchants.MERCHANT_ACTIVE)
    merchant = call(
        client.payments.merchants, "create", **{**MERCHANT_PARAMS, "descriptor": merchants.NAME}
    )
    assert api.last_json()["descriptor"] == "Panadería Ejemplo"
    assert merchant.descriptor == "PANADERIA EJEMPLO"


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        # De 3 a 40 caracteres (letras, números, espacios y . & -), al menos una letra y ningún
        # número de 6 cifras o más: lo valida la API, con el campo en data.field.
        ("descriptor", "PA", merchants.DESCRIPTOR_INVALID_MESSAGE),
        ("descriptor", "PANADERIA 123456", merchants.DESCRIPTOR_INVALID_MESSAGE),
        ("descriptor", "PANADERIA * EJEMPLO", merchants.DESCRIPTOR_INVALID_MESSAGE),
        ("descriptor", "PANADERIA DEL BARRIO", merchants.BLOCKED_DESCRIPTOR_MESSAGE),
        ("name", "P", merchants.NAME_INVALID_MESSAGE),
        ("name", "Panadería\nEjemplo", merchants.NAME_INVALID_MESSAGE),
        ("tax_id", "30-71598642-3", merchants.TAX_ID_INVALID_MESSAGE),
        ("tax_id", "3071598642", merchants.TAX_ID_INVALID_MESSAGE),
        ("tax_id", "20123456785", merchants.OWN_TAX_ID_MESSAGE),
    ],
)
def test_merchant_create_leaves_the_rest_to_the_api(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    field: str,
    value: str,
    message: str,
) -> None:
    api.add_error(400, "PARAMETER_INVALID", message, {"field": field})
    with pytest.raises(rayacash.InvalidRequestError) as info:
        call(client.payments.merchants, "create", **{**MERCHANT_PARAMS, field: value})
    assert type(info.value) is rayacash.InvalidRequestError
    assert info.value.code == "PARAMETER_INVALID"
    assert info.value.message == message
    assert info.value.param == field
    assert api.last_json()[field] == value  # viajó tal cual
    assert len(api.requests) == 1  # los 4xx no se reintentan


def test_merchant_create_with_a_descriptor_the_bank_rejects(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, sleeps: list[float]
) -> None:
    # El banco no aceptó el nombre: el merchant no se crea y no se reintenta (es un 422).
    message = merchants.ERROR_MESSAGES["DESCRIPTOR_REJECTED"]
    api.add_error(422, "DESCRIPTOR_REJECTED", message, {"field": "descriptor"})
    with pytest.raises(rayacash.UnprocessableEntityError) as info:
        call(client.payments.merchants, "create", **MERCHANT_PARAMS, idempotency_key="alta-1")
    assert type(info.value) is rayacash.UnprocessableEntityError
    assert info.value.code == "DESCRIPTOR_REJECTED"
    assert info.value.http_status == 422
    assert info.value.message == message
    assert info.value.data == {"field": "descriptor"}
    assert info.value.idempotency_key == "alta-1"
    assert len(api.requests) == 1
    assert sleeps == []


def test_merchant_create_is_not_retried_when_the_bank_does_not_answer(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, sleeps: list[float]
) -> None:
    # Retry-After: 120, más de 60 s: el SDK no reintenta solo, así un corte del banco nunca son
    # tres altas. El error trae retry_after y la clave, para reintentar más tarde.
    api.add_error(503, "BANK_UNAVAILABLE", BANK_UNAVAILABLE_MESSAGE, headers={"Retry-After": "120"})
    with pytest.raises(rayacash.APIError) as info:
        call(client.payments.merchants, "create", **MERCHANT_PARAMS, idempotency_key="alta-2")
    assert type(info.value) is rayacash.APIError
    assert info.value.code == "BANK_UNAVAILABLE"
    assert info.value.retry_after == 120
    assert info.value.idempotency_key == "alta-2"
    assert len(api.requests) == 1
    assert sleeps == []


def test_merchant_create_daily_limit_with_a_long_retry_after_is_not_retried(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, sleeps: list[float]
) -> None:
    # El tope diario de altas de tu cuenta: 429 con data.limit y un Retry-After largo (más de
    # 60 s): el SDK no espera, levanta el error con retry_after.
    api.add_error(
        429,
        "RATE_LIMITED",
        "Hiciste demasiadas requests. Esperá unos segundos y probá de nuevo.",
        {"limit": "daily"},
        headers={"Retry-After": "41000"},
    )
    with pytest.raises(rayacash.RateLimitError) as info:
        call(client.payments.merchants, "create", **MERCHANT_PARAMS)
    assert info.value.retry_after == 41000
    assert info.value.data == {"limit": "daily"}
    assert len(api.requests) == 1
    assert sleeps == []


def test_merchant_create_daily_limit_with_a_short_retry_after_is_retried_with_the_same_key(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, sleeps: list[float]
) -> None:
    # Como cualquier 429: con un Retry-After de 60 s o menos (la ventana del tope se libera
    # enseguida), el SDK espera y vuelve a mandar el alta con la misma clave y el mismo body (el
    # 429 no creó nada).
    api.add_error(
        429,
        "RATE_LIMITED",
        "Hiciste demasiadas requests. Esperá unos segundos y probá de nuevo.",
        {"limit": "daily"},
        headers={"Retry-After": "1"},
    )
    api.add(201, merchants.MERCHANT_ACTIVE)
    merchant = call(client.payments.merchants, "create", **MERCHANT_PARAMS)
    assert type(merchant) is rayacash.Merchant
    assert merchant.id == merchants.MERCHANT_ID
    keys = [request.headers["idempotency-key"] for request in api.requests]
    assert len(keys) == 2
    assert len(set(keys)) == 1
    assert uuid.UUID(keys[0]).version == 4
    assert len({request.content for request in api.requests}) == 1
    assert sleeps == [1.0]
    assert merchant.last_response is not None
    assert merchant.last_response.idempotency_key == keys[0]


def test_merchant_create_retries_with_the_same_key(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, sleeps: list[float]
) -> None:
    # Un 503 TEMPORARILY_UNAVAILABLE (Retry-After: 5) y un corte se reintentan, siempre con la
    # misma Idempotency-Key y el mismo body: nunca son dos altas.
    api.add_error(503, "TEMPORARILY_UNAVAILABLE", headers={"Retry-After": "5"})
    api.fail_with(httpx.ConnectError("cortado"))
    api.add(201, merchants.MERCHANT_ACTIVE)
    merchant = call(client.payments.merchants, "create", **MERCHANT_PARAMS)
    assert merchant.id == merchants.MERCHANT_ID
    keys = [request.headers["idempotency-key"] for request in api.requests]
    assert len(keys) == 3
    assert len(set(keys)) == 1
    assert len({request.content for request in api.requests}) == 1
    assert sleeps == [5.0, 1.0]


@pytest.mark.parametrize(
    ("status", "code", "message", "data", "cls"),
    [
        # Fuera del piloto de los merchants.
        (403, "API_NOT_ENABLED", API_NOT_ENABLED_MESSAGE, None, rayacash.PermissionDeniedError),
        (
            403,
            "MERCHANT_NOT_CONFIGURED",
            "Para crear pagos, primero configurá tu negocio en Configuración › Negocio.",
            None,
            rayacash.PermissionDeniedError,
        ),
        (
            400,
            "PARAMETER_MISSING",
            "Falta el parámetro tax_id.",
            {"field": "tax_id"},
            rayacash.InvalidRequestError,
        ),
        # La misma clave con otros datos: es otra alta y lleva otra clave.
        (
            409,
            "IDEMPOTENCY_KEY_REUSED",
            "Ya usaste esta Idempotency-Key con otros datos. Usá una clave nueva para cada "
            "operación.",
            None,
            rayacash.IdempotencyError,
        ),
        # Los merchants apagados: un interruptor, no un corte.
        (
            503,
            "API_UNAVAILABLE",
            "La API no está disponible en este momento. Probá de nuevo más tarde.",
            None,
            rayacash.APIError,
        ),
    ],
)
def test_merchant_create_errors_are_not_retried(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    sleeps: list[float],
    status: int,
    code: str,
    message: str,
    data: dict[str, Any] | None,
    cls: type[rayacash.RayaError],
) -> None:
    api.add_error(status, code, message, data)
    with pytest.raises(cls) as info:
        call(client.payments.merchants, "create", **MERCHANT_PARAMS, idempotency_key="alta-3")
    assert type(info.value) is cls
    assert info.value.code == code
    assert info.value.message == message
    assert info.value.data == data
    assert info.value.idempotency_key == "alta-3"
    assert len(api.requests) == 1
    assert sleeps == []


def test_merchant_retrieve(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add(200, merchants.MERCHANT_ACTIVE)
    merchant = call(client.payments.merchants, "retrieve", merchants.MERCHANT_ID)
    assert type(merchant) is rayacash.Merchant
    assert merchant.to_dict() == merchants.MERCHANT_ACTIVE
    request = api.last
    assert (request.method, str(request.url)) == ("GET", MERCHANT_URL)
    assert request.content == b""
    assert "content-type" not in request.headers
    assert "idempotency-key" not in request.headers
    assert request.headers["authorization"] == f"Bearer {TEST_KEY}"


def test_merchant_not_found(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    # Ajeno, inexistente o con un id que no es mch_ y 24 letras o números: el mismo 404, sin data.
    api.add_error(404, "MERCHANT_NOT_FOUND", merchants.ERROR_MESSAGES["MERCHANT_NOT_FOUND"])
    with pytest.raises(rayacash.NotFoundError) as info:
        call(client.payments.merchants, "retrieve", "mch_corto")
    assert type(info.value) is rayacash.NotFoundError
    assert info.value.code == "MERCHANT_NOT_FOUND"
    assert info.value.http_status == 404
    assert info.value.message == "No encontramos ese merchant."
    assert info.value.data is None
    assert info.value.param is None
    assert api.last.url.path == "/v1/payments/merchants/mch_corto"
    assert len(api.requests) == 1


@pytest.mark.parametrize("method", ["retrieve", "update", *MERCHANT_ACTIONS])
@pytest.mark.parametrize(
    ("value", "message"),
    [
        ("", "no puede estar vacío"),
        ("   ", "no puede estar vacío"),
        (".", r'no puede ser "\." ni "\.\."'),
        ("..", r'no puede ser "\." ni "\.\."'),
    ],
)
def test_merchant_ids_fail_before_sending(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    method: str,
    value: str,
    message: str,
) -> None:
    with pytest.raises(ValueError, match=rf"^merchant_id {message}\.$"):
        call(client.payments.merchants, method, value)
    assert api.requests == []


def test_merchant_ids_are_strings_and_are_encoded(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    with pytest.raises(TypeError, match=r"^merchant_id tiene que ser un str, no int\.$"):
        call(client.payments.merchants, "retrieve", 1234)
    # El Merchant entero tampoco: es un dict, no su id.
    merchant = rayacash.Merchant.construct_from(merchants.MERCHANT_ACTIVE)
    with pytest.raises(TypeError, match=r"^merchant_id tiene que ser un str, no Merchant\.$"):
        call(client.payments.merchants, "deactivate", merchant)
    assert api.requests == []
    # Un id sin el formato mch_ no se valida acá: lo responde la API (404). Viaja codificado.
    api.add(200, merchants.MERCHANT_ACTIVE)
    call(client.payments.merchants, "retrieve", "../balance")
    assert api.last.url.raw_path == b"/v1/payments/merchants/..%2Fbalance"
    api.add(200, merchants.MERCHANT_INACTIVE)
    call(client.payments.merchants, "deactivate", "mch x")
    assert api.last.url.raw_path == b"/v1/payments/merchants/mch%20x/deactivate"


def test_merchant_list(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add(200, merchants.MERCHANT_LIST)
    page = call(client.payments.merchants, "list", cursor="c1", limit=10, status="active")
    assert type(page) is rayacash.ListObject
    assert [type(merchant) for merchant in page] == [rayacash.Merchant] * 2
    # Del más nuevo al más viejo.
    assert [merchant.id for merchant in page] == [merchants.MERCHANT_ID, merchants.OTHER_ID]
    assert page.has_more is False
    assert page.next_cursor is None
    request = api.last
    assert (request.method, request.url.path) == ("GET", "/v1/payments/merchants")
    # La query exacta, en el orden de la API: status, limit y cursor.
    assert request.url.query == b"status=active&limit=10&cursor=c1"
    assert request.content == b""
    assert "idempotency-key" not in request.headers


def test_merchant_list_without_filters(client: rayacash.RayaClient, api: MockAPI) -> None:
    api.add(200, merchants.MERCHANT_LIST)
    client.payments.merchants.list()
    assert str(api.last.url) == MERCHANTS_URL


@pytest.mark.parametrize(
    ("kwargs", "error", "message"),
    [
        ({"status": True}, TypeError, "^status no puede ser un bool"),
        ({"status": ["active", "inactive"]}, TypeError, "^status no acepta un list"),
        ({"limit": 1.5}, TypeError, "^limit no acepta un float"),
        # Sin filtro por CUIL o CUIT (sería un dato personal en la URL), por nombre ni por fecha.
        ({"tax_id": merchants.TAX_ID}, TypeError, "tax_id"),
        ({"name": merchants.NAME}, TypeError, "name"),
        ({"created_gte": "2026-11-01T00:00:00-03:00"}, TypeError, "created_gte"),
    ],
)
def test_merchant_list_rejects_bad_filters_before_sending(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    kwargs: dict[str, object],
    error: type[Exception],
    message: str,
) -> None:
    with pytest.raises(error, match=message):
        call(client.payments.merchants, "list", **kwargs)
    assert api.requests == []


def test_merchant_list_leaves_the_status_to_the_api(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    # Solo active o inactive: otro valor viaja y responde la API.
    api.add_error(400, "PARAMETER_INVALID", merchants.STATUS_INVALID_MESSAGE, {"field": "status"})
    service: Any = client.payments.merchants  # un status que el type checker ya rechaza
    with pytest.raises(rayacash.InvalidRequestError) as info:
        call(service, "list", status="pending")
    assert info.value.param == "status"
    assert info.value.message == merchants.STATUS_INVALID_MESSAGE
    assert api.last.url.query == b"status=pending"


def test_merchant_update(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add(200, merchants.MERCHANT_RENAMED)
    merchant = call(
        client.payments.merchants,
        "update",
        merchants.MERCHANT_ID,
        descriptor=merchants.NEW_DESCRIPTOR,
    )
    assert type(merchant) is rayacash.Merchant
    assert (merchant.id, merchant.descriptor) == (merchants.MERCHANT_ID, merchants.NEW_DESCRIPTOR)
    request = api.last
    assert (request.method, str(request.url)) == ("POST", MERCHANT_URL)
    # Solo lo que cambia.
    assert request.content == b'{"descriptor":"PANADERIA EJEMPLO CENTRO"}'
    assert request.headers["content-type"] == "application/json"
    key = request.headers["idempotency-key"]
    assert uuid.UUID(key).version == 4
    assert merchant.last_response is not None
    assert merchant.last_response.idempotency_key == key
    assert merchant.last_response.http_status == 200


def test_merchant_update_sends_the_body_in_the_order_of_the_api(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    api.add(200, {**merchants.MERCHANT_RENAMED, "name": "Panadería Ejemplo Centro"})
    merchant = call(
        client.payments.merchants,
        "update",
        merchants.MERCHANT_ID,
        idempotency_key="cambio-1",
        descriptor=merchants.NEW_DESCRIPTOR,
        name="Panadería Ejemplo Centro",
    )
    assert merchant.name == "Panadería Ejemplo Centro"
    assert list(api.last_json().items()) == [
        ("name", "Panadería Ejemplo Centro"),
        ("descriptor", merchants.NEW_DESCRIPTOR),
    ]
    assert api.last.headers["idempotency-key"] == "cambio-1"


def test_merchant_update_without_changes_sends_an_empty_object(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    # Sin name ni descriptor (o en None), no cambia nada: la API devuelve el merchant como está.
    api.add(200, merchants.MERCHANT_ACTIVE)
    merchant = call(client.payments.merchants, "update", merchants.MERCHANT_ID)
    assert merchant.to_dict() == merchants.MERCHANT_ACTIVE
    assert api.last.content == b"{}"
    assert api.last.headers["content-type"] == "application/json"
    api.add(200, merchants.MERCHANT_ACTIVE)
    call(client.payments.merchants, "update", merchants.MERCHANT_ID, name=None, descriptor=None)
    assert api.last.content == b"{}"


@pytest.mark.parametrize(
    ("kwargs", "error", "message"),
    [
        ({"name": 1042}, TypeError, r"^name tiene que ser un str: .*, no int\.$"),
        (
            {"descriptor": ["PANADERIA"]},
            TypeError,
            r"^descriptor tiene que ser un str: .*, no list\.$",
        ),
        ({"name": 1, "descriptor": 2}, TypeError, r"^name tiene que ser un str"),
        # El CUIL o CUIT no se cambia, y el estado va con deactivate y reactivate.
        ({"tax_id": merchants.TAX_ID}, TypeError, "tax_id"),
        ({"status": "inactive"}, TypeError, "status"),
        ({"idempotency_key": ""}, ValueError, r"^idempotency_key tiene que tener"),
    ],
)
def test_merchant_update_rejects_bad_shapes_before_sending(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    kwargs: dict[str, object],
    error: type[Exception],
    message: str,
) -> None:
    with pytest.raises(error, match=message):
        call(client.payments.merchants, "update", merchants.MERCHANT_ID, **kwargs)
    assert api.requests == []


@pytest.mark.parametrize(
    ("status", "code", "data", "cls", "headers"),
    [
        # Inactive no se actualiza, tampoco si lo desactivamos nosotros.
        (
            409,
            "MERCHANT_STATUS_CONFLICT",
            {"status": "inactive", "deactivated_by": "account"},
            rayacash.ConflictError,
            None,
        ),
        (
            409,
            "MERCHANT_STATUS_CONFLICT",
            {"status": "inactive", "deactivated_by": "raya"},
            rayacash.ConflictError,
            None,
        ),
        # Un descriptor nuevo que el banco no acepta, o un banco que no responde: no cambia nada.
        (
            422,
            "DESCRIPTOR_REJECTED",
            {"field": "descriptor"},
            rayacash.UnprocessableEntityError,
            None,
        ),
        (503, "BANK_UNAVAILABLE", None, rayacash.APIError, {"Retry-After": "120"}),
        (404, "MERCHANT_NOT_FOUND", None, rayacash.NotFoundError, None),
    ],
)
def test_merchant_update_errors_are_not_retried(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    sleeps: list[float],
    status: int,
    code: str,
    data: dict[str, Any] | None,
    cls: type[rayacash.RayaError],
    headers: dict[str, str] | None,
) -> None:
    message = merchants.ERROR_MESSAGES.get(code, BANK_UNAVAILABLE_MESSAGE)
    api.add_error(status, code, message, data, headers=headers)
    with pytest.raises(cls) as info:
        call(
            client.payments.merchants,
            "update",
            merchants.MERCHANT_ID,
            descriptor=merchants.NEW_DESCRIPTOR,
            idempotency_key="cambio-2",
        )
    assert type(info.value) is cls  # un 409 de estos no es un IdempotencyError
    assert info.value.code == code
    assert info.value.message == message
    assert info.value.data == data
    assert info.value.idempotency_key == "cambio-2"
    assert len(api.requests) == 1
    assert sleeps == []


@pytest.mark.parametrize("action", MERCHANT_ACTIONS)
def test_merchant_actions(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, action: str
) -> None:
    api.add(200, merchants.MERCHANT_INACTIVE)
    merchant = call(client.payments.merchants, action, merchants.MERCHANT_ID)
    assert type(merchant) is rayacash.Merchant
    request = api.last
    assert (request.method, str(request.url)) == ("POST", f"{MERCHANT_URL}/{action}")
    assert request.content == b""  # las acciones van sin body
    assert "content-type" not in request.headers
    assert request.headers["content-length"] == "0"
    assert request.headers["authorization"] == f"Bearer {TEST_KEY}"
    key = request.headers["idempotency-key"]
    assert uuid.UUID(key).version == 4
    assert merchant.last_response is not None
    assert merchant.last_response.idempotency_key == key


@pytest.mark.parametrize("action", MERCHANT_ACTIONS)
def test_merchant_actions_with_your_key(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, action: str
) -> None:
    api.add(200, merchants.MERCHANT_ACTIVE)
    merchant = call(
        client.payments.merchants, action, merchants.MERCHANT_ID, idempotency_key=f"{action}-1"
    )
    assert api.last.headers["idempotency-key"] == f"{action}-1"
    assert merchant.last_response is not None
    assert merchant.last_response.idempotency_key == f"{action}-1"
    with pytest.raises(ValueError, match=r"^idempotency_key tiene que tener de 1 a 255"):
        call(
            client.payments.merchants,
            action,
            merchants.MERCHANT_ID,
            idempotency_key="con espacios",
        )
    # Sin body: no hay parámetros para mandar.
    with pytest.raises(TypeError, match="reason"):
        call(client.payments.merchants, action, merchants.MERCHANT_ID, reason="cierre")
    assert len(api.requests) == 1


def test_merchant_deactivate_and_reactivate(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    api.add(200, merchants.MERCHANT_INACTIVE)
    inactive = call(client.payments.merchants, "deactivate", merchants.MERCHANT_ID)
    assert (inactive.status, inactive.deactivated_by) == ("inactive", "account")
    # Repetirla no cambia nada: lo devuelve igual.
    api.add(200, merchants.MERCHANT_INACTIVE)
    again = call(client.payments.merchants, "deactivate", merchants.MERCHANT_ID)
    assert again.to_dict() == inactive.to_dict()
    api.add(200, merchants.MERCHANT_ACTIVE)
    active = call(client.payments.merchants, "reactivate", merchants.MERCHANT_ID)
    assert (active.status, active.deactivated_by) == ("active", None)
    path = f"/v1/payments/merchants/{merchants.MERCHANT_ID}"
    assert [request.url.path for request in api.requests] == [
        f"{path}/deactivate",
        f"{path}/deactivate",
        f"{path}/reactivate",
    ]


def test_merchant_reactivate_after_raya_deactivated_it_is_a_conflict(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, sleeps: list[float]
) -> None:
    # Uno que desactivamos nosotros no se reactiva: 409 con su estado.
    data = {"status": "inactive", "deactivated_by": "raya"}
    api.add_error(
        409,
        "MERCHANT_STATUS_CONFLICT",
        merchants.ERROR_MESSAGES["MERCHANT_STATUS_CONFLICT"],
        data,
    )
    with pytest.raises(rayacash.ConflictError) as info:
        call(client.payments.merchants, "reactivate", merchants.MERCHANT_ID, idempotency_key="r-1")
    assert type(info.value) is rayacash.ConflictError  # no es un IdempotencyError
    assert info.value.code == "MERCHANT_STATUS_CONFLICT"
    assert info.value.data == data
    assert info.value.idempotency_key == "r-1"
    assert len(api.requests) == 1  # no se reintenta
    assert sleeps == []


def test_merchant_gets_take_no_idempotency_key(client: rayacash.RayaClient, api: MockAPI) -> None:
    service: Any = client.payments.merchants  # llamadas que el type checker ya rechaza
    with pytest.raises(TypeError, match="idempotency_key"):
        service.retrieve(merchants.MERCHANT_ID, idempotency_key="k")
    with pytest.raises(TypeError, match="idempotency_key"):
        service.list(idempotency_key="k")
    assert api.requests == []


def test_merchant_each_post_without_a_key_gets_its_own(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    api.add(201, merchants.MERCHANT_ACTIVE)
    call(client.payments.merchants, "create", **MERCHANT_PARAMS)
    api.add(200, merchants.MERCHANT_RENAMED)
    call(
        client.payments.merchants,
        "update",
        merchants.MERCHANT_ID,
        descriptor=merchants.NEW_DESCRIPTOR,
    )
    for action in MERCHANT_ACTIONS:
        api.add(200, merchants.MERCHANT_ACTIVE)
        call(client.payments.merchants, action, merchants.MERCHANT_ID)
    keys = [request.headers["idempotency-key"] for request in api.requests]
    assert len(set(keys)) == 4
    assert all(uuid.UUID(key).version == 4 for key in keys)


def test_merchant_options_per_call(
    client: rayacash.RayaClient, api: MockAPI, sleeps: list[float]
) -> None:
    api.add_error(503, "TEMPORARILY_UNAVAILABLE", headers={"Retry-After": "5"})
    with pytest.raises(rayacash.APIError) as info:
        client.payments.merchants.retrieve(
            merchants.MERCHANT_ID,
            options={"api_key": OTHER_KEY, "timeout": 10, "max_network_retries": 0},
        )
    assert info.value.code == "TEMPORARILY_UNAVAILABLE"
    assert api.last.headers["authorization"] == f"Bearer {OTHER_KEY}"
    assert api.last.extensions["timeout"]["read"] == 10.0
    assert len(api.requests) == 1
    assert sleeps == []


def test_payment_create_with_a_merchant(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    api.add(201, merchants.PAYMENT_WITH_MERCHANT)
    payment = call(
        client.payments,
        "create",
        merchant=merchants.MERCHANT_ID,
        metadata={"cliente_id": "8812"},
        amount=15000,
    )
    assert type(payment) is rayacash.Payment
    assert payment.merchant == merchants.MERCHANT_ID
    assert payment.get("merchant") == merchants.MERCHANT_ID
    request = api.last
    assert (request.method, request.url.path) == ("POST", "/v1/payments")
    # merchant va último, después de metadata: el orden de la API.
    assert request.content == (
        b'{"amount":15000,"metadata":{"cliente_id":"8812"},'
        b'"merchant":"mch_8fK2nQ4xLz7Rb1Tv9Wc3Yd5H"}'
    )
    assert uuid.UUID(request.headers["idempotency-key"]).version == 4


def test_payment_create_with_every_param_and_a_merchant(
    client: rayacash.RayaClient, api: MockAPI
) -> None:
    api.add(201, merchants.PAYMENT_WITH_MERCHANT)
    client.payments.create(
        merchant=merchants.MERCHANT_ID,
        metadata={"cliente_id": "8812"},
        return_url="https://tienda.example.com/pedidos/1042",
        external_reference="pedido-1042",
        description="Pedido #1042",
        amount=15000,
    )
    assert list(api.last_json()) == [
        "amount",
        "description",
        "external_reference",
        "return_url",
        "metadata",
        "merchant",
    ]


def test_payment_create_without_a_merchant_does_not_send_it(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    # Sin merchant (o en None), el body es el de siempre: la API no lo recibe.
    api.add(201, PAYMENT_PENDING)
    payment = call(client.payments, "create", amount=15000, merchant=None)
    assert api.last.content == b'{"amount":15000}'
    assert payment.merchant is None


@pytest.mark.parametrize(
    ("value", "type_name"),
    [(1042, "int"), ({"id": merchants.MERCHANT_ID}, "dict"), (b"mch_x", "bytes")],
)
def test_payment_create_rejects_a_merchant_that_is_not_an_id(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, value: object, type_name: str
) -> None:
    with pytest.raises(
        TypeError,
        match=(
            r"^merchant tiene que ser un str: el id de uno de tus merchants \(mch_…\), "
            rf"no {type_name}\.$"
        ),
    ):
        call(client.payments, "create", amount=15000, merchant=value)
    assert api.requests == []


def test_payment_create_with_the_merchant_instead_of_its_id(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    # El error más común: el Merchant entero (un dict) en vez de su id.
    merchant = rayacash.Merchant.construct_from(merchants.MERCHANT_ACTIVE)
    with pytest.raises(TypeError, match=r"\(mch_…\), no Merchant\.$"):
        call(client.payments, "create", amount=15000, merchant=merchant)
    assert api.requests == []


@pytest.mark.parametrize(
    ("status", "code", "message", "data", "cls"),
    [
        # Un id que no es mch_ y 24 letras o números: lo valida la API.
        (
            400,
            "PARAMETER_INVALID",
            merchants.MERCHANT_PARAM_INVALID_MESSAGE,
            {"field": "merchant"},
            rayacash.InvalidRequestError,
        ),
        # Uno que no es de tu cuenta, como el de un sandbox con la clave real.
        (
            404,
            "MERCHANT_NOT_FOUND",
            merchants.ERROR_MESSAGES["MERCHANT_NOT_FOUND"],
            {"field": "merchant"},
            rayacash.NotFoundError,
        ),
        # Desactivado: los pagos nuevos a su nombre no van.
        (
            409,
            "MERCHANT_STATUS_CONFLICT",
            merchants.ERROR_MESSAGES["MERCHANT_STATUS_CONFLICT"],
            {"status": "inactive", "deactivated_by": "account"},
            rayacash.ConflictError,
        ),
        # Mandaste merchant y tu cuenta todavía no tiene merchants.
        (403, "API_NOT_ENABLED", API_NOT_ENABLED_MESSAGE, None, rayacash.PermissionDeniedError),
    ],
)
def test_payment_create_with_a_merchant_errors_are_not_retried(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    sleeps: list[float],
    status: int,
    code: str,
    message: str,
    data: dict[str, Any] | None,
    cls: type[rayacash.RayaError],
) -> None:
    api.add_error(status, code, message, data)
    with pytest.raises(cls) as info:
        call(
            client.payments,
            "create",
            amount=15000,
            merchant="mch_corto",
            idempotency_key="pago-1",
        )
    assert type(info.value) is cls
    assert info.value.code == code
    assert info.value.message == message
    assert info.value.data == data
    assert info.value.idempotency_key == "pago-1"
    if isinstance(info.value, rayacash.InvalidRequestError):
        assert info.value.param == "merchant"
    assert api.last_json()["merchant"] == "mch_corto"
    assert len(api.requests) == 1
    assert sleeps == []


def test_merchants_work_in_the_sandbox(api: MockAPI, call: Caller) -> None:
    # Con la clave de prueba, la misma API: el merchant queda active al instante (sin el banco) y
    # un pago a su nombre usa el CVU y el alias de prueba de siempre.
    client = api.client(SANDBOX_KEY)
    api.add(201, merchants.SANDBOX_MERCHANT)
    merchant = call(client.payments.merchants, "create", **MERCHANT_PARAMS)
    assert (merchant.id, merchant.status) == (merchants.SANDBOX_MERCHANT_ID, "active")
    assert api.last.headers["authorization"] == f"Bearer {SANDBOX_KEY}"
    assert uuid.UUID(api.last.headers["idempotency-key"]).version == 4
    api.add(201, merchants.SANDBOX_PAYMENT_WITH_MERCHANT)
    payment = call(client.payments, "create", amount=2500, merchant=merchant.id)
    assert payment.merchant == merchants.SANDBOX_MERCHANT_ID
    assert payment.bank_transfer.cvu.startswith("00000002")
    assert payment.bank_transfer.alias == "sandbox.no.transferir"
    assert api.last_json() == {"amount": 2500, "merchant": merchants.SANDBOX_MERCHANT_ID}
    inactive = {**merchants.SANDBOX_MERCHANT, "status": "inactive", "deactivated_by": "account"}
    for method, args, kwargs, fixture in (
        ("retrieve", (merchant.id,), {}, merchants.SANDBOX_MERCHANT),
        ("list", (), {"status": "active"}, {**merchants.MERCHANT_LIST, "data": [merchant]}),
        ("update", (merchant.id,), {"descriptor": merchants.NEW_DESCRIPTOR}, merchant),
        ("deactivate", (merchant.id,), {}, inactive),
        ("reactivate", (merchant.id,), {}, merchants.SANDBOX_MERCHANT),
    ):
        api.add(200, fixture)
        call(client.payments.merchants, method, *args, **kwargs)
        assert api.last.headers["authorization"] == f"Bearer {SANDBOX_KEY}"
    assert len(api.requests) == 7


def test_a_sandbox_merchant_does_not_exist_with_the_real_key(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    # Al pasar a producción: los mch_ del sandbox no existen en tu cuenta real.
    api.add_error(
        404,
        "MERCHANT_NOT_FOUND",
        merchants.ERROR_MESSAGES["MERCHANT_NOT_FOUND"],
        {"field": "merchant"},
    )
    with pytest.raises(rayacash.NotFoundError) as info:
        call(client.payments, "create", amount=15000, merchant=merchants.SANDBOX_MERCHANT_ID)
    assert info.value.code == "MERCHANT_NOT_FOUND"
    assert info.value.param == "merchant"
    assert api.last.headers["authorization"] == f"Bearer {TEST_KEY}"


# --- Productos y links de pago: products.* y payment_links.*, con la clave secreta ---------------

PRODUCTS_URL = "https://api.raya.cash/v1/products"
PRODUCT_URL = f"{PRODUCTS_URL}/{links.PRODUCT_ID}"
PAYMENT_LINKS_URL = "https://api.raya.cash/v1/payment_links"
PAYMENT_LINK_URL = f"{PAYMENT_LINKS_URL}/{links.LINK_ID}"
PRODUCT_PARAMS: dict[str, Any] = {"name": "Remera negra", "unit_price": 15000}
LINK_PARAMS: dict[str, Any] = {"items": [{"product": links.PRODUCT_ID}]}
# Los mismos montos que en payments.create: viajan como número JSON exacto.
UNIT_PRICES = [
    (15000, b"15000"),
    (15000.5, b"15000.5"),
    (Decimal("15000.50"), b"15000.5"),
    ("15000.50", b"15000.5"),
    (Decimal("0.1"), b"0.1"),  # fuera de rango: lo responde la API
]
BAD_UNIT_PRICES = [
    (True, TypeError, r"unit_price no puede ser un bool"),
    ([15000], TypeError, r"unit_price tiene que ser un número en pesos .*, no list\.$"),
    ("quince mil", ValueError, r"unit_price 'quince mil' no es un número"),
    (float("nan"), ValueError, r"unit_price tiene que ser un número finito"),
]


def test_products_and_payment_links_hang_from_the_client(client: rayacash.RayaClient) -> None:
    assert type(client.products) is ProductService
    assert type(client.payment_links) is PaymentLinkService


def test_product_create(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add(201, links.PRODUCT)
    product = call(
        client.products,
        "create",
        idempotency_key=IDEMPOTENCY_KEY,
        image_url="https://tienda.example.com/remera-negra.jpg",
        description="Algodón peinado, talle único.",
        unit_price=15000,
        name="Remera negra",
    )
    assert type(product) is rayacash.Product
    assert product.to_dict() == links.PRODUCT
    assert product.image_url is None  # todavía la estamos procesando
    request = api.last
    assert (request.method, str(request.url)) == ("POST", PRODUCTS_URL)
    # El body va en el orden de la API (name, unit_price, description, image_url), no en el de los
    # kwargs.
    assert request.content == (
        b'{"name":"Remera negra","unit_price":15000,'
        b'"description":"Algod\\u00f3n peinado, talle \\u00fanico.",'
        b'"image_url":"https://tienda.example.com/remera-negra.jpg"}'
    )
    assert request.headers["content-type"] == "application/json"
    assert request.headers["authorization"] == f"Bearer {TEST_KEY}"
    assert request.headers["idempotency-key"] == IDEMPOTENCY_KEY
    assert product.last_response is not None
    assert product.last_response.http_status == 201
    assert product.last_response.idempotency_key == IDEMPOTENCY_KEY


def test_product_create_with_the_minimum(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    # Los opcionales en None no viajan y, sin idempotency_key, un UUID v4 por llamada.
    for _ in range(2):
        api.add(201, links.PRODUCT)
        call(client.products, "create", **PRODUCT_PARAMS, description=None, image_url=None)
        assert api.last.content == b'{"name":"Remera negra","unit_price":15000}'
    keys = [request.headers["idempotency-key"] for request in api.requests]
    assert len(set(keys)) == 2
    assert all(uuid.UUID(key).version == 4 for key in keys)


@pytest.mark.parametrize(("unit_price", "expected"), UNIT_PRICES)
def test_unit_price_travels_as_an_exact_number(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    unit_price: rayacash.Amount,
    expected: bytes,
) -> None:
    api.add(201, links.PRODUCT)
    call(client.products, "create", name="Remera", unit_price=unit_price)
    assert api.last.content == b'{"name":"Remera","unit_price":' + expected + b"}"
    api.add(200, links.PRODUCT)
    call(client.products, "update", links.PRODUCT_ID, unit_price=unit_price)
    assert api.last.content == b'{"unit_price":' + expected + b"}"
    # También el de un ítem suelto de un link.
    api.add(201, links.PAYMENT_LINK_ORDER)
    call(client.payment_links, "create", items=[{"name": "Remera", "unit_price": unit_price}])
    assert api.last.content == (b'{"items":[{"name":"Remera","unit_price":' + expected + b"}]}")


@pytest.mark.parametrize(("unit_price", "error", "message"), BAD_UNIT_PRICES)
def test_a_unit_price_that_is_not_a_number_fails_before_sending(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    unit_price: object,
    error: type[Exception],
    message: str,
) -> None:
    with pytest.raises(error, match=f"^{message}"):
        call(client.products, "create", name="Remera", unit_price=unit_price)
    with pytest.raises(error, match=f"^{message}"):
        call(client.products, "update", links.PRODUCT_ID, unit_price=unit_price)
    # En un ítem suelto, con su posición.
    items = [{"product": links.PRODUCT_ID}, {"name": "Remera", "unit_price": unit_price}]
    with pytest.raises(error, match=rf"^items\[1\]\.{message}"):
        call(client.payment_links, "create", items=items)
    assert api.requests == []


@pytest.mark.parametrize(
    ("kwargs", "error", "message"),
    [
        ({"unit_price": None}, TypeError, r"^unit_price tiene que ser un número .*, no NoneType"),
        # Lo que el alta no recibe: el estado lo pone la API y la moneda es siempre ARS.
        ({"status": "active"}, TypeError, "status"),
        ({"currency": "ARS"}, TypeError, "currency"),
        # Los nombres de Node.js no son de Python.
        ({"unitPrice": 15000}, TypeError, "unitPrice"),
        ({"imageUrl": "https://tienda.example.com/x.jpg"}, TypeError, "imageUrl"),
        ({"idempotency_key": "con espacios"}, ValueError, r"^idempotency_key tiene que tener"),
    ],
)
def test_product_create_rejects_bad_shapes_before_sending(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    kwargs: dict[str, object],
    error: type[Exception],
    message: str,
) -> None:
    with pytest.raises(error, match=message):
        call(client.products, "create", **{**PRODUCT_PARAMS, **kwargs})
    service: Any = client.products  # llamadas que el type checker ya rechaza
    for missing in PRODUCT_PARAMS:
        params = {key: value for key, value in PRODUCT_PARAMS.items() if key != missing}
        with pytest.raises(TypeError, match=missing):
            call(service, "create", **params)
    assert api.requests == []


@pytest.mark.parametrize(
    ("method", "field", "value", "message"),
    [
        ("create", "name", "", links.NAME_INVALID_MESSAGE),
        ("create", "name", "Remera\nnegra", links.NAME_INVALID_MESSAGE),
        ("create", "unit_price", 0, links.UNIT_PRICE_INVALID_MESSAGE),
        ("create", "image_url", "http://10.0.0.1/x.jpg", links.IMAGE_URL_INVALID_MESSAGE),
        ("update", "status", "deleted", links.PRODUCT_STATUS_INVALID_MESSAGE),
    ],
)
def test_product_rules_are_left_to_the_api(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    method: str,
    field: str,
    value: object,
    message: str,
) -> None:
    api.add_error(400, "PARAMETER_INVALID", message, {"field": field})
    args = (links.PRODUCT_ID,) if method == "update" else ()
    params = {**PRODUCT_PARAMS, field: value} if method == "create" else {field: value}
    with pytest.raises(rayacash.InvalidRequestError) as info:
        call(client.products, method, *args, **params)
    assert type(info.value) is rayacash.InvalidRequestError
    assert (info.value.code, info.value.message) == ("PARAMETER_INVALID", message)
    assert info.value.param == field
    assert api.last_json()[field] == value  # viajó tal cual
    assert len(api.requests) == 1  # los 4xx no se reintentan


def test_product_retrieve(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add(200, links.PRODUCT_WITH_IMAGE)
    product = call(client.products, "retrieve", links.PRODUCT_ID)
    assert type(product) is rayacash.Product
    assert product.to_dict() == links.PRODUCT_WITH_IMAGE
    assert product.image_url == links.PRODUCT_IMAGE_URL
    request = api.last
    assert (request.method, str(request.url)) == ("GET", PRODUCT_URL)
    assert request.content == b""
    assert "content-type" not in request.headers
    assert "idempotency-key" not in request.headers
    assert request.headers["authorization"] == f"Bearer {TEST_KEY}"


def test_product_list(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add(200, links.PRODUCT_LIST)
    page = call(client.products, "list", cursor="c1", limit=10, status="active")
    assert type(page) is rayacash.ListObject
    assert [type(product) for product in page] == [rayacash.Product] * 2
    request = api.last
    assert (request.method, request.url.path) == ("GET", "/v1/products")
    # La query exacta, en el orden de la API: status, limit y cursor.
    assert request.url.query == b"status=active&limit=10&cursor=c1"
    assert request.content == b""
    assert "idempotency-key" not in request.headers
    api.add(200, links.PRODUCT_LIST)
    call(client.products, "list")
    assert str(api.last.url) == PRODUCTS_URL


def test_product_update_sends_only_what_changes(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    api.add(200, {**links.PRODUCT, "unit_price": 16500})
    product = call(client.products, "update", links.PRODUCT_ID, unit_price=16500)
    assert type(product) is rayacash.Product
    assert product.unit_price == 16500
    request = api.last
    assert (request.method, str(request.url)) == ("POST", PRODUCT_URL)
    assert request.content == b'{"unit_price":16500}'
    assert request.headers["content-type"] == "application/json"
    key = request.headers["idempotency-key"]
    assert uuid.UUID(key).version == 4
    assert product.last_response is not None
    assert product.last_response.idempotency_key == key


def test_product_update_sends_the_body_in_the_order_of_the_api(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    api.add(200, links.PRODUCT)
    call(
        client.products,
        "update",
        links.PRODUCT_ID,
        idempotency_key="cambio-1",
        status="active",
        image_url="https://tienda.example.com/otra.png",
        description="Talle único.",
        unit_price=Decimal("16500.50"),
        name="Remera negra lisa",
    )
    assert api.last.content == (
        b'{"name":"Remera negra lisa","unit_price":16500.5,'
        b'"description":"Talle \\u00fanico.",'
        b'"image_url":"https://tienda.example.com/otra.png","status":"active"}'
    )
    assert api.last.headers["idempotency-key"] == "cambio-1"


def test_product_update_clears_with_an_empty_string_and_skips_none(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    # "" viaja: borra la descripción o la imagen. None no viaja: queda como está.
    api.add(200, {**links.PRODUCT, "description": None})
    product = call(client.products, "update", links.PRODUCT_ID, description="", image_url="")
    assert api.last.content == b'{"description":"","image_url":""}'
    assert (product.description, product.image_url) == (None, None)
    api.add(200, links.PRODUCT)
    call(
        client.products,
        "update",
        links.PRODUCT_ID,
        name=None,
        unit_price=None,
        description=None,
        image_url=None,
        status=None,
    )
    assert api.last.content == b"{}"
    assert api.last.headers["content-type"] == "application/json"


def test_product_archive_and_activate(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    # Un producto no se elimina: se archiva, y se puede volver a activar.
    assert not hasattr(client.products, "delete")
    api.add(200, links.PRODUCT_ARCHIVED)
    product = call(client.products, "update", links.PRODUCT_ID, status="archived")
    assert (product.status, product.archived_at) == ("archived", "2026-12-24T12:00:00Z")
    assert api.last.content == b'{"status":"archived"}'
    api.add(200, links.PRODUCT)
    product = call(client.products, "update", links.PRODUCT_ID, status="active")
    assert (product.status, product.archived_at) == ("active", None)
    assert api.last.content == b'{"status":"active"}'


def test_payment_link_create_with_a_product(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    api.add(201, links.PAYMENT_LINK)
    link = call(client.payment_links, "create", **LINK_PARAMS, idempotency_key=IDEMPOTENCY_KEY)
    assert type(link) is rayacash.PaymentLink
    assert link.to_dict() == links.PAYMENT_LINK
    assert link.checkout_url == links.CHECKOUT_URL
    request = api.last
    assert (request.method, str(request.url)) == ("POST", PAYMENT_LINKS_URL)
    assert request.content == b'{"items":[{"product":"prod_8kJ2mNq4RsTuVwXyZaBcDeFg"}]}'
    assert request.headers["content-type"] == "application/json"
    assert request.headers["authorization"] == f"Bearer {TEST_KEY}"
    assert request.headers["idempotency-key"] == IDEMPOTENCY_KEY
    assert link.last_response is not None
    assert link.last_response.http_status == 201
    assert link.last_response.idempotency_key == IDEMPOTENCY_KEY


def test_payment_link_create_with_every_param(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    # En el orden de la API, no en el de los kwargs. Adentro de los ítems y de los objetos, en el
    # tuyo.
    api.add(201, links.PAYMENT_LINK_SUBSCRIPTION)
    link = call(
        client.payment_links,
        "create",
        after_payment={"type": "message", "message": "¡Bienvenido al club!"},
        collect={"email": True, "dni": True},
        max_payments=100,
        max_quantity=6,
        recurring=True,
        promotion={"buy": 3, "pay": 2, "name": "3x2"},
        open_amount=False,
        title="Club de vinos y 1 más",
        items=[{"product": "prod_4CdEfGhJkLmNpQrStUvWxYzA"}, {"product": links.PRODUCT_ID}],
    )
    assert api.last.content == (
        b'{"items":[{"product":"prod_4CdEfGhJkLmNpQrStUvWxYzA"},'
        b'{"product":"prod_8kJ2mNq4RsTuVwXyZaBcDeFg"}],'
        b'"title":"Club de vinos y 1 m\\u00e1s","open_amount":false,'
        b'"promotion":{"buy":3,"pay":2,"name":"3x2"},"recurring":true,"max_quantity":6,'
        b'"max_payments":100,"collect":{"email":true,"dni":true},'
        b'"after_payment":{"type":"message","message":"\\u00a1Bienvenido al club!"}}'
    )
    assert [item.name for item in link["items"]] == ["Club de vinos", "Club de cafés"]
    assert (link.promotion.name, link.promotion.buy, link.promotion.pay) == ("3x2", 3, 2)
    assert (link.paid_count, link.paid_amount) == (12, 372000)


def test_payment_link_create_for_an_order(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    # Un link por pedido: un ítem suelto (sin crear un producto), que se agota con el primer pago.
    api.add(201, links.PAYMENT_LINK_ORDER)
    link = call(
        client.payment_links,
        "create",
        items=[
            {
                "name": "Pedido 1042",
                "unit_price": Decimal("48500.50"),
                "description": "3 remeras y envío",
            }
        ],
        max_quantity=1,
        max_payments=1,
        collect={"email": True, "phone": True, "address": True},
        after_payment={"type": "redirect", "url": "https://tienda.example.com/pedidos/1042"},
    )
    assert api.last.content == (
        b'{"items":[{"name":"Pedido 1042","unit_price":48500.5,'
        b'"description":"3 remeras y env\\u00edo"}],"max_quantity":1,"max_payments":1,'
        b'"collect":{"email":true,"phone":true,"address":true},'
        b'"after_payment":{"type":"redirect","url":"https://tienda.example.com/pedidos/1042"}}'
    )
    assert link["items"][0].product is None
    assert (link.max_quantity, link.max_payments) == (1, 1)
    assert link.after_payment.url == "https://tienda.example.com/pedidos/1042"


def test_payment_link_create_with_an_open_amount(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    # Monto abierto: sin items. Los None no viajan; un False, sí.
    api.add(201, links.PAYMENT_LINK_OPEN_AMOUNT)
    link = call(client.payment_links, "create", title="Donación", open_amount=True, items=None)
    assert api.last.content == b'{"title":"Donaci\\u00f3n","open_amount":true}'
    assert (link.open_amount, link["items"]) == (True, [])
    api.add(201, links.PAYMENT_LINK)
    call(client.payment_links, "create", **LINK_PARAMS, recurring=False, max_payments=None)
    assert api.last.content == (
        b'{"items":[{"product":"prod_8kJ2mNq4RsTuVwXyZaBcDeFg"}],"recurring":false}'
    )


def test_payment_link_create_does_not_change_your_items(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    # También una tupla de Mapping.
    item = {"name": "Remera", "unit_price": "15000.50", "description": None}
    api.add(201, links.PAYMENT_LINK_ORDER)
    call(client.payment_links, "create", items=(MappingProxyType(item),))
    assert api.last.content == b'{"items":[{"name":"Remera","unit_price":15000.5}]}'
    assert item == {"name": "Remera", "unit_price": "15000.50", "description": None}


def test_payment_link_nested_nones_do_not_travel(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    # Como en los parámetros: un None no viaja, tampoco adentro de un ítem o de un objeto, y un ""
    # sí.
    api.add(201, links.PAYMENT_LINK)
    link = call(
        client.payment_links,
        "create",
        items=[
            {"product": links.PRODUCT_ID, "name": None, "unit_price": None, "description": None},
            {"product": None, "name": "Pedido 1042", "unit_price": 48500, "description": ""},
        ],
        promotion={"buy": 3, "pay": 2, "name": None},
        collect={"email": True, "dni": None},
        after_payment={"type": "message", "message": None, "url": None},
    )
    assert api.last.content == (
        b'{"items":[{"product":"prod_8kJ2mNq4RsTuVwXyZaBcDeFg"},'
        b'{"name":"Pedido 1042","unit_price":48500,"description":""}],'
        b'"promotion":{"buy":3,"pay":2},"collect":{"email":true},'
        b'"after_payment":{"type":"message"}}'
    )
    # Lo que devuelve la API se puede volver a mandar: sus null no viajan.
    api.add(200, links.PAYMENT_LINK_ORDER)
    call(
        client.payment_links,
        "update",
        links.ORDER_LINK_ID,
        collect=link.collect,
        after_payment=link.after_payment,
    )
    assert api.last.content == (
        b'{"collect":{"email":false,"dni":false,"dni_each":false,"phone":false,"address":false},'
        b'"after_payment":{"type":"message"}}'
    )


@pytest.mark.parametrize(
    ("kwargs", "error", "message"),
    [
        (
            {"items": {"product": links.PRODUCT_ID}},
            TypeError,
            r"^items tiene que ser una lista de dicts con product, o con name y unit_price, como ",
        ),
        ({"items": links.PRODUCT_ID}, TypeError, r"^items tiene que ser una lista de dicts"),
        (
            {"items": [links.PRODUCT_ID]},
            TypeError,
            r"^items\[0\] tiene que ser un dict con product, o con name y unit_price\.$",
        ),
        (
            {"items": [{"product": links.PRODUCT_ID}, {"product": 1042}]},
            TypeError,
            r"^items\[1\]\.product tiene que ser un str: el id de uno de tus productos "
            r"\(prod_…\), no int\.$",
        ),
        # El error más común: el Product entero en vez de su id.
        (
            {"items": [{"product": rayacash.Product.construct_from(links.PRODUCT)}]},
            TypeError,
            r"^items\[0\]\.product tiene que ser un str: .* \(prod_…\), no Product\.$",
        ),
        (
            {"promotion": "3x2"},
            TypeError,
            r'^promotion tiene que ser un dict con buy y pay, como {"buy": 3, "pay": 2}, no str\.$',
        ),
        ({"collect": ["email"]}, TypeError, r"^collect tiene que ser un dict .*, no list\.$"),
        (
            {"after_payment": "https://tienda.example.com"},
            TypeError,
            r"^after_payment tiene que ser un dict con type, .*, no str\.$",
        ),
        # Lo que el alta no recibe y los nombres de Node.js.
        ({"status": "active"}, TypeError, "status"),
        ({"metadata": {"pedido": "1042"}}, TypeError, "metadata"),
        ({"maxPayments": 1}, TypeError, "maxPayments"),
        ({"idempotency_key": ""}, ValueError, r"^idempotency_key tiene que tener"),
    ],
)
def test_payment_link_create_rejects_bad_shapes_before_sending(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    kwargs: dict[str, object],
    error: type[Exception],
    message: str,
) -> None:
    with pytest.raises(error, match=message):
        call(client.payment_links, "create", **{**LINK_PARAMS, **kwargs})
    assert api.requests == []


@pytest.mark.parametrize(
    ("method", "field", "params", "message"),
    [
        ("create", "items", {"items": []}, links.ITEMS_INVALID_MESSAGE),
        ("create", "items[0]", {"items": [{}]}, links.ITEM_INVALID_MESSAGE),
        (
            "create",
            "max_quantity",
            {**LINK_PARAMS, "max_quantity": 11},
            links.MAX_QUANTITY_INVALID_MESSAGE,
        ),
        ("update", "max_payments", {"max_payments": 0}, links.MAX_PAYMENTS_INVALID_MESSAGE),
        ("update", "status", {"status": "deleted"}, links.LINK_STATUS_INVALID_MESSAGE),
    ],
)
def test_payment_link_rules_are_left_to_the_api(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    method: str,
    field: str,
    params: dict[str, Any],
    message: str,
) -> None:
    # Ni rangos ni reglas: viajan tal cual y responde la API, con el campo en error.param.
    api.add_error(400, "PARAMETER_INVALID", message, {"field": field})
    args = (links.LINK_ID,) if method == "update" else ()
    with pytest.raises(rayacash.InvalidRequestError) as info:
        call(client.payment_links, method, *args, **params)
    assert (info.value.code, info.value.message) == ("PARAMETER_INVALID", message)
    assert info.value.param == field
    assert api.last_json() == params
    assert len(api.requests) == 1


@pytest.mark.parametrize(
    ("status", "code", "message", "data", "cls"),
    [
        (
            404,
            "PRODUCT_NOT_FOUND",
            links.ERROR_MESSAGES["PRODUCT_NOT_FOUND"],
            {"field": "items[0].product"},
            rayacash.NotFoundError,
        ),
        (
            409,
            "PRODUCT_ARCHIVED",
            links.ERROR_MESSAGES["PRODUCT_ARCHIVED"],
            {"field": "items[0].product"},
            rayacash.ConflictError,
        ),
        (
            403,
            "BUSINESS_NAME_REQUIRED",
            links.BUSINESS_NAME_REQUIRED_MESSAGE,
            links.BUSINESS_NAME_REQUIRED_DATA,
            rayacash.PermissionDeniedError,
        ),
        (
            403,
            "MERCHANT_NOT_CONFIGURED",
            links.MERCHANT_NOT_CONFIGURED_MESSAGE,
            {"missing": ["website"]},
            rayacash.PermissionDeniedError,
        ),
        (
            422,
            "LIMIT_EXCEEDED",
            links.LIMIT_MESSAGES["payment_links"],
            {"limit": "payment_links", "max": 10000},
            rayacash.UnprocessableEntityError,
        ),
        (
            503,
            "API_UNAVAILABLE",
            "La API no está disponible en este momento. Probá de nuevo más tarde.",
            None,
            rayacash.APIError,
        ),
    ],
)
def test_payment_link_create_errors_are_not_retried(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    sleeps: list[float],
    status: int,
    code: str,
    message: str,
    data: dict[str, Any] | None,
    cls: type[rayacash.RayaError],
) -> None:
    api.add_error(status, code, message, data)
    with pytest.raises(cls) as info:
        call(client.payment_links, "create", **LINK_PARAMS, idempotency_key="link-1")
    assert type(info.value) is cls  # un 409 de estos no es un IdempotencyError
    assert (info.value.code, info.value.message, info.value.data) == (code, message, data)
    if isinstance(info.value, rayacash.InvalidRequestError):
        assert info.value.param == "items[0].product"
    assert info.value.idempotency_key == "link-1"
    assert len(api.requests) == 1
    assert sleeps == []


def test_payment_link_create_retries_with_the_same_key(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, sleeps: list[float]
) -> None:
    api.add_error(503, "TEMPORARILY_UNAVAILABLE", headers={"Retry-After": "5"})
    api.fail_with(httpx.ConnectError("cortado"))
    api.add(201, links.PAYMENT_LINK)
    link = call(client.payment_links, "create", **LINK_PARAMS)
    assert link.id == links.LINK_ID
    keys = [request.headers["idempotency-key"] for request in api.requests]
    assert len(keys) == 3
    assert len(set(keys)) == 1
    assert len({request.content for request in api.requests}) == 1
    assert sleeps == [5.0, 1.0]


def test_payment_link_retrieve(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add(200, links.PAYMENT_LINK)
    link = call(client.payment_links, "retrieve", links.LINK_ID)
    assert type(link) is rayacash.PaymentLink
    assert link.to_dict() == links.PAYMENT_LINK
    request = api.last
    assert (request.method, str(request.url)) == ("GET", PAYMENT_LINK_URL)
    assert request.content == b""
    assert "content-type" not in request.headers
    assert "idempotency-key" not in request.headers
    assert request.headers["authorization"] == f"Bearer {TEST_KEY}"


def test_payment_link_list(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add(200, links.PAYMENT_LINK_LIST)
    page = call(client.payment_links, "list", cursor="c1", limit=10, status="inactive")
    assert type(page) is rayacash.ListObject
    assert [type(link) for link in page] == [rayacash.PaymentLink] * 2
    # Del más nuevo al más viejo.
    assert [link.id for link in page] == [links.ORDER_LINK_ID, links.LINK_ID]
    request = api.last
    assert (request.method, request.url.path) == ("GET", "/v1/payment_links")
    assert request.url.query == b"status=inactive&limit=10&cursor=c1"
    assert request.content == b""
    assert "idempotency-key" not in request.headers
    api.add(200, links.PAYMENT_LINK_LIST)
    call(client.payment_links, "list")
    assert str(api.last.url) == PAYMENT_LINKS_URL


@pytest.mark.parametrize(
    ("kwargs", "error", "message"),
    [
        ({"status": True}, TypeError, "^status no puede ser un bool"),
        ({"status": ["active", "inactive"]}, TypeError, "^status no acepta un list"),
        ({"limit": 1.5}, TypeError, "^limit no acepta un float"),
        ({"title": "Remera"}, TypeError, "title"),
        ({"created_gte": "2026-12-01T00:00:00-03:00"}, TypeError, "created_gte"),
    ],
)
def test_product_and_link_lists_reject_bad_filters_before_sending(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    kwargs: dict[str, object],
    error: type[Exception],
    message: str,
) -> None:
    with pytest.raises(error, match=message):
        call(client.products, "list", **kwargs)
    with pytest.raises(error, match=message):
        call(client.payment_links, "list", **kwargs)
    with pytest.raises(error, match=message):
        call(client.payment_links, "list_payments", links.LINK_ID, **kwargs)
    assert api.requests == []


def test_payment_link_update_sends_only_what_changes(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    api.add(200, {**links.PAYMENT_LINK, "title": "Remera negra lisa"})
    link = call(client.payment_links, "update", links.LINK_ID, title="Remera negra lisa")
    assert type(link) is rayacash.PaymentLink
    assert link.title == "Remera negra lisa"
    request = api.last
    assert (request.method, str(request.url)) == ("POST", PAYMENT_LINK_URL)
    assert request.content == b'{"title":"Remera negra lisa"}'
    assert request.headers["content-type"] == "application/json"
    assert uuid.UUID(request.headers["idempotency-key"]).version == 4


def test_payment_link_update_sends_the_body_in_the_order_of_the_api(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    api.add(200, links.PAYMENT_LINK)
    call(
        client.payment_links,
        "update",
        links.LINK_ID,
        idempotency_key="cambio-1",
        status="active",
        after_payment={"type": "redirect", "url": "https://tienda.example.com/gracias"},
        collect={"phone": True},
        max_payments=50,
        max_quantity=2,
        title="Remera negra",
    )
    assert api.last.content == (
        b'{"title":"Remera negra","max_quantity":2,"max_payments":50,"collect":{"phone":true},'
        b'"after_payment":{"type":"redirect","url":"https://tienda.example.com/gracias"},'
        b'"status":"active"}'
    )
    assert api.last.headers["idempotency-key"] == "cambio-1"


def test_payment_link_update_clears_max_payments_with_an_empty_string(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    # "" viaja: saca el tope. None no viaja: queda como está.
    api.add(200, links.PAYMENT_LINK)
    link = call(client.payment_links, "update", links.LINK_ID, max_payments="")
    assert api.last.content == b'{"max_payments":""}'
    assert link.max_payments is None
    api.add(200, links.PAYMENT_LINK)
    call(
        client.payment_links,
        "update",
        links.LINK_ID,
        title=None,
        max_quantity=None,
        max_payments=None,
        collect=None,
        after_payment=None,
        status=None,
    )
    assert api.last.content == b"{}"
    assert api.last.headers["content-type"] == "application/json"


@pytest.mark.parametrize(
    ("kwargs", "error", "message"),
    [
        ({"collect": "email"}, TypeError, r"^collect tiene que ser un dict .*, no str\.$"),
        ({"after_payment": []}, TypeError, r"^after_payment tiene que ser un dict .*, no list\.$"),
        # Estos no se cambian: para eso, un link nuevo.
        ({"items": [{"product": links.PRODUCT_ID}]}, TypeError, "items"),
        ({"promotion": {"buy": 2, "pay": 1}}, TypeError, "promotion"),
        ({"recurring": True}, TypeError, "recurring"),
        ({"open_amount": True}, TypeError, "open_amount"),
        ({"idempotency_key": "con espacios"}, ValueError, r"^idempotency_key tiene que tener"),
    ],
)
def test_payment_link_update_rejects_bad_shapes_before_sending(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    kwargs: dict[str, object],
    error: type[Exception],
    message: str,
) -> None:
    with pytest.raises(error, match=message):
        call(client.payment_links, "update", links.LINK_ID, **kwargs)
    assert api.requests == []


def test_payment_link_delete(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add(200, links.PAYMENT_LINK_INACTIVE)
    link = call(client.payment_links, "delete", links.LINK_ID)
    assert type(link) is rayacash.PaymentLink
    assert link.to_dict() == links.PAYMENT_LINK_INACTIVE
    assert (link.status, link.deactivated_at) == ("inactive", "2026-12-24T12:00:00Z")
    request = api.last
    # El único DELETE: sin body y, como un GET, sin Idempotency-Key.
    assert (request.method, str(request.url)) == ("DELETE", PAYMENT_LINK_URL)
    assert request.content == b""
    for header in ("content-type", "content-length", "transfer-encoding", "idempotency-key"):
        assert header not in request.headers
    assert request.headers["authorization"] == f"Bearer {TEST_KEY}"
    assert request.headers["accept"] == "application/json"
    assert link.last_response is not None
    assert link.last_response.idempotency_key is None


def test_payment_link_delete_twice_and_activate_again(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    # Eliminar uno que ya estaba inactivo lo devuelve igual. Se vuelve a activar con la misma URL.
    deleted = []
    for _ in range(2):
        api.add(200, links.PAYMENT_LINK_INACTIVE)
        deleted.append(call(client.payment_links, "delete", links.LINK_ID))
    assert deleted[0].to_dict() == deleted[1].to_dict()
    api.add(200, links.PAYMENT_LINK)
    link = call(client.payment_links, "update", links.LINK_ID, status="active")
    assert api.last.content == b'{"status":"active"}'
    assert (link.status, link.deactivated_at) == ("active", None)
    assert link.checkout_url == deleted[0].checkout_url
    assert [request.method for request in api.requests] == ["DELETE", "DELETE", "POST"]


def test_payment_link_delete_takes_only_the_id(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    service: Any = client.payment_links  # llamadas que el type checker ya rechaza
    with pytest.raises(TypeError, match="idempotency_key"):
        call(service, "delete", links.LINK_ID, idempotency_key="k")
    with pytest.raises(TypeError, match="reason"):
        call(service, "delete", links.LINK_ID, reason="cierre")
    with pytest.raises(TypeError, match=r"idempotency_key"):
        call(service, "delete", links.LINK_ID, options={"idempotency_key": "k"})
    assert api.requests == []


def test_payment_link_payments(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add(200, links.LINK_PAYMENT_LIST)
    page = call(
        client.payment_links,
        "list_payments",
        links.LINK_ID,
        cursor="c1",
        limit=10,
        status="succeeded",
    )
    assert type(page) is rayacash.ListObject
    # El Payment de siempre, con el link, el ítem y las unidades en metadata.
    assert [type(payment) for payment in page] == [rayacash.Payment] * 2
    assert page.data[1].to_dict() == links.LINK_PAYMENT_SUCCEEDED
    assert page.data[1].metadata == {
        "payment_link": links.LINK_ID,
        "item": links.LINK_ITEM_ID,
        "quantity": 1,
    }
    request = api.last
    assert (request.method, request.url.path) == (
        "GET",
        f"/v1/payment_links/{links.LINK_ID}/payments",
    )
    assert request.url.query == b"status=succeeded&limit=10&cursor=c1"
    assert request.content == b""
    assert "idempotency-key" not in request.headers
    api.add(200, links.LINK_PAYMENT_LIST)
    call(client.payment_links, "list_payments", links.LINK_ID)
    assert str(api.last.url) == f"{PAYMENT_LINK_URL}/payments"


def test_a_payment_of_a_link_is_refunded_with_the_same_client(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    api.add(200, links.LINK_PAYMENT_LIST)
    payment = call(client.payment_links, "list_payments", links.LINK_ID).data[1]
    api.add(200, PAYMENT_REFUNDED)
    refunded = call(payment, "refund", idempotency_key="r-1")
    assert refunded.status == "refunded"
    assert str(api.last.url) == f"https://api.raya.cash/v1/payments/{PAYMENT_ID}/refund"
    assert api.last.headers["authorization"] == f"Bearer {TEST_KEY}"


# Cada método que lleva un id: de un producto o de un link.
LINK_ID_METHODS = [
    ("products", "retrieve", "product_id"),
    ("products", "update", "product_id"),
    ("payment_links", "retrieve", "payment_link_id"),
    ("payment_links", "update", "payment_link_id"),
    ("payment_links", "delete", "payment_link_id"),
    ("payment_links", "list_payments", "payment_link_id"),
]


@pytest.mark.parametrize(("service", "method", "name"), LINK_ID_METHODS)
def test_product_and_link_ids_fail_before_sending(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    service: str,
    method: str,
    name: str,
) -> None:
    owner: Any = getattr(client, service)
    for value in ("", "   "):
        with pytest.raises(ValueError, match=rf"^{name} no puede estar vacío\.$"):
            call(owner, method, value)
    # Con "." o "..", un DELETE iría a la lista.
    for value in (".", ".."):
        with pytest.raises(ValueError, match=rf'^{name} no puede ser "\." ni "\.\."\.$'):
            call(owner, method, value)
    with pytest.raises(TypeError, match=rf"^{name} tiene que ser un str, no int\.$"):
        call(owner, method, 1042)
    link = rayacash.PaymentLink.construct_from(links.PAYMENT_LINK)
    with pytest.raises(TypeError, match=rf"^{name} tiene que ser un str, no PaymentLink\.$"):
        call(owner, method, link)
    assert api.requests == []


@pytest.mark.parametrize(("service", "method", "name"), LINK_ID_METHODS)
def test_product_and_link_not_found(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    service: str,
    method: str,
    name: str,
) -> None:
    # Ajeno, inexistente o mal formado: el mismo 404, sin data. El id viaja codificado.
    code = "PRODUCT_NOT_FOUND" if service == "products" else "PAYMENT_LINK_NOT_FOUND"
    api.add_error(404, code, links.ERROR_MESSAGES[code])
    with pytest.raises(rayacash.NotFoundError) as info:
        call(getattr(client, service), method, "../balance")
    assert type(info.value) is rayacash.NotFoundError
    assert (info.value.code, info.value.message) == (code, links.ERROR_MESSAGES[code])
    assert (info.value.data, info.value.param) == (None, None)
    suffix = b"/payments" if method == "list_payments" else b""
    assert api.last.url.raw_path == f"/v1/{service}/..%2Fbalance".encode() + suffix
    assert len(api.requests) == 1


def test_products_need_a_business(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, sleeps: list[float]
) -> None:
    # Sin negocio no hay dónde guardarlo: qué falta, en data.missing.
    api.add_error(
        403,
        "MERCHANT_NOT_CONFIGURED",
        links.MERCHANT_NOT_CONFIGURED_MESSAGE,
        links.MERCHANT_NOT_CONFIGURED_DATA,
    )
    with pytest.raises(rayacash.PermissionDeniedError) as info:
        call(client.products, "create", **PRODUCT_PARAMS)
    assert info.value.code == "MERCHANT_NOT_CONFIGURED"
    assert info.value.message == links.MERCHANT_NOT_CONFIGURED_MESSAGE
    assert info.value.data == links.MERCHANT_NOT_CONFIGURED_DATA
    assert len(api.requests) == 1
    assert sleeps == []


@pytest.mark.parametrize("limit", ["products", "product_images"])
def test_product_limits(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, sleeps: list[float], limit: str
) -> None:
    # Cuál es y cuánto vale, en data: no se arregla reintentando.
    data = {"limit": limit, "max": 500}
    api.add_error(422, "LIMIT_EXCEEDED", links.LIMIT_MESSAGES[limit], data)
    with pytest.raises(rayacash.UnprocessableEntityError) as info:
        call(client.products, "create", **PRODUCT_PARAMS)
    assert info.value.code == "LIMIT_EXCEEDED"
    assert info.value.message == links.LIMIT_MESSAGES[limit]
    assert info.value.data == data
    assert len(api.requests) == 1
    assert sleeps == []


def test_product_and_link_gets_take_no_idempotency_key(
    client: rayacash.RayaClient, api: MockAPI
) -> None:
    products: Any = client.products  # llamadas que el type checker ya rechaza
    payment_links: Any = client.payment_links
    for service, args in ((products, (links.PRODUCT_ID,)), (payment_links, (links.LINK_ID,))):
        with pytest.raises(TypeError, match="idempotency_key"):
            service.retrieve(*args, idempotency_key="k")
        with pytest.raises(TypeError, match="idempotency_key"):
            service.list(idempotency_key="k")
    with pytest.raises(TypeError, match="idempotency_key"):
        payment_links.list_payments(links.LINK_ID, idempotency_key="k")
    assert api.requests == []


def test_product_and_link_each_post_without_a_key_gets_its_own(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    api.add(201, links.PRODUCT)
    call(client.products, "create", **PRODUCT_PARAMS)
    api.add(200, links.PRODUCT)
    call(client.products, "update", links.PRODUCT_ID, name="Remera")
    api.add(201, links.PAYMENT_LINK)
    call(client.payment_links, "create", **LINK_PARAMS)
    api.add(200, links.PAYMENT_LINK)
    call(client.payment_links, "update", links.LINK_ID, title="Remera")
    keys = [request.headers["idempotency-key"] for request in api.requests]
    assert len(set(keys)) == 4
    assert all(uuid.UUID(key).version == 4 for key in keys)


def test_payment_link_options_per_call(
    client: rayacash.RayaClient, api: MockAPI, sleeps: list[float]
) -> None:
    api.add_error(503, "TEMPORARILY_UNAVAILABLE", headers={"Retry-After": "5"})
    with pytest.raises(rayacash.APIError) as info:
        client.payment_links.delete(
            links.LINK_ID, options={"api_key": OTHER_KEY, "timeout": 10, "max_network_retries": 0}
        )
    assert info.value.code == "TEMPORARILY_UNAVAILABLE"
    assert api.last.headers["authorization"] == f"Bearer {OTHER_KEY}"
    assert api.last.extensions["timeout"]["read"] == 10.0
    assert len(api.requests) == 1
    assert sleeps == []


def test_products_and_payment_links_are_not_in_the_sandbox(
    api: MockAPI, call: Caller, sleeps: list[float]
) -> None:
    client = api.client(SANDBOX_KEY)
    for service, method, args, kwargs in (
        (client.products, "create", (), PRODUCT_PARAMS),
        (client.products, "retrieve", (links.PRODUCT_ID,), {}),
        (client.products, "list", (), {}),
        (client.products, "update", (links.PRODUCT_ID,), {"name": "Remera"}),
        (client.payment_links, "create", (), LINK_PARAMS),
        (client.payment_links, "retrieve", (links.LINK_ID,), {}),
        (client.payment_links, "list", (), {}),
        (client.payment_links, "update", (links.LINK_ID,), {"title": "Remera"}),
        (client.payment_links, "delete", (links.LINK_ID,), {}),
        (client.payment_links, "list_payments", (links.LINK_ID,), {}),
    ):
        api.add_error(403, "SANDBOX_NOT_SUPPORTED")
        with pytest.raises(rayacash.PermissionDeniedError) as info:
            call(service, method, *args, **kwargs)
        assert info.value.code == "SANDBOX_NOT_SUPPORTED"
        assert api.last.headers["authorization"] == f"Bearer {SANDBOX_KEY}"
    assert len(api.requests) == 10
    assert sleeps == []


# --- Cuentas dedicadas: dedicated_accounts.create, retrieve y close, con la clave secreta -------

DEDICATED_ACCOUNTS_URL = "https://api.raya.cash/v1/dedicated_accounts"
DEDICATED_ACCOUNT_URL = f"{DEDICATED_ACCOUNTS_URL}/{dedicated.CVU}"
DEDICATED_CREATE_PARAMS: dict[str, Any] = {
    "amount": 45000,
    "description": "Cuenta del cliente 8812",
    "external_reference": "cliente-8812",
    "metadata": {"cliente_id": "8812"},
}
IDEMPOTENCY_KEY_REUSED_MESSAGE = (
    "Ya usaste esta Idempotency-Key con otros datos. Usá una clave nueva para cada operación."
)


def test_dedicated_accounts_hang_from_the_client(client: rayacash.RayaClient) -> None:
    # client.dedicated_accounts, no client.payments: lo que llega a una cuenta dedicada no es un
    # pago (no aparece en /v1/payments ni emite payment.*). Sin listar, actualizar, reabrir ni
    # reembolsar: los webhooks son el registro de lo que aceptamos y devolvemos.
    assert type(client.dedicated_accounts) is DedicatedAccountService
    assert not hasattr(client.payments, "dedicated_accounts")
    for method in ("list", "list_async", "update", "reopen", "refund"):
        assert not hasattr(client.dedicated_accounts, method), method


def test_dedicated_account_create(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add(201, dedicated.ACCOUNT_ACTIVE)
    account = call(
        client.dedicated_accounts,
        "create",
        idempotency_key=dedicated.CREATE_KEY,
        metadata={"cliente_id": "8812"},
        external_reference="cliente-8812",
        description="Cuenta del cliente 8812",
        amount=45000,
    )
    assert type(account) is rayacash.DedicatedAccount
    assert account.object == "dedicated_account"
    assert (account.cvu, account.alias, account.holder_name) == (
        dedicated.CVU,
        dedicated.ALIAS,
        dedicated.HOLDER_NAME,
    )
    assert (account.status, account.amount, account.currency) == ("active", 45000, "ARS")
    assert account.single_use is False  # sin single_use, recibe hasta que se cierra
    assert account.metadata == {"cliente_id": "8812"}
    assert (account.closed_at, account.closed_by) == (None, None)
    assert account.to_dict() == dedicated.ACCOUNT_ACTIVE
    request = api.last
    assert (request.method, str(request.url)) == ("POST", DEDICATED_ACCOUNTS_URL)
    # El body va en el orden de la API (amount, description, external_reference y metadata), no en
    # el de los kwargs. single_use no viaja: no lo pasaste.
    assert request.content == (
        b'{"amount":45000,"description":"Cuenta del cliente 8812",'
        b'"external_reference":"cliente-8812","metadata":{"cliente_id":"8812"}}'
    )
    assert list(api.last_json().items()) == list(dedicated.CREATE_BODY.items())
    assert request.headers["content-type"] == "application/json"
    assert request.headers["authorization"] == f"Bearer {TEST_KEY}"
    assert request.headers["idempotency-key"] == dedicated.CREATE_KEY
    assert account.last_response is not None
    assert account.last_response.http_status == 201
    assert account.last_response.idempotency_key == dedicated.CREATE_KEY


def test_dedicated_account_create_sends_the_body_in_the_order_of_the_api(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    # Con todo: en el orden de la API (alias, amount, single_use, description, external_reference
    # y metadata), no en el de los kwargs. El alias viaja tal como lo pasaste (la API lo pasa a
    # minúsculas) y single_use, como un booleano de JSON.
    api.add(201, {**dedicated.ACCOUNT_ACTIVE, "alias": "cliente.8812", "single_use": True})
    account = call(
        client.dedicated_accounts,
        "create",
        metadata={"cliente_id": "8812"},
        external_reference="cliente-8812",
        description="Cuenta del cliente 8812",
        single_use=True,
        amount=Decimal("45000.50"),
        alias="Cliente.8812",
    )
    assert (account.alias, account.single_use) == ("cliente.8812", True)
    assert list(api.last_json()) == [
        "alias",
        "amount",
        "single_use",
        "description",
        "external_reference",
        "metadata",
    ]
    assert api.last.content.startswith(
        b'{"alias":"Cliente.8812","amount":45000.5,"single_use":true,"description":'
    )


def test_dedicated_account_create_without_params_sends_an_empty_object(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    # Todo es opcional: sin nada (o todo en None), el body es {} (nunca sin body), la cuenta acepta
    # cualquier monto y el alias lo generamos nosotros (si no lo pudimos registrar, None).
    api.add(201, dedicated.ACCOUNT_ANY_AMOUNT)
    account = call(client.dedicated_accounts, "create")
    assert (account.amount, account.alias, account.metadata) == (None, None, {})
    assert account.single_use is False
    assert api.last.content == b"{}"
    assert api.last.headers["content-type"] == "application/json"
    assert uuid.UUID(api.last.headers["idempotency-key"]).version == 4
    api.add(201, dedicated.ACCOUNT_ANY_AMOUNT)
    call(
        client.dedicated_accounts,
        "create",
        alias=None,
        amount=None,
        single_use=None,
        description=None,
        external_reference=None,
        metadata=None,
    )
    assert api.last.content == b"{}"
    assert len(api.requests) == 2


def test_dedicated_account_create_single_use(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    # single_use=True: la cuenta acepta una sola transferencia (con la primera que aceptamos, la
    # cerramos sola). Viaja entre amount y description, como true, y la cuenta vuelve active.
    api.add(201, dedicated.ACCOUNT_SINGLE_USE_ACTIVE)
    account = call(
        client.dedicated_accounts,
        "create",
        idempotency_key=dedicated.CREATE_KEY,
        metadata={"cliente_id": "9031"},
        external_reference="cliente-9031",
        description="Pago único del cliente 9031",
        single_use=True,
        amount=45000,
    )
    assert type(account) is rayacash.DedicatedAccount
    assert account.single_use is True
    assert (account.status, account.closed_at, account.closed_by) == ("active", None, None)
    assert account.to_dict() == dedicated.ACCOUNT_SINGLE_USE_ACTIVE
    assert api.last.content == (
        b'{"amount":45000,"single_use":true,"description":"Pago \\u00fanico del cliente 9031",'
        b'"external_reference":"cliente-9031","metadata":{"cliente_id":"9031"}}'
    )
    assert list(api.last_json().items()) == list(dedicated.CREATE_BODY_SINGLE_USE.items())
    assert api.last.headers["idempotency-key"] == dedicated.CREATE_KEY


@pytest.mark.parametrize(
    ("kwargs", "body"),
    [
        # False viaja tal cual, como lo pasaste (para la API es lo mismo que no mandarlo).
        ({"single_use": False}, b'{"single_use":false}'),
        ({"amount": 45000, "single_use": False}, b'{"amount":45000,"single_use":false}'),
        ({"single_use": True}, b'{"single_use":true}'),
        # None, como no pasarlo: no viaja.
        ({"amount": 45000, "single_use": None}, b'{"amount":45000}'),
        ({"single_use": None}, b"{}"),
    ],
)
def test_dedicated_account_single_use_travels_only_if_you_pass_it(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    kwargs: dict[str, Any],
    body: bytes,
) -> None:
    api.add(201, dedicated.ACCOUNT_ACTIVE)
    call(client.dedicated_accounts, "create", **kwargs)
    assert api.last.content == body
    assert len(api.requests) == 1


def test_dedicated_account_create_without_a_key_gets_one_per_call(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    # Como payments.create: sin idempotency_key, un UUID v4 por llamada (dos altas iguales son dos
    # cuentas), el mismo en cada reintento de esa llamada.
    for _ in range(2):
        api.add(201, dedicated.ACCOUNT_ACTIVE)
        call(client.dedicated_accounts, "create", **DEDICATED_CREATE_PARAMS)
    keys = [request.headers["idempotency-key"] for request in api.requests]
    assert len(set(keys)) == 2
    assert all(uuid.UUID(key).version == 4 for key in keys)


@pytest.mark.parametrize(
    ("amount", "expected"),
    [
        (45000, b"45000"),
        (45000.5, b"45000.5"),
        (Decimal("45000.50"), b"45000.5"),
        ("45000.50", b"45000.5"),
    ],
)
def test_dedicated_account_amount_forms(
    client: rayacash.RayaClient, api: MockAPI, amount: rayacash.Amount, expected: bytes
) -> None:
    api.add(201, dedicated.ACCOUNT_ACTIVE)
    client.dedicated_accounts.create(amount=amount)
    assert api.last.content == b'{"amount":' + expected + b"}"


@pytest.mark.parametrize(
    ("kwargs", "error", "message"),
    [
        # metadata es un dict: una lista o un texto nunca pueden andar.
        (
            {"metadata": [("cliente_id", "8812")]},
            TypeError,
            r"^metadata tiene que ser un dict de str a str, como \{",
        ),
        ({"metadata": "cliente_id=8812"}, TypeError, r"^metadata tiene que ser un dict"),
        # amount, si viene, como el de un pago: nunca un bool ni algo que no es un número.
        ({"amount": True}, TypeError, r"^amount no puede ser un bool"),
        ({"amount": "45.000,50"}, ValueError, r"^amount '45\.000,50' no es un número"),
        ({"amount": float("nan")}, ValueError, r"^amount tiene que ser un número finito"),
        ({"amount": [45000]}, TypeError, r"^amount tiene que ser un número en pesos"),
        # En el orden de la API: amount antes que metadata.
        ({"amount": True, "metadata": []}, TypeError, r"^amount no puede ser un bool"),
        # Lo que el alta no recibe: el CVU, el estado y el titular los pone la API.
        ({"cvu": dedicated.CVU}, TypeError, "cvu"),
        ({"status": "active"}, TypeError, "status"),
        ({"holder_name": "OTRO"}, TypeError, "holder_name"),
        ({"merchant": merchants.MERCHANT_ID}, TypeError, "merchant"),
        # Los nombres de Node.js no son de Python.
        ({"externalReference": "cliente-8812"}, TypeError, "externalReference"),
        ({"singleUse": True}, TypeError, "singleUse"),
        ({"idempotencyKey": "k"}, TypeError, "idempotencyKey"),
        ({"idempotency_key": "con espacios"}, ValueError, r"^idempotency_key tiene que tener"),
    ],
)
def test_dedicated_account_create_rejects_bad_shapes_before_sending(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    kwargs: dict[str, object],
    error: type[Exception],
    message: str,
) -> None:
    with pytest.raises(error, match=message):
        call(client.dedicated_accounts, "create", **{**DEDICATED_CREATE_PARAMS, **kwargs})
    assert api.requests == []


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        # El alias: de 6 a 20 caracteres, letras sin tildes ni ñ, números, punto o guion, y que
        # empiece y termine con una letra o un número. Lo valida la API, con el campo en
        # data.field: el SDK no repite la regla (tampoco el tipo).
        ("alias", "corto", dedicated.ALIAS_INVALID_MESSAGE),
        ("alias", "cliente_8812", dedicated.ALIAS_INVALID_MESSAGE),
        ("alias", "pequeño.cliente", dedicated.ALIAS_INVALID_MESSAGE),
        ("alias", ".cliente.8812", dedicated.ALIAS_INVALID_MESSAGE),
        ("alias", 88120001, dedicated.ALIAS_INVALID_MESSAGE),
        # El rango y los decimales del monto, como en un pago.
        ("amount", 0, dedicated.AMOUNT_INVALID_MESSAGE),
        ("amount", Decimal("100000000"), dedicated.AMOUNT_INVALID_MESSAGE),
        ("amount", "45000.505", dedicated.AMOUNT_INVALID_MESSAGE),
        ("description", "x" * 256, dedicated.DESCRIPTION_INVALID_MESSAGE),
        ("external_reference", "cliente\n8812", dedicated.EXTERNAL_REFERENCE_INVALID_MESSAGE),
        ("metadata", {f"k{i}": "v" for i in range(21)}, dedicated.METADATA_INVALID_MESSAGE),
    ],
)
def test_dedicated_account_create_leaves_the_rest_to_the_api(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    field: str,
    value: object,
    message: str,
) -> None:
    api.add_error(400, "PARAMETER_INVALID", message, {"field": field})
    with pytest.raises(rayacash.InvalidRequestError) as info:
        call(client.dedicated_accounts, "create", **{field: value})
    assert type(info.value) is rayacash.InvalidRequestError
    assert info.value.code == "PARAMETER_INVALID"
    assert info.value.message == message
    assert info.value.param == field
    assert list(api.last_json()) == [field]  # viajó, solo
    assert len(api.requests) == 1  # los 4xx no se reintentan


@pytest.mark.parametrize(
    ("value", "sent"),
    [
        ("true", b'{"single_use":"true"}'),
        ("si", b'{"single_use":"si"}'),
        (1, b'{"single_use":1}'),
        (0, b'{"single_use":0}'),
    ],
)
def test_dedicated_account_single_use_that_is_not_a_bool_is_answered_by_the_api(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    value: object,
    sent: bytes,
) -> None:
    # Solo true o false. Lo demás viaja tal cual (el SDK no lo convierte: 1 no es True ni 0 es
    # False) y la API responde 400 PARAMETER_INVALID, con data.field en single_use. El type
    # checker ya lo rechaza.
    api.add_error(
        400, "PARAMETER_INVALID", dedicated.SINGLE_USE_INVALID_MESSAGE, {"field": "single_use"}
    )
    with pytest.raises(rayacash.InvalidRequestError) as info:
        call(client.dedicated_accounts, "create", single_use=value)
    assert info.value.code == "PARAMETER_INVALID"
    assert info.value.param == "single_use"
    assert info.value.message == "single_use tiene que ser true o false."
    assert api.last.content == sent
    assert len(api.requests) == 1


def test_dedicated_account_create_with_an_alias_that_is_not_available(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, sleeps: list[float]
) -> None:
    # En uso o no disponible (el mismo 422 y el mismo mensaje): la cuenta no se crea y no se
    # reintenta. Con la misma clave, la API lo vuelve a responder: hay que probar con otro alias.
    message = dedicated.ERROR_MESSAGES["ALIAS_UNAVAILABLE"]
    api.add_error(422, "ALIAS_UNAVAILABLE", message, {"field": "alias"})
    with pytest.raises(rayacash.UnprocessableEntityError) as info:
        call(client.dedicated_accounts, "create", alias="cliente.8812", idempotency_key="cuenta-1")
    assert type(info.value) is rayacash.UnprocessableEntityError
    assert info.value.code == "ALIAS_UNAVAILABLE"
    assert info.value.http_status == 422
    assert info.value.message == "Ese alias no está disponible. Probá con otro."
    assert info.value.data == {"field": "alias"}
    assert info.value.idempotency_key == "cuenta-1"
    assert api.last_json() == {"alias": "cliente.8812"}
    assert len(api.requests) == 1
    assert sleeps == []


def test_dedicated_account_create_is_not_retried_when_the_cvu_could_not_be_created(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, sleeps: list[float]
) -> None:
    # No pudimos dar de alta el CVU: 503 con Retry-After: 120, más de 60 s, así que el SDK no
    # reintenta solo. No se creó nada: el error trae retry_after y la clave, para más tarde.
    api.add_error(503, "BANK_UNAVAILABLE", BANK_UNAVAILABLE_MESSAGE, headers={"Retry-After": "120"})
    with pytest.raises(rayacash.APIError) as info:
        call(
            client.dedicated_accounts,
            "create",
            **DEDICATED_CREATE_PARAMS,
            idempotency_key=dedicated.CREATE_KEY,
        )
    assert type(info.value) is rayacash.APIError
    assert info.value.code == "BANK_UNAVAILABLE"
    assert info.value.retry_after == 120
    assert info.value.idempotency_key == dedicated.CREATE_KEY
    assert len(api.requests) == 1
    assert sleeps == []


def test_dedicated_account_create_daily_limit_with_a_long_retry_after_is_not_retried(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, sleeps: list[float]
) -> None:
    # El tope por día (suma cada alta que intentás, también las que no se crearon): 429 con
    # data.limit y un Retry-After largo (más de 60 s): el SDK no espera, levanta el error con
    # retry_after.
    api.add_error(
        429,
        "RATE_LIMITED",
        "Hiciste demasiadas requests. Esperá unos segundos y probá de nuevo.",
        {"limit": "daily"},
        headers={"Retry-After": "41000"},
    )
    with pytest.raises(rayacash.RateLimitError) as info:
        call(client.dedicated_accounts, "create", **DEDICATED_CREATE_PARAMS)
    assert info.value.retry_after == 41000
    assert info.value.data == {"limit": "daily"}
    assert len(api.requests) == 1
    assert sleeps == []


def test_dedicated_account_create_daily_limit_with_a_short_retry_after_is_retried_with_the_same_key(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, sleeps: list[float]
) -> None:
    # Como cualquier 429: con un Retry-After de 60 s o menos, el SDK espera y vuelve a mandar el
    # alta con la misma clave y el mismo body (el 429 no creó nada).
    api.add_error(
        429,
        "RATE_LIMITED",
        "Hiciste demasiadas requests. Esperá unos segundos y probá de nuevo.",
        {"limit": "daily"},
        headers={"Retry-After": "1"},
    )
    api.add(201, dedicated.ACCOUNT_ACTIVE)
    account = call(client.dedicated_accounts, "create", **DEDICATED_CREATE_PARAMS)
    assert type(account) is rayacash.DedicatedAccount
    keys = [request.headers["idempotency-key"] for request in api.requests]
    assert len(keys) == 2
    assert len(set(keys)) == 1
    assert uuid.UUID(keys[0]).version == 4
    assert len({request.content for request in api.requests}) == 1
    assert sleeps == [1.0]
    assert account.last_response is not None
    assert account.last_response.idempotency_key == keys[0]


def test_dedicated_account_create_retries_with_the_same_key(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, sleeps: list[float]
) -> None:
    # Varias altas a la vez pueden dar 503 TEMPORARILY_UNAVAILABLE (Retry-After: 5). Eso y un corte
    # se reintentan, siempre con la misma Idempotency-Key y el mismo body: nunca son dos cuentas.
    api.add_error(503, "TEMPORARILY_UNAVAILABLE", headers={"Retry-After": "5"})
    api.fail_with(httpx.ConnectError("cortado"))
    api.add(201, dedicated.ACCOUNT_ACTIVE)
    account = call(client.dedicated_accounts, "create", **DEDICATED_CREATE_PARAMS)
    assert account.cvu == dedicated.CVU
    keys = [request.headers["idempotency-key"] for request in api.requests]
    assert len(keys) == 3
    assert len(set(keys)) == 1
    assert len({request.content for request in api.requests}) == 1
    assert sleeps == [5.0, 1.0]


@pytest.mark.parametrize(
    ("status", "code", "message", "data", "cls"),
    [
        # Fuera de las cuentas habilitadas.
        (403, "API_NOT_ENABLED", API_NOT_ENABLED_MESSAGE, None, rayacash.PermissionDeniedError),
        (
            403,
            "MERCHANT_NOT_CONFIGURED",
            "Para crear pagos, primero configurá tu negocio en Configuración › Negocio.",
            None,
            rayacash.PermissionDeniedError,
        ),
        # La misma clave con otros datos (o la de un cierre): es otra operación y lleva otra clave.
        (
            409,
            "IDEMPOTENCY_KEY_REUSED",
            IDEMPOTENCY_KEY_REUSED_MESSAGE,
            None,
            rayacash.IdempotencyError,
        ),
        # Las cuentas dedicadas apagadas o pausadas: no es un corte y no se reintenta.
        (
            503,
            "API_UNAVAILABLE",
            "La API no está disponible en este momento. Probá de nuevo más tarde.",
            None,
            rayacash.APIError,
        ),
    ],
)
def test_dedicated_account_create_errors_are_not_retried(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    sleeps: list[float],
    status: int,
    code: str,
    message: str,
    data: dict[str, Any] | None,
    cls: type[rayacash.RayaError],
) -> None:
    api.add_error(status, code, message, data)
    with pytest.raises(cls) as info:
        call(
            client.dedicated_accounts,
            "create",
            **DEDICATED_CREATE_PARAMS,
            idempotency_key="cuenta-2",
        )
    assert type(info.value) is cls
    assert info.value.code == code
    assert info.value.message == message
    assert info.value.data == data
    assert info.value.idempotency_key == "cuenta-2"
    assert len(api.requests) == 1
    assert sleeps == []


@pytest.mark.parametrize(
    ("failure", "cls", "code"),
    [
        ({"status": 500, "code": "INTERNAL_ERROR"}, rayacash.APIError, "INTERNAL_ERROR"),
        # Un 5xx del borde, sin nuestro formato: el SDK lo levanta como INTERNAL_ERROR.
        (
            {"status": 502, "text": "<html>502 Bad Gateway</html>"},
            rayacash.APIError,
            "INTERNAL_ERROR",
        ),
        (
            {"exception": httpx.ReadTimeout("sin respuesta")},
            rayacash.APIConnectionError,
            "TIMEOUT",
        ),
        (
            {"status": 409, "code": "IDEMPOTENCY_KEY_IN_USE"},
            rayacash.IdempotencyError,
            "IDEMPOTENCY_KEY_IN_USE",
        ),
    ],
    ids=["500", "502-del-borde", "sin-respuesta", "clave-en-uso"],
)
def test_dedicated_account_create_that_may_exist_is_retried_later_with_the_same_key(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    failure: dict[str, Any],
    cls: type[rayacash.RayaError],
    code: str,
) -> None:
    # Después de un 500, un 5xx sin nuestro formato, un corte o IDEMPOTENCY_KEY_IN_USE, la cuenta
    # pudo haberse creado. El SDK reintenta con la misma clave y, si se le acaban los intentos, el
    # error la trae: más tarde, con ESA clave, la API devuelve la cuenta (con otra, serían dos).
    for _ in range(3):  # el intento y los 2 reintentos del SDK
        if "exception" in failure:
            api.fail_with(failure["exception"])
        elif "text" in failure:
            api.add(failure["status"], text=failure["text"])
        else:
            api.add_error(failure["status"], failure["code"], headers={"Retry-After": "1"})
    with pytest.raises(cls) as info:
        call(
            client.dedicated_accounts,
            "create",
            **DEDICATED_CREATE_PARAMS,
            idempotency_key="cuenta-3",
        )
    assert type(info.value) is cls
    assert info.value.code == code
    assert info.value.idempotency_key == "cuenta-3"
    assert [request.headers["idempotency-key"] for request in api.requests] == ["cuenta-3"] * 3
    api.add(201, dedicated.ACCOUNT_ACTIVE)
    account = call(
        client.dedicated_accounts,
        "create",
        **DEDICATED_CREATE_PARAMS,
        idempotency_key=info.value.idempotency_key,
    )
    assert account.cvu == dedicated.CVU
    assert api.last.headers["idempotency-key"] == "cuenta-3"
    assert len({request.content for request in api.requests}) == 1  # siempre el mismo body


def test_dedicated_account_retrieve(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    api.add(200, dedicated.ACCOUNT_ACTIVE)
    account = call(client.dedicated_accounts, "retrieve", dedicated.CVU)
    assert type(account) is rayacash.DedicatedAccount
    assert account.to_dict() == dedicated.ACCOUNT_ACTIVE
    request = api.last
    assert (request.method, str(request.url)) == ("GET", DEDICATED_ACCOUNT_URL)
    assert request.content == b""
    assert "content-type" not in request.headers
    assert "idempotency-key" not in request.headers
    assert request.headers["authorization"] == f"Bearer {TEST_KEY}"
    assert account.last_response is not None
    assert account.last_response.http_status == 200


def test_dedicated_account_not_found(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    # Ajena, inexistente, con un CVU mal formado (acá, de 21 dígitos) o el CVU de un pago: el mismo
    # 404, sin data.
    api.add_error(
        404, "DEDICATED_ACCOUNT_NOT_FOUND", dedicated.ERROR_MESSAGES["DEDICATED_ACCOUNT_NOT_FOUND"]
    )
    with pytest.raises(rayacash.NotFoundError) as info:
        call(client.dedicated_accounts, "retrieve", dedicated.CVU[:-1])
    assert type(info.value) is rayacash.NotFoundError
    assert info.value.code == "DEDICATED_ACCOUNT_NOT_FOUND"
    assert info.value.http_status == 404
    assert info.value.message == "No encontramos esa cuenta dedicada."
    assert info.value.data is None
    assert info.value.param is None
    assert api.last.url.path == f"/v1/dedicated_accounts/{dedicated.CVU[:-1]}"
    assert len(api.requests) == 1


@pytest.mark.parametrize("method", ["retrieve", "close"])
@pytest.mark.parametrize(
    ("value", "message"),
    [
        ("", "no puede estar vacío"),
        ("   ", "no puede estar vacío"),
        (".", r'no puede ser "\." ni "\.\."'),
        ("..", r'no puede ser "\." ni "\.\."'),
    ],
)
def test_dedicated_account_cvus_fail_before_sending(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    method: str,
    value: str,
    message: str,
) -> None:
    with pytest.raises(ValueError, match=rf"^cvu {message}\.$"):
        call(client.dedicated_accounts, method, value)
    assert api.requests == []


def test_dedicated_account_cvus_are_strings_and_are_encoded(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    # Un CVU como número perdería los ceros del principio: TypeError sin mandar nada.
    with pytest.raises(TypeError, match=r"^cvu tiene que ser un str, no int\.$"):
        call(client.dedicated_accounts, "retrieve", int(dedicated.CVU))
    # La DedicatedAccount entera tampoco: es un dict, no su CVU.
    account = rayacash.DedicatedAccount.construct_from(dedicated.ACCOUNT_ACTIVE)
    with pytest.raises(TypeError, match=r"^cvu tiene que ser un str, no DedicatedAccount\.$"):
        call(client.dedicated_accounts, "close", account)
    assert api.requests == []
    # Los 22 dígitos no se validan acá: los responde la API (404). Viaja codificado.
    api.add(200, dedicated.ACCOUNT_ACTIVE)
    call(client.dedicated_accounts, "retrieve", "../balance")
    assert api.last.url.raw_path == b"/v1/dedicated_accounts/..%2Fbalance"
    api.add(200, dedicated.ACCOUNT_CLOSED)
    call(client.dedicated_accounts, "close", "0000 1233")
    assert api.last.url.raw_path == b"/v1/dedicated_accounts/0000%201233/close"


def test_dedicated_account_close(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add(200, dedicated.ACCOUNT_CLOSED)
    account = call(
        client.dedicated_accounts, "close", dedicated.CVU, idempotency_key=dedicated.CLOSE_KEY
    )
    assert type(account) is rayacash.DedicatedAccount
    assert (account.status, account.closed_at, account.closed_by) == (
        "closed",
        "2026-10-24T18:40:00Z",
        "account",
    )
    assert account.to_dict() == dedicated.ACCOUNT_CLOSED
    request = api.last
    assert (request.method, str(request.url)) == ("POST", f"{DEDICATED_ACCOUNT_URL}/close")
    assert request.content == b""  # cerrar va sin body
    assert "content-type" not in request.headers
    assert request.headers["content-length"] == "0"
    assert request.headers["authorization"] == f"Bearer {TEST_KEY}"
    assert request.headers["idempotency-key"] == dedicated.CLOSE_KEY
    assert account.last_response is not None
    assert account.last_response.http_status == 200
    assert account.last_response.idempotency_key == dedicated.CLOSE_KEY


def test_dedicated_account_close_without_a_key_gets_one_per_call(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    for _ in range(2):
        api.add(200, dedicated.ACCOUNT_CLOSED)
        call(client.dedicated_accounts, "close", dedicated.CVU)
    keys = [request.headers["idempotency-key"] for request in api.requests]
    assert len(set(keys)) == 2
    assert all(uuid.UUID(key).version == 4 for key in keys)
    with pytest.raises(ValueError, match=r"^idempotency_key tiene que tener de 1 a 255"):
        call(client.dedicated_accounts, "close", dedicated.CVU, idempotency_key="con espacios")
    # Sin body: no hay parámetros para mandar.
    with pytest.raises(TypeError, match="reason"):
        call(client.dedicated_accounts, "close", dedicated.CVU, reason="baja")
    assert len(api.requests) == 2


def test_dedicated_account_close_is_final_and_repeating_it_changes_nothing(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    api.add(200, dedicated.ACCOUNT_CLOSED)
    closed = call(client.dedicated_accounts, "close", dedicated.CVU)
    # Cerrar una cuenta ya cerrada la devuelve como está.
    api.add(200, dedicated.ACCOUNT_CLOSED)
    again = call(client.dedicated_accounts, "close", dedicated.CVU)
    assert again.to_dict() == closed.to_dict()
    # Una que cerramos nosotros vuelve igual, con closed_by en raya.
    api.add(200, dedicated.ACCOUNT_CLOSED_BY_RAYA)
    by_raya = call(client.dedicated_accounts, "close", dedicated.CVU)
    assert (by_raya.status, by_raya.closed_by) == ("closed", "raya")
    path = f"/v1/dedicated_accounts/{dedicated.CVU}/close"
    assert [request.url.path for request in api.requests] == [path] * 3


def test_dedicated_account_retrieve_a_used_single_use_account(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    # Una de un solo uso, ya usada: closed, con closed_by en single_use y closed_at en cuándo
    # aceptamos su transferencia.
    api.add(200, dedicated.ACCOUNT_SINGLE_USE_USED)
    account = call(client.dedicated_accounts, "retrieve", dedicated.SINGLE_USE_CVU)
    assert type(account) is rayacash.DedicatedAccount
    assert (account.status, account.single_use, account.closed_by) == (
        "closed",
        True,
        "single_use",
    )
    assert account.closed_at == "2026-10-24T16:45:09Z"
    assert account.to_dict() == dedicated.ACCOUNT_SINGLE_USE_USED
    assert (api.last.method, str(api.last.url)) == (
        "GET",
        f"{DEDICATED_ACCOUNTS_URL}/{dedicated.SINGLE_USE_CVU}",
    )


def test_dedicated_account_close_a_used_single_use_account_returns_it_as_is(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    # Cerrar una de un solo uso que ya se usó responde 200 con la cuenta como está: closed_by
    # sigue en single_use. Antes de usarse, se cierra como cualquiera (closed_by en account).
    api.add(200, dedicated.ACCOUNT_SINGLE_USE_USED)
    used = call(
        client.dedicated_accounts,
        "close",
        dedicated.SINGLE_USE_CVU,
        idempotency_key=dedicated.CLOSE_KEY,
    )
    assert (used.status, used.closed_by) == ("closed", "single_use")
    assert used.to_dict() == dedicated.ACCOUNT_SINGLE_USE_USED
    assert used.last_response is not None
    assert used.last_response.http_status == 200
    closed_before_use = {
        **dedicated.ACCOUNT_SINGLE_USE_ACTIVE,
        "status": "closed",
        "closed_at": "2026-10-24T15:00:00Z",
        "closed_by": "account",
    }
    api.add(200, closed_before_use)
    unused = call(client.dedicated_accounts, "close", dedicated.SINGLE_USE_CVU)
    assert (unused.status, unused.single_use, unused.closed_by) == ("closed", True, "account")
    path = f"/v1/dedicated_accounts/{dedicated.SINGLE_USE_CVU}/close"
    assert [request.url.path for request in api.requests] == [path] * 2
    assert all(request.content == b"" for request in api.requests)


@pytest.mark.parametrize(
    ("status", "code", "message", "cls"),
    [
        (
            404,
            "DEDICATED_ACCOUNT_NOT_FOUND",
            dedicated.ERROR_MESSAGES["DEDICATED_ACCOUNT_NOT_FOUND"],
            rayacash.NotFoundError,
        ),
        # La clave de un alta usada para cerrar (o al revés): es otra operación.
        (409, "IDEMPOTENCY_KEY_REUSED", IDEMPOTENCY_KEY_REUSED_MESSAGE, rayacash.IdempotencyError),
        (403, "API_NOT_ENABLED", API_NOT_ENABLED_MESSAGE, rayacash.PermissionDeniedError),
    ],
)
def test_dedicated_account_close_errors_are_not_retried(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    sleeps: list[float],
    status: int,
    code: str,
    message: str,
    cls: type[rayacash.RayaError],
) -> None:
    api.add_error(status, code, message)
    with pytest.raises(cls) as info:
        call(
            client.dedicated_accounts, "close", dedicated.CVU, idempotency_key=dedicated.CREATE_KEY
        )
    assert type(info.value) is cls
    assert info.value.code == code
    assert info.value.message == message
    assert info.value.data is None
    assert info.value.idempotency_key == dedicated.CREATE_KEY
    assert len(api.requests) == 1
    assert sleeps == []


def test_dedicated_account_retrieve_takes_no_idempotency_key(
    client: rayacash.RayaClient, api: MockAPI
) -> None:
    service: Any = client.dedicated_accounts  # llamadas que el type checker ya rechaza
    with pytest.raises(TypeError, match="idempotency_key"):
        service.retrieve(dedicated.CVU, idempotency_key="k")
    assert api.requests == []


def test_dedicated_account_each_post_without_a_key_gets_its_own(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    api.add(201, dedicated.ACCOUNT_ACTIVE)
    call(client.dedicated_accounts, "create", **DEDICATED_CREATE_PARAMS)
    api.add(200, dedicated.ACCOUNT_CLOSED)
    call(client.dedicated_accounts, "close", dedicated.CVU)
    keys = [request.headers["idempotency-key"] for request in api.requests]
    assert len(set(keys)) == 2
    assert all(uuid.UUID(key).version == 4 for key in keys)


def test_dedicated_account_options_per_call(
    client: rayacash.RayaClient, api: MockAPI, sleeps: list[float]
) -> None:
    api.add_error(503, "TEMPORARILY_UNAVAILABLE", headers={"Retry-After": "5"})
    with pytest.raises(rayacash.APIError) as info:
        client.dedicated_accounts.retrieve(
            dedicated.CVU,
            options={"api_key": OTHER_KEY, "timeout": 10, "max_network_retries": 0},
        )
    assert info.value.code == "TEMPORARILY_UNAVAILABLE"
    assert api.last.headers["authorization"] == f"Bearer {OTHER_KEY}"
    assert api.last.extensions["timeout"]["read"] == 10.0
    assert len(api.requests) == 1
    assert sleeps == []


def test_dedicated_accounts_are_not_available_in_the_sandbox_yet(
    api: MockAPI, call: Caller
) -> None:
    # Una clave de prueba llega a la API, que responde 403: las cuentas dedicadas dan de alta CVUs
    # reales y todavía no están disponibles en el sandbox.
    client = api.client(SANDBOX_KEY)
    for method, args, kwargs in (
        ("create", (), DEDICATED_CREATE_PARAMS),
        ("retrieve", (dedicated.CVU,), {}),
        ("close", (dedicated.CVU,), {}),
    ):
        api.add_error(
            403, "SANDBOX_NOT_SUPPORTED", "Este endpoint todavía no está disponible en un sandbox."
        )
        with pytest.raises(rayacash.PermissionDeniedError) as info:
            call(client.dedicated_accounts, method, *args, **kwargs)
        assert info.value.code == "SANDBOX_NOT_SUPPORTED"
        assert api.last.headers["authorization"] == f"Bearer {SANDBOX_KEY}"
    assert len(api.requests) == 3


# --- Conciliación: reconciliations.create, con la clave secreta ------------------------------

RECONCILIATIONS_URL = "https://api.raya.cash/v1/reconciliations"
TEMPORARILY_UNAVAILABLE_MESSAGE = (
    "No pudimos procesar la request en este momento. Probá de nuevo en unos segundos."
)
RATE_LIMITED_MESSAGE = "Hiciste demasiadas requests. Esperá unos segundos y probá de nuevo."
SANDBOX_NOT_SUPPORTED_MESSAGE = "Este endpoint todavía no está disponible en un sandbox."
# Cada resultado y la clase de su listed (None: no trae uno).
RECONCILIATION_RESULTS: dict[str, tuple[dict[str, Any], type[rayacash.RayaObject] | None]] = {
    "listed_payment": (reconciliations.LISTED_PAYMENT, rayacash.Payment),
    "listed_account": (reconciliations.LISTED_ACCOUNT, rayacash.Transfer),
    "listed_dedicated_account": (
        reconciliations.LISTED_DEDICATED_ACCOUNT,
        rayacash.DedicatedAccountTransfer,
    ),
    "received_payment": (reconciliations.RECEIVED_PAYMENT, None),
    "received_dedicated_account": (reconciliations.RECEIVED_DEDICATED_ACCOUNT, None),
    "returned_payment": (reconciliations.RETURNED_PAYMENT, None),
    "not_found": (reconciliations.NOT_FOUND, None),
    "received_account": (reconciliations.RECEIVED_ACCOUNT, None),
    "not_credited_payment": (reconciliations.NOT_CREDITED_PAYMENT, None),
    "support_dedicated_account": (reconciliations.SUPPORT_DEDICATED_ACCOUNT, None),
    "listed_without_object": (reconciliations.LISTED_DEDICATED_ACCOUNT_WITHOUT_OBJECT, None),
    # Registrada no quiere decir cobrada: un pago failed y una transferencia returned, con su clase.
    "listed_payment_failed": (reconciliations.LISTED_PAYMENT_FAILED, rayacash.Payment),
    "listed_dedicated_account_returned": (
        reconciliations.LISTED_DEDICATED_ACCOUNT_RETURNED,
        rayacash.DedicatedAccountTransfer,
    ),
    "returned_dedicated_account": (reconciliations.RETURNED_DEDICATED_ACCOUNT, None),
    "returned_payment_review": (reconciliations.RETURNED_PAYMENT_REVIEW, None),
    "returned_payment_closed": (reconciliations.RETURNED_PAYMENT_CLOSED, None),
}


def test_reconciliations_hang_from_the_client(client: rayacash.RayaClient) -> None:
    # client.reconciliations, con un solo método: una consulta. Sin listar, consultar por id ni
    # actualizar: no se guarda nada.
    assert type(client.reconciliations) is ReconciliationService
    for method in ("list", "list_async", "retrieve", "retrieve_async", "update"):
        assert not hasattr(client.reconciliations, method), method
    for service in (client.transfers, client.payments, client.dedicated_accounts):
        assert not hasattr(service, "reconciliations")


def test_reconciliation_create(client: rayacash.RayaClient, api: MockAPI, call: Caller) -> None:
    api.add(200, reconciliations.LISTED_PAYMENT)
    reconciliation = call(client.reconciliations, "create", coelsa_id=reconciliations.COELSA_ID)
    assert type(reconciliation) is rayacash.Reconciliation
    assert reconciliation.object == "reconciliation"
    assert (reconciliation.coelsa_id, reconciliation.status, reconciliation.destination) == (
        reconciliations.COELSA_ID,
        "listed",
        "payment",
    )
    assert (
        reconciliation.dedicated_account,
        reconciliation.transfer,
        reconciliation.returned,
    ) == (None, None, None)
    payment = reconciliation.listed
    assert type(payment) is rayacash.Payment
    assert (payment.id, payment.status, payment.amount_received) == (PAYMENT_ID, "succeeded", 15000)
    assert reconciliation.to_dict() == reconciliations.LISTED_PAYMENT
    request = api.last
    assert (request.method, str(request.url)) == ("POST", RECONCILIATIONS_URL)
    # Solo el COELSA ID, en el body: nunca en la ruta ni en la query.
    assert request.content == b'{"coelsa_id":"M8R2T5W1Z4C7F0H3K6N9PQ"}'
    assert list(api.last_json().items()) == list(reconciliations.CREATE_BODY.items())
    assert request.url.query == b""
    assert request.headers["content-type"] == "application/json"
    assert request.headers["authorization"] == f"Bearer {TEST_KEY}"
    # Sin Idempotency-Key: solo consulta.
    assert "idempotency-key" not in request.headers
    assert reconciliation.last_response is not None
    assert reconciliation.last_response.http_status == 200
    assert reconciliation.last_response.request_id == "req_test00000000000000000001"
    assert reconciliation.last_response.idempotency_key is None


def test_reconciliation_create_sends_the_headers_of_any_post_but_the_key(
    client: rayacash.RayaClient, api: MockAPI
) -> None:
    # Los mismos headers que cualquier POST con body (los de un alta de una cuenta dedicada), menos
    # la Idempotency-Key.
    api.add(201, dedicated.ACCOUNT_ACTIVE)
    client.dedicated_accounts.create(amount=45000)
    api.add(200, reconciliations.NOT_FOUND)
    client.reconciliations.create(coelsa_id=reconciliations.NOT_FOUND["coelsa_id"])
    with_key, without_key = api.requests
    assert "idempotency-key" in with_key.headers
    assert set(without_key.headers) == set(with_key.headers) - {"idempotency-key"}
    for name in ("accept", "authorization", "content-type", "user-agent"):
        assert without_key.headers[name] == with_key.headers[name], name


@pytest.mark.parametrize("name", list(RECONCILIATION_RESULTS))
def test_reconciliation_create_hydrates_each_result(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, name: str
) -> None:
    fixture, listed_class = RECONCILIATION_RESULTS[name]
    api.add(200, fixture)
    reconciliation = call(client.reconciliations, "create", coelsa_id=fixture["coelsa_id"])
    assert type(reconciliation) is rayacash.Reconciliation
    assert list(reconciliation) == list(fixture)
    assert reconciliation.to_dict() == fixture
    assert reconciliation.status == fixture["status"]
    if listed_class is None:
        assert reconciliation.listed is None
    else:
        assert type(reconciliation.listed) is listed_class
    if fixture["transfer"] is None:
        assert reconciliation.transfer is None
    else:
        assert type(reconciliation.transfer) is rayacash.Reconciliation.Transfer
    if fixture["returned"] is None:
        assert reconciliation.returned is None
    else:
        assert type(reconciliation.returned) is rayacash.Reconciliation.Returned
    assert api.last_json() == {"coelsa_id": fixture["coelsa_id"]}
    assert "idempotency-key" not in api.last.headers


def test_reconciliation_not_found_is_not_an_error(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, sleeps: list[float]
) -> None:
    # not_found es un 200, nunca un NotFoundError: el mismo body para un COELSA ID que no existe,
    # el de una transferencia a otra cuenta y el de una que salió de la tuya.
    api.add(200, reconciliations.NOT_FOUND)
    reconciliation = call(
        client.reconciliations, "create", coelsa_id=reconciliations.NOT_FOUND["coelsa_id"]
    )
    assert type(reconciliation) is rayacash.Reconciliation
    assert reconciliation.status == "not_found"
    assert [
        reconciliation.destination,
        reconciliation.dedicated_account,
        reconciliation.transfer,
        reconciliation.listed,
        reconciliation.returned,
    ] == [None] * 5
    assert reconciliation.last_response is not None
    assert reconciliation.last_response.http_status == 200
    assert len(api.requests) == 1
    assert sleeps == []


def test_reconciliation_listed_objects_use_the_client_they_came_from(
    api: MockAPI, call: Caller
) -> None:
    # listed es un objeto de la API como cualquier otro: el Payment se reembolsa con el RayaClient
    # del que vino la conciliación.
    other = api.client(OTHER_KEY)
    api.add(200, reconciliations.LISTED_PAYMENT)
    payment = other.reconciliations.create(coelsa_id=reconciliations.COELSA_ID).listed
    assert isinstance(payment, rayacash.Payment)
    api.add(200, PAYMENT_REFUNDED)
    refunded = call(payment, "refund", idempotency_key="r-1")
    assert refunded.status == "refunded"
    assert (api.last.method, api.last.url.path) == ("POST", f"/v1/payments/{PAYMENT_ID}/refund")
    assert api.last.headers["authorization"] == f"Bearer {OTHER_KEY}"
    assert api.last.headers["idempotency-key"] == "r-1"


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        # Sin coelsa_id, o con el nombre de Node.js o el del dashboard: el TypeError de Python.
        ({}, "missing 1 required keyword-only argument: 'coelsa_id'"),
        ({"coelsaId": "M8R2T5W1Z4C7F0H3K6N9PQ"}, "unexpected keyword argument 'coelsaId'"),
        ({"id_coelsa": "M8R2T5W1Z4C7F0H3K6N9PQ"}, "unexpected keyword argument 'id_coelsa'"),
        # Algo que no es texto.
        (
            {"coelsa_id": None},
            r"^coelsa_id tiene que ser un str: el COELSA ID del comprobante de la transferencia "
            r"\(22 letras y números\), no NoneType\.$",
        ),
        ({"coelsa_id": 8812}, r"^coelsa_id tiene que ser un str: .*, no int\.$"),
        (
            {"coelsa_id": b"M8R2T5W1Z4C7F0H3K6N9PQ"},
            r"^coelsa_id tiene que ser un str: .*, no bytes\.$",
        ),
        (
            {"coelsa_id": ["M8R2T5W1Z4C7F0H3K6N9PQ"]},
            r"^coelsa_id tiene que ser un str: .*, no list\.$",
        ),
        # Sin idempotency_key: ni como parámetro ni en options.
        (
            {"coelsa_id": "M8R2T5W1Z4C7F0H3K6N9PQ", "idempotency_key": "k"},
            "unexpected keyword argument 'idempotency_key'",
        ),
        (
            {"coelsa_id": "M8R2T5W1Z4C7F0H3K6N9PQ", "options": {"idempotency_key": "k"}},
            r"^options no acepta 'idempotency_key': ",
        ),
        (
            {"coelsa_id": "M8R2T5W1Z4C7F0H3K6N9PQ", "options": ["timeout"]},
            r"^options tiene que ser un dict",
        ),
    ],
    ids=[
        "sin-coelsa_id",
        "coelsaId",
        "id_coelsa",
        "None",
        "int",
        "bytes",
        "list",
        "idempotency_key",
        "idempotency_key-en-options",
        "options-que-no-es-un-dict",
    ],
)
def test_reconciliation_create_rejects_bad_input_before_sending(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    kwargs: dict[str, Any],
    message: str,
) -> None:
    with pytest.raises(TypeError, match=message):
        call(client.reconciliations, "create", **kwargs)
    assert api.requests == []


def test_reconciliation_create_takes_the_coelsa_id_only_by_name(
    client: rayacash.RayaClient, api: MockAPI, call: Caller
) -> None:
    service: Any = client.reconciliations  # una llamada que el type checker ya rechaza
    with pytest.raises(TypeError, match="positional"):
        call(service, "create", reconciliations.COELSA_ID)
    assert api.requests == []


@pytest.mark.parametrize(
    "coelsa_id",
    ["m8r2t5w1z4c7f0h3k6n9pq", " M8R2 T5W1 Z4C7 F0H3 K6N9 PQ ", "M8R2T5W1Z4C7F0H3K6N9PQ\n"],
)
def test_reconciliation_create_sends_the_coelsa_id_as_you_pass_it(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, coelsa_id: str
) -> None:
    # Los espacios y las minúsculas los saca la API (el SDK no lo normaliza): la respuesta trae el
    # COELSA ID normalizado.
    api.add(200, reconciliations.LISTED_PAYMENT)
    reconciliation = call(client.reconciliations, "create", coelsa_id=coelsa_id)
    assert api.last_json() == {"coelsa_id": coelsa_id}
    assert reconciliation.coelsa_id == reconciliations.COELSA_ID


@pytest.mark.parametrize(
    ("coelsa_id", "message"),
    [
        # El formato: 22 letras y números (sin contar los espacios), ASCII. Lo valida la API, con
        # el campo en data.field: el SDK no repite la regla.
        ("", reconciliations.COELSA_ID_INVALID_MESSAGE),
        ("   ", reconciliations.COELSA_ID_INVALID_MESSAGE),
        ("M8R2T5W1Z4C7F0H3K6N9P", reconciliations.COELSA_ID_INVALID_MESSAGE),
        ("M8R2T5W1Z4C7F0H3K6N9PQX", reconciliations.COELSA_ID_INVALID_MESSAGE),
        ("M8R2T5W1Z4C7F0H3K6N9PÑ", reconciliations.COELSA_ID_INVALID_MESSAGE),
        # Solo dígitos: un CBU, un CVU o un número de operación.
        (dedicated.CVU, reconciliations.COELSA_ID_DIGITS_MESSAGE),
        # El de una transferencia simulada en un sandbox.
        ("SBX-M8R2T5W1Z4C7F0H3K6N9PQ", reconciliations.COELSA_ID_SANDBOX_MESSAGE),
    ],
    ids=["vacio", "espacios", "21", "23", "no-ascii", "cvu", "sandbox"],
)
def test_reconciliation_create_leaves_the_format_to_the_api(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    sleeps: list[float],
    coelsa_id: str,
    message: str,
) -> None:
    api.add_error(400, "PARAMETER_INVALID", message, {"field": "coelsa_id"})
    with pytest.raises(rayacash.InvalidRequestError) as info:
        call(client.reconciliations, "create", coelsa_id=coelsa_id)
    assert type(info.value) is rayacash.InvalidRequestError
    assert info.value.code == "PARAMETER_INVALID"
    assert info.value.message == message
    assert info.value.param == "coelsa_id"
    assert info.value.idempotency_key is None
    assert api.last_json() == {"coelsa_id": coelsa_id}  # viajó tal cual
    assert len(api.requests) == 1  # los 4xx no se reintentan
    assert sleeps == []


@pytest.mark.parametrize(
    ("code", "message"),
    [
        # No pudimos consultar la transferencia, o no pudimos procesar la request.
        ("BANK_UNAVAILABLE", BANK_UNAVAILABLE_MESSAGE),
        ("TEMPORARILY_UNAVAILABLE", TEMPORARILY_UNAVAILABLE_MESSAGE),
    ],
)
def test_reconciliation_unavailable_is_retried_without_a_key(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    sleeps: list[float],
    code: str,
    message: str,
) -> None:
    # 503 con Retry-After: 5. Solo consulta, así que el SDK reintenta como con cualquier 503, sin
    # Idempotency-Key y con el mismo body; si sigue, levanta el error con retry_after.
    for _ in range(3):
        api.add_error(503, code, message, headers={"Retry-After": "5"})
    with pytest.raises(rayacash.APIError) as info:
        call(client.reconciliations, "create", coelsa_id=reconciliations.COELSA_ID)
    assert type(info.value) is rayacash.APIError
    assert info.value.code == code
    assert info.value.message == message
    assert info.value.http_status == 503
    assert info.value.retry_after == 5
    assert info.value.idempotency_key is None
    assert len(api.requests) == 3
    assert sleeps == [5.0, 5.0]
    assert all("idempotency-key" not in request.headers for request in api.requests)
    assert len({request.content for request in api.requests}) == 1


def test_reconciliation_answers_after_a_retry(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, sleeps: list[float]
) -> None:
    api.add_error(503, "BANK_UNAVAILABLE", BANK_UNAVAILABLE_MESSAGE, headers={"Retry-After": "5"})
    api.add(200, reconciliations.RECEIVED_PAYMENT)
    reconciliation = call(client.reconciliations, "create", coelsa_id=reconciliations.COELSA_ID)
    assert reconciliation.status == "received"
    assert reconciliation.last_response is not None
    assert reconciliation.last_response.idempotency_key is None
    assert len(api.requests) == 2
    assert sleeps == [5.0]


def test_reconciliation_connection_errors_are_retried_and_promise_no_key(
    api: MockAPI, sleeps: list[float]
) -> None:
    for _ in range(3):
        api.fail_with(httpx.ConnectError("sin red"))
    with pytest.raises(rayacash.APIConnectionError) as info:
        api.client().reconciliations.create(coelsa_id=reconciliations.COELSA_ID)
    assert info.value.code == "NETWORK_ERROR"
    assert info.value.idempotency_key is None
    assert "Idempotency-Key" not in info.value.message
    assert len(api.requests) == 3
    assert all("idempotency-key" not in request.headers for request in api.requests)
    assert sleeps == [0.5, 1.0]


def test_reconciliation_rate_limited(
    client: rayacash.RayaClient, api: MockAPI, call: Caller, sleeps: list[float]
) -> None:
    # Muchas consultas seguidas: 429 con Retry-After. Con uno de 60 s o menos, el SDK espera y
    # vuelve a consultar; con uno más largo, levanta el error con retry_after.
    api.add_error(429, "RATE_LIMITED", RATE_LIMITED_MESSAGE, headers={"Retry-After": "2"})
    api.add(200, reconciliations.NOT_FOUND)
    reconciliation = call(client.reconciliations, "create", coelsa_id=reconciliations.COELSA_ID)
    assert reconciliation.status == "not_found"
    assert sleeps == [2.0]
    api.add_error(429, "RATE_LIMITED", RATE_LIMITED_MESSAGE, headers={"Retry-After": "120"})
    with pytest.raises(rayacash.RateLimitError) as info:
        call(client.reconciliations, "create", coelsa_id=reconciliations.COELSA_ID)
    assert info.value.code == "RATE_LIMITED"
    assert info.value.retry_after == 120
    assert len(api.requests) == 3
    assert sleeps == [2.0]


@pytest.mark.parametrize(
    ("status", "code", "message", "cls"),
    [
        # Con una clave de prueba: la conciliación todavía no está en el sandbox.
        (
            403,
            "SANDBOX_NOT_SUPPORTED",
            SANDBOX_NOT_SUPPORTED_MESSAGE,
            rayacash.PermissionDeniedError,
        ),
        (403, "API_NOT_ENABLED", API_NOT_ENABLED_MESSAGE, rayacash.PermissionDeniedError),
        # La conciliación apagada: no es un corte y no se reintenta.
        (
            503,
            "API_UNAVAILABLE",
            "La API no está disponible en este momento. Probá de nuevo más tarde.",
            rayacash.APIError,
        ),
    ],
)
def test_reconciliation_errors_are_not_retried(
    client: rayacash.RayaClient,
    api: MockAPI,
    call: Caller,
    sleeps: list[float],
    status: int,
    code: str,
    message: str,
    cls: type[rayacash.RayaError],
) -> None:
    api.add_error(status, code, message)
    with pytest.raises(cls) as info:
        call(client.reconciliations, "create", coelsa_id=reconciliations.COELSA_ID)
    assert type(info.value) is cls
    assert info.value.code == code
    assert info.value.message == message
    assert info.value.data is None
    assert info.value.idempotency_key is None
    assert len(api.requests) == 1
    assert sleeps == []


def test_reconciliation_options_per_call(
    client: rayacash.RayaClient, api: MockAPI, sleeps: list[float]
) -> None:
    api.add_error(503, "BANK_UNAVAILABLE", BANK_UNAVAILABLE_MESSAGE, headers={"Retry-After": "5"})
    with pytest.raises(rayacash.APIError) as info:
        client.reconciliations.create(
            coelsa_id=reconciliations.COELSA_ID,
            options={"api_key": OTHER_KEY, "timeout": 10, "max_network_retries": 0},
        )
    assert info.value.code == "BANK_UNAVAILABLE"
    assert api.last.headers["authorization"] == f"Bearer {OTHER_KEY}"
    assert api.last.extensions["timeout"]["read"] == 10.0
    assert len(api.requests) == 1
    assert sleeps == []


def test_reconciliations_are_not_available_in_the_sandbox(api: MockAPI, call: Caller) -> None:
    # Una clave de prueba llega a la API, que responde 403: la conciliación solo lee transferencias
    # reales (se prueba con la clave real).
    client = api.client(SANDBOX_KEY)
    api.add_error(403, "SANDBOX_NOT_SUPPORTED", SANDBOX_NOT_SUPPORTED_MESSAGE)
    with pytest.raises(rayacash.PermissionDeniedError) as info:
        call(client.reconciliations, "create", coelsa_id=reconciliations.COELSA_ID)
    assert info.value.code == "SANDBOX_NOT_SUPPORTED"
    assert api.last.headers["authorization"] == f"Bearer {SANDBOX_KEY}"
    assert len(api.requests) == 1


def test_reconciliation_without_object_is_a_reconciliation(
    client: rayacash.RayaClient, api: MockAPI
) -> None:
    # La clase sale de object; sin object, Reconciliation es el respaldo (como en los otros SDKs).
    body = {
        key: value for key, value in reconciliations.RECEIVED_PAYMENT.items() if key != "object"
    }
    api.add(200, body)
    reconciliation = client.reconciliations.create(coelsa_id=reconciliations.COELSA_ID)
    assert type(reconciliation) is rayacash.Reconciliation
    assert type(reconciliation.transfer) is rayacash.Reconciliation.Transfer
    assert reconciliation.to_dict() == body


def test_reconciliation_never_logs_the_coelsa_id_or_who_transferred(
    client: rayacash.RayaClient,
    api: MockAPI,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # El COELSA ID viaja solo en el body y el SDK nunca loguea bodies: ni en debug ni en los
    # reintentos. Tampoco lo que responde (payer_name).
    monkeypatch.setattr("rayacash._util.RAYA_LOG", "debug")
    api.add_error(503, "BANK_UNAVAILABLE", BANK_UNAVAILABLE_MESSAGE, headers={"Retry-After": "5"})
    api.add(200, reconciliations.RECEIVED_PAYMENT)
    client.reconciliations.create(coelsa_id=reconciliations.COELSA_ID)
    err = capsys.readouterr().err
    assert "path=/v1/reconciliations" in err
    assert "Reintentando" in err
    assert reconciliations.COELSA_ID not in err
    assert "Ejemplo" not in err
    assert TEST_KEY not in err

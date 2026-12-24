"""El SDK oficial de Python para la API de Raya Cash.

Estilo cliente (el recomendado)::

    import rayacash

    client = rayacash.RayaClient()  # lee la clave secreta de RAYA_SECRET_KEY
    payment = client.payments.create(amount=15000, description="Pedido #1042")

Estilo global, con la configuración del módulo::

    rayacash.api_key = os.environ["RAYA_SECRET_KEY"]
    payment = rayacash.Payment.create(amount=15000)

Merchants (cobrar a nombre de las empresas que son tus clientes, con tu clave secreta)::

    merchant = client.payments.merchants.create(
        name="Panadería Ejemplo", descriptor="PANADERIA EJEMPLO", tax_id=cuit
    )
    payment = client.payments.create(amount=15000, merchant=merchant.id)  # CVU a su nombre

Links de pago (una página para cobrar, que compartís con un link; con tu clave secreta)::

    product = client.products.create(name="Remera negra", unit_price=15000)
    link = client.payment_links.create(items=[{"product": product.id}])
    print(link.checkout_url)  # el link que compartís con quien te paga

Cuentas dedicadas (un CVU fijo para cada cliente que te paga, con tu clave secreta)::

    account = client.dedicated_accounts.create(amount=45000, external_reference="cliente-8812")
    print(account.cvu, account.alias)  # lo que le mostrás a tu cliente

Conciliación (dónde está una transferencia que te hicieron, por su COELSA ID; solo consulta)::

    reconciliation = client.reconciliations.create(coelsa_id="M8R2T5W1Z4C7F0H3K6N9PQ")
    print(reconciliation.status)  # listed: ya la registramos, en reconciliation.listed

Raya Connect (cobrar a nombre de otra cuenta con tu comisión)::

    token = client.oauth.token(client_id, client_secret, code, redirect_uri)
    connected = rayacash.RayaClient(token.access_token)  # raya_at_live_…
    order = connected.connect.orders.create(items=[...], fee=500)

Payouts a tus vendedores (con tu clave secreta, no con el access_token)::

    payout = client.connect.payouts.create(amount=60000, destination=cvu, idempotency_key=key)

Identidad (verificar la identidad de tus clientes, con tu clave secreta)::

    verification = client.identity.verifications.create(type="document")
    print(verification.url)  # o abrila en tu web con Identity.js (npm install rayacash-identity)

Raya PSP (cuentas con CVU a nombre de los clientes de tu empresa)::

    # Con Identidad alcanza la verificación: su CUIL y su nombre salen de ahí.
    customer = client.psp.customers.create(identity_verification=verification.id)
    transfer = client.psp.transfers.create(
        customer=customer.id, amount=18350.5, destination=cvu, idempotency_key=key
    )

Facturador (facturas electrónicas que emitimos en ARCA a tu nombre, con tu clave secreta)::

    invoice = client.invoices.create(dni="12345678", amount=15000, idempotency_key=key)
    print(invoice.status)  # pending: el resultado llega con el webhook invoice.issued

En un sandbox, con su clave secreta de prueba (raya_sk_test_…), sin mover plata::

    payment = client.payments.create(amount=15000)
    payment = client.test_helpers.payments.simulate_transfer(payment.id)  # status: succeeded

Referencia de la API: https://raya.cash/api
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import httpx
from typing_extensions import Literal

from rayacash._requestor import DEFAULT_API_BASE, DEFAULT_MAX_NETWORK_RETRIES, DEFAULT_TIMEOUT
from rayacash._util import AppInfo, validate_app_info
from rayacash._version import VERSION

__version__ = VERSION

# --- Configuración del estilo global -------------------------------------------------------
# Solo la usan rayacash.Balance / Transfer / Payment / Merchant / Product / PaymentLink /
# DedicatedAccount / Reconciliation / OAuth / User / ConnectOrder / ConnectPayout /
# IdentityVerification / PspCustomer / PspTransfer / PspBalance / Invoice. Un RayaClient tiene la
# suya, salvo el logging (log y RAYA_LOG), que vale para todo el proceso.

#: Tu clave secreta (raya_sk_live_…) o el access_token de una cuenta conectada (raya_at_live_…);
#: en un sandbox, sus pares de prueba (raya_sk_test_… o raya_at_test_…). Si es None, se lee de la
#: variable de entorno RAYA_SECRET_KEY.
api_key: str | None = None
api_base: str = DEFAULT_API_BASE
max_network_retries: int = DEFAULT_MAX_NETWORK_RETRIES
#: Segundos por intento o un httpx.Timeout.
timeout: float | httpx.Timeout = DEFAULT_TIMEOUT
#: Clientes httpx propios para el estilo global (proxies, certificados…). No los cerramos.
http_client: httpx.Client | None = None
async_http_client: httpx.AsyncClient | None = None
app_info: AppInfo | None = None
#: "info" o "debug" para ver las requests en stderr (también con RAYA_LOG). Vale para todo el
#: proceso, también para cada RayaClient, y gana sobre RAYA_LOG.
log: Literal["debug", "info"] | None = None


def set_app_info(name: str, *, version: str | None = None, url: str | None = None) -> None:
    """Identifica tu plugin en el User-Agent del estilo global (lo ves en Developers › Logs)."""
    global app_info
    info: AppInfo = {"name": name}
    if version is not None:
        info["version"] = version
    if url is not None:
        info["url"] = url
    app_info = validate_app_info(info)


from rayacash._balance import Balance  # noqa: E402
from rayacash._client import RayaClient  # noqa: E402
from rayacash._connect_order import ConnectOrder, ConnectOrderStatus  # noqa: E402
from rayacash._connect_payout import ConnectPayout, ConnectPayoutStatus  # noqa: E402
from rayacash._dedicated_account import DedicatedAccount  # noqa: E402
from rayacash._dedicated_account_transfer import DedicatedAccountTransfer  # noqa: E402
from rayacash._deprecated import warn_deprecated as _warn_deprecated  # noqa: E402
from rayacash._encoding import Amount  # noqa: E402
from rayacash._error import (  # noqa: E402
    APIConnectionError,
    APIError,
    AuthenticationError,
    ConflictError,
    IdempotencyError,
    InvalidRequestError,
    NotFoundError,
    PermissionDeniedError,
    RateLimitError,
    RayaError,
    SignatureVerificationError,
    UnprocessableEntityError,
)
from rayacash._event import Event, EventType  # noqa: E402
from rayacash._identity_verification import (  # noqa: E402
    IdentityVerification,
    IdentityVerificationCheckStatus,
    IdentityVerificationDeclineCode,
    IdentityVerificationStatus,
    IdentityVerificationType,
)
from rayacash._identity_verification_files import IdentityVerificationFiles  # noqa: E402
from rayacash._invoice import (  # noqa: E402
    Invoice,
    InvoiceArcaMessageType,
    InvoiceConcept,
    InvoiceFailureCode,
    InvoiceStatus,
    InvoiceType,
)
from rayacash._list_object import AnyIterator, ListObject  # noqa: E402
from rayacash._merchant import Merchant, MerchantDeactivatedBy, MerchantStatus  # noqa: E402
from rayacash._oauth import OAuth, OAuthToken  # noqa: E402
from rayacash._payment import Payment, PaymentStatus  # noqa: E402
from rayacash._payment_link import PaymentLink, PaymentLinkStatus  # noqa: E402
from rayacash._product import Product, ProductStatus  # noqa: E402
from rayacash._psp_balance import PspBalance, PspCustomerBalance  # noqa: E402
from rayacash._psp_customer import (  # noqa: E402
    PspCustomer,
    PspCustomerBlockedBy,
    PspCustomerDeclineCode,
    PspCustomerPersonType,
    PspCustomerStatus,
    PspCvuStatus,
)
from rayacash._psp_document_request import (  # noqa: E402
    PspDocumentRequest,
    PspDocumentRequestStatus,
)
from rayacash._psp_transfer import (  # noqa: E402
    PspTransfer,
    PspTransferDirection,
    PspTransferStatus,
)
from rayacash._raya_object import RayaObject  # noqa: E402
from rayacash._reconciliation import Reconciliation  # noqa: E402
from rayacash._request_options import RequestOptions  # noqa: E402
from rayacash._response import RayaResponse  # noqa: E402
from rayacash._transfer import Transfer, TransferDirection, TransferStatus  # noqa: E402
from rayacash._user import User, UserType  # noqa: E402
from rayacash._webhook import Webhook, WebhookSignature  # noqa: E402

# --- Nombres de la 1.1.0, deprecados ---------------------------------------------------------
# La 1.2.0 los cambió por los de Raya Connect. Siguen andando hasta la 2.0.0 (también con
# `from rayacash import Checkout`): son el mismo objeto que el nombre nuevo y cada acceso avisa con
# un DeprecationWarning. Los type checkers los ven como alias comunes; en runtime los da
# __getattr__, que no existe para ellos (así un nombre mal escrito sigue siendo un error).
_DEPRECATED_ALIASES: dict[str, tuple[str, object]] = {
    "Checkout": ("ConnectOrder", ConnectOrder),
    "CheckoutStatus": ("ConnectOrderStatus", ConnectOrderStatus),
}

if TYPE_CHECKING:
    Checkout = ConnectOrder
    CheckoutStatus = ConnectOrderStatus


def _deprecated_alias(name: str) -> object:
    try:
        new_name, value = _DEPRECATED_ALIASES[name]
    except KeyError:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}") from None
    _warn_deprecated(f"rayacash.{name}", f"rayacash.{new_name}")
    return value


if not TYPE_CHECKING:
    __getattr__ = _deprecated_alias

__all__ = [
    "DEFAULT_API_BASE",
    "VERSION",
    "APIConnectionError",
    "APIError",
    "Amount",
    "AnyIterator",
    "AppInfo",
    "AuthenticationError",
    "Balance",
    "Checkout",  # deprecado: rayacash.ConnectOrder
    "CheckoutStatus",  # deprecado: rayacash.ConnectOrderStatus
    "ConflictError",
    "ConnectOrder",
    "ConnectOrderStatus",
    "ConnectPayout",
    "ConnectPayoutStatus",
    "DedicatedAccount",
    "DedicatedAccountTransfer",
    "Event",
    "EventType",
    "IdempotencyError",
    "IdentityVerification",
    "IdentityVerificationCheckStatus",
    "IdentityVerificationDeclineCode",
    "IdentityVerificationFiles",
    "IdentityVerificationStatus",
    "IdentityVerificationType",
    "InvalidRequestError",
    "Invoice",
    "InvoiceArcaMessageType",
    "InvoiceConcept",
    "InvoiceFailureCode",
    "InvoiceStatus",
    "InvoiceType",
    "ListObject",
    "Merchant",
    "MerchantDeactivatedBy",
    "MerchantStatus",
    "NotFoundError",
    "OAuth",
    "OAuthToken",
    "Payment",
    "PaymentLink",
    "PaymentLinkStatus",
    "PaymentStatus",
    "PermissionDeniedError",
    "Product",
    "ProductStatus",
    "PspBalance",
    "PspCustomer",
    "PspCustomerBalance",
    "PspCustomerBlockedBy",
    "PspCustomerDeclineCode",
    "PspCustomerPersonType",
    "PspCustomerStatus",
    "PspCvuStatus",
    "PspDocumentRequest",
    "PspDocumentRequestStatus",
    "PspTransfer",
    "PspTransferDirection",
    "PspTransferStatus",
    "RateLimitError",
    "RayaClient",
    "RayaError",
    "RayaObject",
    "RayaResponse",
    "Reconciliation",
    "RequestOptions",
    "SignatureVerificationError",
    "Transfer",
    "TransferDirection",
    "TransferStatus",
    "UnprocessableEntityError",
    "User",
    "UserType",
    "Webhook",
    "WebhookSignature",
    "__version__",
    "api_base",
    "api_key",
    "app_info",
    "async_http_client",
    "http_client",
    "log",
    "max_network_retries",
    "set_app_info",
    "timeout",
]

"""Qué clase le toca a cada valor de ``object``. Lo que no está acá queda como RayaObject."""

from __future__ import annotations

from rayacash._balance import Balance
from rayacash._connect_order import ConnectOrder
from rayacash._connect_payout import ConnectPayout
from rayacash._dedicated_account import DedicatedAccount
from rayacash._dedicated_account_transfer import DedicatedAccountTransfer
from rayacash._event import Event
from rayacash._identity_verification import IdentityVerification
from rayacash._identity_verification_files import IdentityVerificationFiles
from rayacash._invoice import Invoice
from rayacash._list_object import ListObject
from rayacash._merchant import Merchant
from rayacash._oauth import OAuthToken
from rayacash._payment import Payment
from rayacash._payment_link import PaymentLink
from rayacash._product import Product
from rayacash._psp_balance import PspBalance, PspCustomerBalance
from rayacash._psp_customer import PspCustomer
from rayacash._psp_document_request import PspDocumentRequest
from rayacash._psp_transfer import PspTransfer
from rayacash._raya_object import RayaObject
from rayacash._reconciliation import Reconciliation
from rayacash._transfer import Transfer
from rayacash._user import User

# Las claves son el valor entero de ``object``, con el punto incluido: "connect.order",
# "connect.payout", "dedicated_account.transfer", "identity.verification",
# "identity.verification_files" y los cinco "psp.*" son una sola clave cada una (nada parte el
# nombre en "connect", "dedicated_account", "identity" o "psp" y el resto).
# "checkout" es el nombre de "connect.order" en la 1.1.0:
# los eventos de antes del cambio quedan guardados con ese body y se pueden reenviar.
OBJECT_CLASSES: dict[str, type[RayaObject]] = {
    "balance": Balance,
    "checkout": ConnectOrder,  # legacy (1.1.0)
    "connect.order": ConnectOrder,
    "connect.payout": ConnectPayout,
    # Una cuenta dedicada y una transferencia a una de ellas (esta, en los eventos y en el listed
    # de una conciliación).
    "dedicated_account": DedicatedAccount,
    "dedicated_account.transfer": DedicatedAccountTransfer,
    "event": Event,
    "identity.verification": IdentityVerification,
    "identity.verification_files": IdentityVerificationFiles,
    "invoice": Invoice,
    "list": ListObject,
    # Un merchant (cobrar a nombre de una empresa). El sub-objeto user.merchant no trae object: su
    # clase sigue siendo User.Merchant.
    "merchant": Merchant,
    "oauth_token": OAuthToken,
    "payment": Payment,
    # Un link de pago y lo que vende. Los ítems del link no traen object: son PaymentLink.Item.
    "payment_link": PaymentLink,
    "product": Product,
    "psp.balance": PspBalance,
    "psp.customer": PspCustomer,
    "psp.customer_balance": PspCustomerBalance,
    "psp.document_request": PspDocumentRequest,
    "psp.transfer": PspTransfer,
    # La respuesta de una conciliación (sin id). Su transfer (sin object) es
    # Reconciliation.Transfer y su listed, la clase de su object (Payment, Transfer o
    # DedicatedAccountTransfer).
    "reconciliation": Reconciliation,
    "transfer": Transfer,
    "user": User,
}

from __future__ import annotations

from typing import ClassVar

from typing_extensions import Literal

from rayacash._connect_order import ConnectOrder
from rayacash._dedicated_account import DedicatedAccount
from rayacash._dedicated_account_transfer import DedicatedAccountTransfer
from rayacash._identity_verification import IdentityVerification
from rayacash._invoice import Invoice
from rayacash._payment import Payment
from rayacash._psp_customer import PspCustomer
from rayacash._psp_document_request import PspDocumentRequest
from rayacash._psp_transfer import PspTransfer
from rayacash._raya_object import RayaObject
from rayacash._transfer import Transfer

#: Los tipos de evento que existen hoy. Pueden sumarse otros: tu código tiene que ignorarlos.
#: Los ``connect.order.*`` (Raya Connect) le llegan al dueño de la app; la cuenta conectada
#: recibe sus ``payment.*``. Los ``dedicated_account.*`` (cuentas dedicadas) avisan cuando creás o
#: se cierra una cuenta dedicada y cuando aceptamos o devolvemos una transferencia a una de
#: ellas (son el registro). Los ``identity.verification.*`` (Identidad) avisan cuando una
#: verificación llega a un estado final. Los ``invoice.*`` (Facturador) avisan cuando ARCA emitió
#: una factura tuya o la rechazó, o cuando no pudimos emitirla. Los ``psp.*`` (Raya PSP, solo con
#: Raya PSP aprobado) avisan los cambios de los clientes de tu empresa, sus transferencias y los
#: pedidos de documentación sobre ellos. Los ``checkout.*`` del final son legacy, sus nombres en la
#: 1.1.0: la API ya no los emite (solo vuelven si reenviás desde el dashboard un evento de antes
#: del cambio) y quedan acá para que el código escrito para la 1.1.0 siga tipando. Compará
#: ``event.type`` con los ``connect.order.*``.
EventType = Literal[
    "transfer.received",
    "transfer.sent",
    "transfer.failed",
    "payment.created",
    "payment.succeeded",
    "payment.failed",
    "payment.refunded",
    "dedicated_account.created",
    "dedicated_account.transfer_received",
    "dedicated_account.transfer_returned",
    "dedicated_account.closed",
    "connect.order.created",
    "connect.order.succeeded",
    "connect.order.failed",
    "connect.order.refunded",
    "identity.verification.verified",
    "identity.verification.declined",
    "identity.verification.expired",
    "identity.verification.canceled",
    "invoice.issued",
    "invoice.rejected",
    "invoice.failed",
    "psp.customer.activated",
    "psp.customer.updated",
    "psp.customer.failed",
    "psp.customer.rejected",
    "psp.customer.blocked",
    "psp.customer.unblocked",
    "psp.customer.closed",
    "psp.transfer.received",
    "psp.transfer.sent",
    "psp.transfer.failed",
    "psp.document_request.created",
    "psp.document_request.closed",
    "webhook.test",
    # Legacy (1.1.0): la API ya no los emite.
    "checkout.created",
    "checkout.succeeded",
    "checkout.failed",
    "checkout.refunded",
]


class Event(RayaObject):
    """Un evento de webhook. Armalo con ``rayacash.Webhook.construct_event(...)``.

    ``event.data.object`` es el ``Transfer``, el ``Payment``, la ``DedicatedAccount`` o la
    ``DedicatedAccountTransfer`` (cuentas dedicadas), el ``ConnectOrder``, la
    ``IdentityVerification`` (siempre con ``person`` en ``None``), la ``Invoice`` (Facturador) o, en
    Raya PSP, el ``PspCustomer``, el ``PspTransfer`` o el ``PspDocumentRequest``, tal como estaba
    cuando ocurrió el evento. ``webhook.test`` (el botón «Enviar evento de prueba») trae
    ``{"object": "test", …}``: respondé 2xx e ignoralo.

    ``livemode`` es ``False`` en los eventos de un sandbox y ``True`` en los de tu cuenta real.
    """

    OBJECT_NAME = "event"

    class Data(RayaObject):
        object: (
            Transfer
            | Payment
            | DedicatedAccount
            | DedicatedAccountTransfer
            | ConnectOrder
            | IdentityVerification
            | Invoice
            | PspCustomer
            | PspTransfer
            | PspDocumentRequest
            | RayaObject
        )

    _inner_class_types: ClassVar[dict[str, type[RayaObject]]] = {"data": Data}

    #: ``evt_…``: el mismo valor que el header ``Raya-Event-Id``. Procesá cada uno una vez.
    id: str
    object: Literal["event"]
    type: EventType
    #: Versión del formato del evento, por ahora ``"2026-10-23"``.
    api_version: str
    #: Cuándo ocurrió (ISO 8601 en UTC).
    created_at: str
    #: ``True`` en tu cuenta real y ``False`` en un sandbox. Un evento creado antes de que la API
    #: sumara este campo (un reintento o un reenvío desde el dashboard) no lo trae, y de antemano
    #: no sabés cuál es así: leelo siempre con ``event.get("livemode", True)`` (``event.livemode``
    #: levanta ``AttributeError`` si falta).
    livemode: bool
    data: Data

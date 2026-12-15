"""La conciliación: dónde está una transferencia que te hicieron, por su COELSA ID
(``reconciliation``).

Una ``Reconciliation`` no tiene ``id``: es la respuesta a una consulta y no se guarda nada.
``Reconciliation.Transfer`` (lo que informa la red de transferencias) no es ``rayacash.Transfer``:
adentro de la clase, ``Transfer`` es la anidada, y por eso acá la de la API se importa como
``_Transfer`` (para ``listed``).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from typing_extensions import Literal

from rayacash._dedicated_account_transfer import DedicatedAccountTransfer
from rayacash._payment import Payment
from rayacash._raya_object import RayaObject
from rayacash._request_options import RequestOptions
from rayacash._transfer import Transfer as _Transfer

if TYPE_CHECKING:
    from rayacash._reconciliation_service import ReconciliationService


def _service() -> ReconciliationService:
    from rayacash._global import default_requestor
    from rayacash._reconciliation_service import ReconciliationService

    return ReconciliationService(default_requestor())


class Reconciliation(RayaObject):
    """Dónde está una transferencia que te hicieron, por su COELSA ID: la respuesta de
    ``client.reconciliations.create(coelsa_id=...)``.

    Es solo una consulta: no acredita, no devuelve ni cambia nada, y no queda guardada (por eso no
    tiene ``id``). Lo que pasó está en ``status``: ``listed`` (ya la registramos: está en tus
    movimientos, en el objeto de ``listed``), ``received`` (la recibimos y el aviso está por
    llegar: esperá el webhook antes de entregar), ``returned`` (llegó, pero ningún pago la tomó y
    no suma a tu saldo; normalmente se la devolvemos automáticamente a quien la hizo),
    ``not_credited`` (no figura como acreditada), ``support`` (escribinos a soporte@raya.cash con
    el comprobante) o ``not_found`` (no hay una transferencia a tu cuenta con ese COELSA ID; no es
    un error). El detalle de cada uno está en ``client.reconciliations.create``.

    Nunca entregues con ``received``. En ``listed``, mirá el ``status`` del objeto: entregá solo con
    un ``Payment`` ``succeeded``, una ``Transfer`` ``completed`` o una ``DedicatedAccountTransfer``
    ``received``. Si ``listed`` es ``None``, no la des por cobrada: mirala en Transacciones, en el
    dashboard.

    ``transfer.payer_name`` (y los datos de quien pagó o transfirió en ``listed``) son datos
    personales: no los loguees (``print(reconciliation)`` los muestra).
    """

    OBJECT_NAME = "reconciliation"

    class Transfer(RayaObject):
        """La transferencia, como la informa la red de transferencias. No es una
        ``rayacash.Transfer``: no tiene ``id`` y trae solo estos tres datos."""

        #: Cuánto transfirieron, en pesos. ``None`` si no pudimos leer el importe.
        amount: float | None
        #: Cuándo la hicieron (ISO 8601 en UTC, como ``"2026-10-24T14:10:52Z"``), o ``None`` si no
        #: lo pudimos confirmar.
        created_at: str | None
        #: El titular de la cuenta desde la que transfirieron (hasta 120 caracteres), o ``None``.
        #: Es un dato personal: no lo loguees.
        payer_name: str | None

    class Returned(RayaObject):
        """En qué está la devolución de una transferencia que llegó, pero ningún pago tomó (solo
        en ``returned``). Normalmente se la devolvemos automáticamente a quien la hizo."""

        #: ``returning`` (se la estamos devolviendo), ``returned`` (se la devolvimos:
        #: ``returned_at`` dice cuándo), ``review`` (la estamos revisando antes de devolverla) o
        #: ``closed`` (no la devolvemos automáticamente: si tenés dudas, escribinos a
        #: soporte@raya.cash). Es un string abierto: pueden sumarse valores.
        status: str
        #: Por qué no se acreditó, si fue al CVU de un pago: ``no_payment`` (el CVU no
        #: esperaba ningún pago), ``expired_unpaid`` (llegó después del vencimiento del pago) o
        #: ``canceled``, ``paid``, ``failed`` o ``refunded`` (llegó cuando el pago ya estaba
        #: cancelado, pagado, fallido o reembolsado). ``None`` si no lo sabemos, y siempre en una
        #: cuenta dedicada. Es un string abierto: pueden sumarse valores.
        reason: str | None
        #: Cuándo se la devolvimos (ISO 8601 en UTC), solo si ``status`` es ``returned``; si no,
        #: ``None``.
        returned_at: str | None

    _inner_class_types: ClassVar[dict[str, type[RayaObject]]] = {
        "transfer": Transfer,
        "returned": Returned,
    }

    object: Literal["reconciliation"]
    #: El COELSA ID que consultaste, sin espacios y en mayúsculas: 22 letras y números.
    coelsa_id: str
    #: ``listed``, ``received``, ``returned``, ``not_credited``, ``support`` o ``not_found``. Es un
    #: string abierto: pueden sumarse valores.
    status: str
    #: A dónde fue. ``account`` es tu CVU: un depósito en tu cuenta (o, ya registrada, una
    #: transferencia al CVU de un cliente tuyo de Raya PSP). ``payment`` es el CVU de un pago tuyo:
    #: de la API, de un link de pago, de Raya.js o de Raya Connect a tu nombre.
    #: ``dedicated_account`` es una de tus cuentas dedicadas. ``None`` solo en ``not_found``. Es un
    #: string abierto: pueden sumarse valores.
    destination: str | None
    #: El CVU de la cuenta dedicada a la que fue, si ``destination`` es ``dedicated_account``
    #: (en cualquier ``status``); si no, ``None``.
    dedicated_account: str | None
    #: Lo que informa la red de transferencias, solo en ``received``, ``returned``,
    #: ``not_credited`` y ``support``; si no, ``None``.
    transfer: Transfer | None
    #: Solo en ``listed``: el objeto de la API donde ya está registrada, con la clase que le toca
    #: por su ``object``: un ``Payment`` (como el de ``payments.retrieve``), una ``Transfer`` (un
    #: depósito a tu CVU, como el de ``transfers.retrieve``) o una ``DedicatedAccountTransfer``
    #: (como la de sus eventos). Antes de entregar, mirá su ``status``: un pago ``failed`` o
    #: ``refunded``, o una transferencia ``returned``, no suman a tu saldo. ``None`` en los demás
    #: estados y, también en ``listed``, lo que no tiene un objeto en esta API (por ejemplo, un pago
    #: de la integración anterior, o una transferencia a una cuenta dedicada que no aceptamos y
    #: todavía estamos devolviendo).
    listed: Payment | _Transfer | DedicatedAccountTransfer | None
    #: Solo en ``returned``: en qué está la devolución. Si no, ``None``.
    returned: Returned | None

    # --- Estilo global (rayacash.Reconciliation.*); ver ReconciliationService. --------------

    @classmethod
    def create(cls, *, coelsa_id: str, options: RequestOptions | None = None) -> Reconciliation:
        """Consulta una transferencia por su COELSA ID con tu clave secreta en
        ``rayacash.api_key`` (o en ``options["api_key"]``). Ver
        ``client.reconciliations.create``."""
        return _service().create(coelsa_id=coelsa_id, options=options)

    @classmethod
    async def create_async(
        cls, *, coelsa_id: str, options: RequestOptions | None = None
    ) -> Reconciliation:
        return await _service().create_async(coelsa_id=coelsa_id, options=options)

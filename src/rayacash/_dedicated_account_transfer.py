"""Las transferencias a una cuenta dedicada (``dedicated_account.transfer``): en los eventos y en
el ``listed`` de una conciliación."""

from __future__ import annotations

from typing import ClassVar

from typing_extensions import Literal

from rayacash._raya_object import RayaObject


class DedicatedAccountTransfer(RayaObject):
    """Una transferencia que llegó al CVU (o al alias) de una de tus cuentas dedicadas.

    ``received`` si la aceptamos: se sumó a tu saldo como un cobro y te avisamos con el webhook
    ``dedicated_account.transfer_received``. ``returned`` si se la devolvimos a quien la hizo:
    webhook ``dedicated_account.transfer_returned``, con el motivo en ``return_reason``. Llega en
    los eventos y en el ``listed`` de una conciliación (``client.reconciliations.create``, con su
    COELSA ID, que es su ``reference``): la API no tiene un endpoint para leerla por su ``id`` ni
    un listado, así que los webhooks son el registro de lo que aceptamos y devolvemos. Un evento
    puede llegar más de una vez: deduplicá la transferencia por su ``id`` (``dat_…``). Si alguien
    te dice que transfirió a una cuenta dedicada, consultala con ``client.reconciliations.create``
    (ahí está qué quiere decir cada resultado). Si no tenés su COELSA ID y no tenés su evento,
    escribinos a soporte@raya.cash con el CVU, la fecha y el monto.
    """

    OBJECT_NAME = "dedicated_account.transfer"

    class Payer(RayaObject):
        """Quién transfirió, con los datos que informa su entidad. Son datos personales: no los
        loguees."""

        name: str | None
        tax_id: str | None
        #: CBU o CVU de origen.
        account: str | None

    _inner_class_types: ClassVar[dict[str, type[RayaObject]]] = {"payer": Payer}
    _plain_fields: ClassVar[frozenset[str]] = frozenset({"metadata"})

    #: ``dat_`` y 24 letras o números: la clave para deduplicar.
    id: str
    object: Literal["dedicated_account.transfer"]
    #: El CVU de la cuenta dedicada (su ``cvu``).
    dedicated_account: str
    #: ``received`` (la aceptamos) o ``returned`` (la devolvimos). Es un string abierto: pueden
    #: sumarse valores.
    status: str
    #: Cuánto transfirieron, en pesos. ``None`` solo si no pudimos leer el importe.
    amount: float | None
    #: Siempre ``"ARS"``.
    currency: str
    #: Quién transfirió (cada dato puede ser ``None``), o ``None``.
    payer: Payer | None
    #: El identificador en la red de transferencias, para rastrearla con la otra entidad. Es
    #: ``None`` si vino desde una cuenta de Raya.
    reference: str | None
    #: El ``external_reference`` de la cuenta (no cambia nunca).
    external_reference: str | None
    #: La ``metadata`` de la cuenta, como un dict común (no cambia nunca).
    metadata: dict[str, str]
    #: Por qué se la devolvimos: ``amount_mismatch`` (otro monto que el de la cuenta),
    #: ``account_closed`` (la cuenta estaba cerrada), ``account_unavailable`` (tu cuenta de Raya
    #: no podía recibir en ese momento) o ``amount_not_supported`` (más de 99999999.99 o un
    #: importe que no pudimos leer). ``None`` si la aceptamos. Es un string abierto: pueden
    #: sumarse valores.
    return_reason: str | None
    #: Cuándo la procesamos (ISO 8601 en UTC).
    created_at: str
    #: Cuándo salió la devolución (ISO 8601 en UTC), o ``None``.
    returned_at: str | None

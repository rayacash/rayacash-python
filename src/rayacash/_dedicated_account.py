"""Las cuentas dedicadas: un CVU fijo, solo para un cliente que te paga (``dedicated_account``).

Una ``DedicatedAccount`` no tiene ``id``: la identifica su ``cvu`` (con vencimiento, también su
``created_at``). ``DedicatedAccount.close(cvu)`` desde la clase y ``account.close()`` desde una
cuenta la cierran; ``RayaClient.close()`` es otra cosa: cierra las conexiones del cliente.
"""

from __future__ import annotations

from collections.abc import Coroutine, Mapping
from typing import (
    TYPE_CHECKING,
    Any,
    ClassVar,
    overload,
)

from typing_extensions import Literal, Protocol

from rayacash._encoding import Amount
from rayacash._raya_object import RayaObject
from rayacash._request_options import RequestOptions

if TYPE_CHECKING:
    from rayacash._dedicated_account_service import DedicatedAccountService


def _service(account: RayaObject | None = None) -> DedicatedAccountService:
    from rayacash._dedicated_account_service import DedicatedAccountService
    from rayacash._global import default_requestor

    requestor = account._resolve_requestor() if account is not None else default_requestor()
    return DedicatedAccountService(requestor)


def _account_cvu(account: RayaObject) -> str:
    cvu = account.get("cvu")
    if not isinstance(cvu, str) or not cvu:
        raise ValueError("Esta DedicatedAccount no tiene cvu: no se puede cerrar.")
    return cvu


class _CloseByCvu(Protocol):
    def __call__(
        self,
        cvu: str,
        *,
        idempotency_key: str | None = ...,
        options: RequestOptions | None = ...,
    ) -> DedicatedAccount: ...


class _CloseSelf(Protocol):
    def __call__(
        self, *, idempotency_key: str | None = ..., options: RequestOptions | None = ...
    ) -> DedicatedAccount: ...


class _CloseByCvuAsync(Protocol):
    def __call__(
        self,
        cvu: str,
        *,
        idempotency_key: str | None = ...,
        options: RequestOptions | None = ...,
    ) -> Coroutine[Any, Any, DedicatedAccount]: ...


class _CloseSelfAsync(Protocol):
    def __call__(
        self, *, idempotency_key: str | None = ..., options: RequestOptions | None = ...
    ) -> Coroutine[Any, Any, DedicatedAccount]: ...


class _CloseMethod:
    """``DedicatedAccount.close(cvu)`` desde la clase y ``account.close()`` desde una cuenta, con
    el ``RayaClient`` del que vino."""

    @overload
    def __get__(self, account: None, owner: type | None = None) -> _CloseByCvu: ...

    @overload
    def __get__(self, account: DedicatedAccount, owner: type | None = None) -> _CloseSelf: ...

    def __get__(
        self, account: DedicatedAccount | None, owner: type | None = None
    ) -> _CloseByCvu | _CloseSelf:
        if account is None:

            def close_by_cvu(
                cvu: str,
                *,
                idempotency_key: str | None = None,
                options: RequestOptions | None = None,
            ) -> DedicatedAccount:
                return _service().close(cvu, idempotency_key=idempotency_key, options=options)

            return close_by_cvu

        def close(
            *, idempotency_key: str | None = None, options: RequestOptions | None = None
        ) -> DedicatedAccount:
            return _service(account).close(
                _account_cvu(account), idempotency_key=idempotency_key, options=options
            )

        return close


class _CloseAsyncMethod:
    """Como ``_CloseMethod``, para asyncio (``close_async``)."""

    @overload
    def __get__(self, account: None, owner: type | None = None) -> _CloseByCvuAsync: ...

    @overload
    def __get__(self, account: DedicatedAccount, owner: type | None = None) -> _CloseSelfAsync: ...

    def __get__(
        self, account: DedicatedAccount | None, owner: type | None = None
    ) -> _CloseByCvuAsync | _CloseSelfAsync:
        if account is None:

            async def close_by_cvu(
                cvu: str,
                *,
                idempotency_key: str | None = None,
                options: RequestOptions | None = None,
            ) -> DedicatedAccount:
                return await _service().close_async(
                    cvu, idempotency_key=idempotency_key, options=options
                )

            return close_by_cvu

        async def close(
            *, idempotency_key: str | None = None, options: RequestOptions | None = None
        ) -> DedicatedAccount:
            return await _service(account).close_async(
                _account_cvu(account), idempotency_key=idempotency_key, options=options
            )

        return close


class DedicatedAccount(RayaObject):
    """Una cuenta dedicada: un CVU solo para un cliente que te paga, con su alias.

    La creás con ``client.dedicated_accounts.create(...)`` y le mostrás a tu cliente ``cvu`` y
    ``alias``. Toda transferencia que llega a una cuenta ``active`` (si tiene ``amount``, por
    exactamente ese monto) se suma a tu saldo como un cobro y te avisamos con el webhook
    ``dedicated_account.transfer_received``; la que no aceptamos se la devolvemos a quien la hizo
    y te avisamos con ``dedicated_account.transfer_returned`` (si no se puede devolver, la
    resolvemos por soporte). Una de un solo uso (``single_use``) acepta una sola transferencia:
    con la primera que aceptamos, la cerramos sola (``closed_by == "single_use"``).

    No tiene ``id``: la identifica su ``cvu`` (con vencimiento, también su ``created_at``). Es el
    mismo objeto que llega en los webhooks ``dedicated_account.created`` y
    ``dedicated_account.closed``: esos eventos, deduplicalos por ``event.id``.
    """

    OBJECT_NAME = "dedicated_account"

    _plain_fields: ClassVar[frozenset[str]] = frozenset({"metadata"})

    #: El CVU: 22 dígitos, como texto. No se reusa, tampoco después de cerrarla, salvo que tu
    #: negocio tenga vencimiento: después de ``expires_at`` puede pasar a otra cuenta tuya. Con
    #: vencimiento, una cuenta la identifican su ``cvu`` y su ``created_at``.
    cvu: str
    object: Literal["dedicated_account"]
    #: El alias del CVU, en minúsculas: el que pediste o uno que generamos. ``None`` solo si no
    #: pediste uno y no lo pudimos registrar (mostrá solo el CVU). No se reusa, tampoco después
    #: de cerrarla, salvo que tu negocio tenga vencimiento: después de ``expires_at`` puede pasar
    #: a otra cuenta tuya.
    alias: str | None
    #: El titular que ve quien transfiere: tu nombre comercial cuando creaste la cuenta. No
    #: cambia después.
    holder_name: str
    #: ``active`` (recibe) o ``closed`` (cerrada: lo que llega se devuelve). Es un string abierto:
    #: pueden sumarse valores.
    status: str
    #: El único monto que acepta, en pesos, o ``None`` si acepta cualquier monto.
    amount: float | None
    #: ``True`` si es de un solo uso: con la primera transferencia que aceptamos, la cerramos sola
    #: (``closed_by`` en ``single_use``). ``False`` si recibe hasta que se cierra.
    single_use: bool
    #: Siempre ``"ARS"``.
    currency: str
    #: Tu descripción de la cuenta, o ``None``.
    description: str | None
    #: Tu identificador (por ejemplo, el de tu cliente), o ``None``. También viene en los eventos
    #: de sus transferencias.
    external_reference: str | None
    #: Tus pares clave-valor (un dict común). ``{}`` si no mandaste ninguno. También vienen en los
    #: eventos de sus transferencias.
    metadata: dict[str, str]
    #: Cuándo la creaste (ISO 8601 en UTC), como ``"2026-10-24T13:05:12Z"``.
    created_at: str
    #: Hasta cuándo el CVU es de esta cuenta (ISO 8601 en UTC), si tu negocio tiene vencimiento;
    #: ``None`` si no (también en las que creás con ``alias``, que no vencen). Si a esa hora sigue
    #: ``active``, la cerramos, con ``closed_by`` en ``expired``. Después, su CVU y su alias pueden
    #: pasar a otra cuenta tuya que crees sin ``alias``. Puede cambiar, si cambia el vencimiento de
    #: tu negocio: el vigente es el que devuelve ``retrieve()``. Un evento de antes de que la API
    #: sumara este campo no lo trae: leelo con ``account.get("expires_at")``.
    expires_at: str | None
    #: Cuándo se cerró (ISO 8601 en UTC), o ``None``.
    closed_at: str | None
    #: Quién la cerró: ``account`` (vos), ``raya`` (nosotros), ``single_use`` (era de un solo uso
    #: y aceptamos su transferencia) o ``expired`` (venció: seguía ``active`` a su ``expires_at`` y
    #: la cerramos). ``None`` si está ``active``. Es un string abierto: pueden sumarse valores.
    closed_by: str | None

    #: La cierra para siempre: ``DedicatedAccount.close(cvu)`` o ``account.close()``. Si ya venció,
    #: no la cierres por su CVU: cerrarías la que hoy lo tiene.
    close = _CloseMethod()
    close_async = _CloseAsyncMethod()

    # --- Estilo global (rayacash.DedicatedAccount.*); ver DedicatedAccountService. ----------

    @classmethod
    def create(
        cls,
        *,
        alias: str | None = None,
        amount: Amount | None = None,
        single_use: bool | None = None,
        description: str | None = None,
        external_reference: str | None = None,
        metadata: Mapping[str, str] | None = None,
        idempotency_key: str | None = None,
        options: RequestOptions | None = None,
    ) -> DedicatedAccount:
        """Crea una cuenta dedicada con tu clave secreta en ``rayacash.api_key`` (o en
        ``options["api_key"]``). Puede tardar hasta ~45 s. Ver
        ``client.dedicated_accounts.create``."""
        return _service().create(
            alias=alias,
            amount=amount,
            single_use=single_use,
            description=description,
            external_reference=external_reference,
            metadata=metadata,
            idempotency_key=idempotency_key,
            options=options,
        )

    @classmethod
    async def create_async(
        cls,
        *,
        alias: str | None = None,
        amount: Amount | None = None,
        single_use: bool | None = None,
        description: str | None = None,
        external_reference: str | None = None,
        metadata: Mapping[str, str] | None = None,
        idempotency_key: str | None = None,
        options: RequestOptions | None = None,
    ) -> DedicatedAccount:
        return await _service().create_async(
            alias=alias,
            amount=amount,
            single_use=single_use,
            description=description,
            external_reference=external_reference,
            metadata=metadata,
            idempotency_key=idempotency_key,
            options=options,
        )

    @classmethod
    def retrieve(cls, cvu: str, *, options: RequestOptions | None = None) -> DedicatedAccount:
        return _service().retrieve(cvu, options=options)

    @classmethod
    async def retrieve_async(
        cls, cvu: str, *, options: RequestOptions | None = None
    ) -> DedicatedAccount:
        return await _service().retrieve_async(cvu, options=options)

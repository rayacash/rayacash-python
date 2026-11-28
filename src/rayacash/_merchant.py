"""Los merchants: las empresas a cuyo nombre cobrás, cada una con su descriptor (``merchant``).

Un ``Merchant`` es un ``dict`` (como todo ``RayaObject``): ``merchant.update`` es
``dict.update``. Por eso, en el estilo global, ``client.payments.merchants.update`` se llama
``modify``: ``rayacash.Merchant.modify(merchant_id, …)`` desde la clase y ``merchant.modify(…)``
desde un merchant.
"""

from __future__ import annotations

from collections.abc import Coroutine
from typing import (
    TYPE_CHECKING,
    Any,
    overload,
)

from typing_extensions import Literal, Protocol

from rayacash._raya_object import RayaObject
from rayacash._request_options import RequestOptions

if TYPE_CHECKING:
    from rayacash._list_object import ListObject
    from rayacash._merchant_service import MerchantService

MerchantStatus = Literal["active", "inactive"]
#: Quién lo desactivó: ``account`` (vos) o ``raya`` (nosotros).
MerchantDeactivatedBy = Literal["account", "raya"]
#: Las acciones sobre un merchant: ``POST /v1/payments/merchants/:id/<acción>``, sin body.
MerchantAction = Literal["deactivate", "reactivate"]

_VERBS: dict[str, str] = {
    "modify": "actualizar",
    "deactivate": "desactivar",
    "reactivate": "reactivar",
}


def _service(merchant: RayaObject | None = None) -> MerchantService:
    from rayacash._global import default_requestor
    from rayacash._merchant_service import MerchantService

    requestor = merchant._resolve_requestor() if merchant is not None else default_requestor()
    return MerchantService(requestor)


def _merchant_id(merchant: RayaObject, verb: str) -> str:
    merchant_id = merchant.get("id")
    if not isinstance(merchant_id, str) or not merchant_id:
        raise ValueError(f"Este Merchant no tiene id: no se puede {verb}.")
    return merchant_id


class _ModifyById(Protocol):
    def __call__(
        self,
        merchant_id: str,
        *,
        name: str | None = ...,
        descriptor: str | None = ...,
        idempotency_key: str | None = ...,
        options: RequestOptions | None = ...,
    ) -> Merchant: ...


class _ModifySelf(Protocol):
    def __call__(
        self,
        *,
        name: str | None = ...,
        descriptor: str | None = ...,
        idempotency_key: str | None = ...,
        options: RequestOptions | None = ...,
    ) -> Merchant: ...


class _ModifyByIdAsync(Protocol):
    def __call__(
        self,
        merchant_id: str,
        *,
        name: str | None = ...,
        descriptor: str | None = ...,
        idempotency_key: str | None = ...,
        options: RequestOptions | None = ...,
    ) -> Coroutine[Any, Any, Merchant]: ...


class _ModifySelfAsync(Protocol):
    def __call__(
        self,
        *,
        name: str | None = ...,
        descriptor: str | None = ...,
        idempotency_key: str | None = ...,
        options: RequestOptions | None = ...,
    ) -> Coroutine[Any, Any, Merchant]: ...


class _ActionById(Protocol):
    def __call__(
        self,
        merchant_id: str,
        *,
        idempotency_key: str | None = ...,
        options: RequestOptions | None = ...,
    ) -> Merchant: ...


class _ActionSelf(Protocol):
    def __call__(
        self, *, idempotency_key: str | None = ..., options: RequestOptions | None = ...
    ) -> Merchant: ...


class _ActionByIdAsync(Protocol):
    def __call__(
        self,
        merchant_id: str,
        *,
        idempotency_key: str | None = ...,
        options: RequestOptions | None = ...,
    ) -> Coroutine[Any, Any, Merchant]: ...


class _ActionSelfAsync(Protocol):
    def __call__(
        self, *, idempotency_key: str | None = ..., options: RequestOptions | None = ...
    ) -> Coroutine[Any, Any, Merchant]: ...


class _ModifyMethod:
    """``client.payments.merchants.update`` en el estilo global, con dos formas:
    ``Merchant.modify(merchant_id, …)`` desde la clase y ``merchant.modify(…)`` desde un merchant,
    con el ``RayaClient`` del que vino. No se llama ``update``: en un ``dict`` es
    ``dict.update``."""

    @overload
    def __get__(self, merchant: None, owner: type | None = None) -> _ModifyById: ...

    @overload
    def __get__(self, merchant: Merchant, owner: type | None = None) -> _ModifySelf: ...

    def __get__(
        self, merchant: Merchant | None, owner: type | None = None
    ) -> _ModifyById | _ModifySelf:
        if merchant is None:

            def modify_by_id(
                merchant_id: str,
                *,
                name: str | None = None,
                descriptor: str | None = None,
                idempotency_key: str | None = None,
                options: RequestOptions | None = None,
            ) -> Merchant:
                return _service().update(
                    merchant_id,
                    name=name,
                    descriptor=descriptor,
                    idempotency_key=idempotency_key,
                    options=options,
                )

            return modify_by_id

        def modify(
            *,
            name: str | None = None,
            descriptor: str | None = None,
            idempotency_key: str | None = None,
            options: RequestOptions | None = None,
        ) -> Merchant:
            return _service(merchant).update(
                _merchant_id(merchant, _VERBS["modify"]),
                name=name,
                descriptor=descriptor,
                idempotency_key=idempotency_key,
                options=options,
            )

        return modify


class _ModifyAsyncMethod:
    """Como ``_ModifyMethod``, para asyncio (``modify_async``)."""

    @overload
    def __get__(self, merchant: None, owner: type | None = None) -> _ModifyByIdAsync: ...

    @overload
    def __get__(self, merchant: Merchant, owner: type | None = None) -> _ModifySelfAsync: ...

    def __get__(
        self, merchant: Merchant | None, owner: type | None = None
    ) -> _ModifyByIdAsync | _ModifySelfAsync:
        if merchant is None:

            async def modify_by_id(
                merchant_id: str,
                *,
                name: str | None = None,
                descriptor: str | None = None,
                idempotency_key: str | None = None,
                options: RequestOptions | None = None,
            ) -> Merchant:
                return await _service().update_async(
                    merchant_id,
                    name=name,
                    descriptor=descriptor,
                    idempotency_key=idempotency_key,
                    options=options,
                )

            return modify_by_id

        async def modify(
            *,
            name: str | None = None,
            descriptor: str | None = None,
            idempotency_key: str | None = None,
            options: RequestOptions | None = None,
        ) -> Merchant:
            return await _service(merchant).update_async(
                _merchant_id(merchant, _VERBS["modify"]),
                name=name,
                descriptor=descriptor,
                idempotency_key=idempotency_key,
                options=options,
            )

        return modify


class _MerchantActionMethod:
    """Una acción con dos formas, como ``PspCustomer.block``:
    ``Merchant.deactivate(merchant_id)`` desde la clase y ``merchant.deactivate()`` desde un
    merchant, con el ``RayaClient`` del que vino."""

    def __init__(self, action: MerchantAction) -> None:
        self._action: MerchantAction = action

    @overload
    def __get__(self, merchant: None, owner: type | None = None) -> _ActionById: ...

    @overload
    def __get__(self, merchant: Merchant, owner: type | None = None) -> _ActionSelf: ...

    def __get__(
        self, merchant: Merchant | None, owner: type | None = None
    ) -> _ActionById | _ActionSelf:
        action = self._action
        if merchant is None:

            def action_by_id(
                merchant_id: str,
                *,
                idempotency_key: str | None = None,
                options: RequestOptions | None = None,
            ) -> Merchant:
                return _service()._action(action, merchant_id, idempotency_key, options)

            return action_by_id

        def action_on_merchant(
            *, idempotency_key: str | None = None, options: RequestOptions | None = None
        ) -> Merchant:
            return _service(merchant)._action(
                action, _merchant_id(merchant, _VERBS[action]), idempotency_key, options
            )

        return action_on_merchant


class _MerchantActionAsyncMethod:
    """Como ``_MerchantActionMethod``, para asyncio (``deactivate_async`` y
    ``reactivate_async``)."""

    def __init__(self, action: MerchantAction) -> None:
        self._action: MerchantAction = action

    @overload
    def __get__(self, merchant: None, owner: type | None = None) -> _ActionByIdAsync: ...

    @overload
    def __get__(self, merchant: Merchant, owner: type | None = None) -> _ActionSelfAsync: ...

    def __get__(
        self, merchant: Merchant | None, owner: type | None = None
    ) -> _ActionByIdAsync | _ActionSelfAsync:
        action = self._action
        if merchant is None:

            async def action_by_id(
                merchant_id: str,
                *,
                idempotency_key: str | None = None,
                options: RequestOptions | None = None,
            ) -> Merchant:
                return await _service()._action_async(action, merchant_id, idempotency_key, options)

            return action_by_id

        async def action_on_merchant(
            *, idempotency_key: str | None = None, options: RequestOptions | None = None
        ) -> Merchant:
            return await _service(merchant)._action_async(
                action, _merchant_id(merchant, _VERBS[action]), idempotency_key, options
            )

        return action_on_merchant


class Merchant(RayaObject):
    """Un merchant: una empresa a cuyo nombre cobrás, con su descriptor.

    Lo das de alta con ``client.payments.merchants.create(...)`` y le cobrás con
    ``client.payments.create(..., merchant=merchant.id)``: el CVU del pago sale a nombre de su
    ``descriptor``, que es lo que ve quien paga en su banco o billetera y en la página de pago. La
    plata se acredita en tu cuenta, como la de cualquier pago.

    Como es un ``dict``, ``merchant.update`` es ``dict.update``: para cambiar su nombre o su
    descriptor, ``merchant.modify(...)`` o ``client.payments.merchants.update(...)``.
    """

    OBJECT_NAME = "merchant"

    #: ``mch_`` y 24 letras o números.
    id: str
    object: Literal["merchant"]
    #: El nombre de la empresa, tal como lo mandaste.
    name: str
    #: El nombre que ve quien paga, en mayúsculas y sin tildes: de 3 a 40 caracteres.
    descriptor: str
    #: Su CUIL o CUIT: 11 dígitos, sin guiones.
    tax_id: str
    #: ``active`` (le podés cobrar) o ``inactive`` (desactivado: un pago nuevo a su nombre da
    #: ``MERCHANT_STATUS_CONFLICT``). Pueden sumarse valores.
    status: MerchantStatus
    #: Quién lo desactivó: ``account`` (vos) o ``raya`` (nosotros: no lo podés reactivar ni
    #: actualizar). ``None`` si está ``active``.
    deactivated_by: MerchantDeactivatedBy | None
    #: Cuándo lo creaste (ISO 8601 en UTC), como ``"2026-11-27T14:00:00Z"``.
    created_at: str

    #: Cambia su nombre o su descriptor (``client.payments.merchants.update``):
    #: ``Merchant.modify(merchant_id, …)`` o ``merchant.modify(…)``.
    modify = _ModifyMethod()
    modify_async = _ModifyAsyncMethod()
    #: Lo desactiva: ``Merchant.deactivate(merchant_id)`` o ``merchant.deactivate()``.
    deactivate = _MerchantActionMethod("deactivate")
    deactivate_async = _MerchantActionAsyncMethod("deactivate")
    #: Lo reactiva, si lo desactivaste vos: ``Merchant.reactivate(merchant_id)`` o
    #: ``merchant.reactivate()``.
    reactivate = _MerchantActionMethod("reactivate")
    reactivate_async = _MerchantActionAsyncMethod("reactivate")

    # --- Estilo global (rayacash.Merchant.*); ver MerchantService para el detalle. ----------

    @classmethod
    def create(
        cls,
        *,
        name: str,
        descriptor: str,
        tax_id: str,
        idempotency_key: str | None = None,
        options: RequestOptions | None = None,
    ) -> Merchant:
        """Da de alta un merchant con tu clave secreta en ``rayacash.api_key`` (o en
        ``options["api_key"]``). Ver ``client.payments.merchants.create``."""
        return _service().create(
            name=name,
            descriptor=descriptor,
            tax_id=tax_id,
            idempotency_key=idempotency_key,
            options=options,
        )

    @classmethod
    async def create_async(
        cls,
        *,
        name: str,
        descriptor: str,
        tax_id: str,
        idempotency_key: str | None = None,
        options: RequestOptions | None = None,
    ) -> Merchant:
        return await _service().create_async(
            name=name,
            descriptor=descriptor,
            tax_id=tax_id,
            idempotency_key=idempotency_key,
            options=options,
        )

    @classmethod
    def retrieve(cls, merchant_id: str, *, options: RequestOptions | None = None) -> Merchant:
        return _service().retrieve(merchant_id, options=options)

    @classmethod
    async def retrieve_async(
        cls, merchant_id: str, *, options: RequestOptions | None = None
    ) -> Merchant:
        return await _service().retrieve_async(merchant_id, options=options)

    @classmethod
    def list(
        cls,
        *,
        status: MerchantStatus | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        options: RequestOptions | None = None,
    ) -> ListObject[Merchant]:
        return _service().list(status=status, limit=limit, cursor=cursor, options=options)

    @classmethod
    async def list_async(
        cls,
        *,
        status: MerchantStatus | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        options: RequestOptions | None = None,
    ) -> ListObject[Merchant]:
        return await _service().list_async(
            status=status, limit=limit, cursor=cursor, options=options
        )

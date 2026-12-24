"""Los links de pago: una página para cobrar, que compartís con un link (``payment_link``).

Un ``PaymentLink`` es un ``dict`` (como todo ``RayaObject``), con dos nombres que ya son de
``dict``: ``link.update`` es ``dict.update`` y ``link.items`` es ``dict.items``. Por eso, en el
estilo global, ``client.payment_links.update`` se llama ``modify``
(``rayacash.PaymentLink.modify(payment_link_id, …)`` desde la clase y ``link.modify(…)`` desde un
link) y los ítems se leen con ``link["items"]``.
"""

from __future__ import annotations

from collections.abc import Coroutine, Mapping, Sequence
from typing import (
    TYPE_CHECKING,
    Any,
    ClassVar,
    overload,
)

from typing_extensions import Literal, Protocol

from rayacash._raya_object import RayaObject
from rayacash._request_options import RequestOptions

if TYPE_CHECKING:
    from rayacash._list_object import ListObject
    from rayacash._payment import Payment, PaymentStatus
    from rayacash._payment_link_service import PaymentLinkService

PaymentLinkStatus = Literal["active", "inactive"]


def _service(link: RayaObject | None = None) -> PaymentLinkService:
    from rayacash._global import default_requestor
    from rayacash._payment_link_service import PaymentLinkService

    requestor = link._resolve_requestor() if link is not None else default_requestor()
    return PaymentLinkService(requestor)


def _payment_link_id(link: RayaObject, problem: str) -> str:
    payment_link_id = link.get("id")
    if not isinstance(payment_link_id, str) or not payment_link_id:
        raise ValueError(f"Este PaymentLink no tiene id: {problem}.")
    return payment_link_id


class _ModifyById(Protocol):
    def __call__(
        self,
        payment_link_id: str,
        *,
        title: str | None = ...,
        max_quantity: int | None = ...,
        max_payments: int | Literal[""] | None = ...,
        collect: Mapping[str, bool] | None = ...,
        after_payment: Mapping[str, str] | None = ...,
        status: PaymentLinkStatus | None = ...,
        idempotency_key: str | None = ...,
        options: RequestOptions | None = ...,
    ) -> PaymentLink: ...


class _ModifySelf(Protocol):
    def __call__(
        self,
        *,
        title: str | None = ...,
        max_quantity: int | None = ...,
        max_payments: int | Literal[""] | None = ...,
        collect: Mapping[str, bool] | None = ...,
        after_payment: Mapping[str, str] | None = ...,
        status: PaymentLinkStatus | None = ...,
        idempotency_key: str | None = ...,
        options: RequestOptions | None = ...,
    ) -> PaymentLink: ...


class _ModifyByIdAsync(Protocol):
    def __call__(
        self,
        payment_link_id: str,
        *,
        title: str | None = ...,
        max_quantity: int | None = ...,
        max_payments: int | Literal[""] | None = ...,
        collect: Mapping[str, bool] | None = ...,
        after_payment: Mapping[str, str] | None = ...,
        status: PaymentLinkStatus | None = ...,
        idempotency_key: str | None = ...,
        options: RequestOptions | None = ...,
    ) -> Coroutine[Any, Any, PaymentLink]: ...


class _ModifySelfAsync(Protocol):
    def __call__(
        self,
        *,
        title: str | None = ...,
        max_quantity: int | None = ...,
        max_payments: int | Literal[""] | None = ...,
        collect: Mapping[str, bool] | None = ...,
        after_payment: Mapping[str, str] | None = ...,
        status: PaymentLinkStatus | None = ...,
        idempotency_key: str | None = ...,
        options: RequestOptions | None = ...,
    ) -> Coroutine[Any, Any, PaymentLink]: ...


class _DeleteById(Protocol):
    def __call__(
        self, payment_link_id: str, *, options: RequestOptions | None = ...
    ) -> PaymentLink: ...


class _DeleteSelf(Protocol):
    def __call__(self, *, options: RequestOptions | None = ...) -> PaymentLink: ...


class _DeleteByIdAsync(Protocol):
    def __call__(
        self, payment_link_id: str, *, options: RequestOptions | None = ...
    ) -> Coroutine[Any, Any, PaymentLink]: ...


class _DeleteSelfAsync(Protocol):
    def __call__(
        self, *, options: RequestOptions | None = ...
    ) -> Coroutine[Any, Any, PaymentLink]: ...


class _ListPaymentsById(Protocol):
    def __call__(
        self,
        payment_link_id: str,
        *,
        status: PaymentStatus | None = ...,
        limit: int | None = ...,
        cursor: str | None = ...,
        options: RequestOptions | None = ...,
    ) -> ListObject[Payment]: ...


class _ListPaymentsSelf(Protocol):
    def __call__(
        self,
        *,
        status: PaymentStatus | None = ...,
        limit: int | None = ...,
        cursor: str | None = ...,
        options: RequestOptions | None = ...,
    ) -> ListObject[Payment]: ...


class _ListPaymentsByIdAsync(Protocol):
    def __call__(
        self,
        payment_link_id: str,
        *,
        status: PaymentStatus | None = ...,
        limit: int | None = ...,
        cursor: str | None = ...,
        options: RequestOptions | None = ...,
    ) -> Coroutine[Any, Any, ListObject[Payment]]: ...


class _ListPaymentsSelfAsync(Protocol):
    def __call__(
        self,
        *,
        status: PaymentStatus | None = ...,
        limit: int | None = ...,
        cursor: str | None = ...,
        options: RequestOptions | None = ...,
    ) -> Coroutine[Any, Any, ListObject[Payment]]: ...


class _ModifyMethod:
    """``client.payment_links.update`` en el estilo global, con dos formas:
    ``PaymentLink.modify(payment_link_id, …)`` desde la clase y ``link.modify(…)`` desde un link,
    con el ``RayaClient`` del que vino. No se llama ``update``: en un ``dict`` es
    ``dict.update``."""

    @overload
    def __get__(self, link: None, owner: type | None = None) -> _ModifyById: ...

    @overload
    def __get__(self, link: PaymentLink, owner: type | None = None) -> _ModifySelf: ...

    def __get__(
        self, link: PaymentLink | None, owner: type | None = None
    ) -> _ModifyById | _ModifySelf:
        if link is None:

            def modify_by_id(
                payment_link_id: str,
                *,
                title: str | None = None,
                max_quantity: int | None = None,
                max_payments: int | Literal[""] | None = None,
                collect: Mapping[str, bool] | None = None,
                after_payment: Mapping[str, str] | None = None,
                status: PaymentLinkStatus | None = None,
                idempotency_key: str | None = None,
                options: RequestOptions | None = None,
            ) -> PaymentLink:
                return _service().update(
                    payment_link_id,
                    title=title,
                    max_quantity=max_quantity,
                    max_payments=max_payments,
                    collect=collect,
                    after_payment=after_payment,
                    status=status,
                    idempotency_key=idempotency_key,
                    options=options,
                )

            return modify_by_id

        def modify(
            *,
            title: str | None = None,
            max_quantity: int | None = None,
            max_payments: int | Literal[""] | None = None,
            collect: Mapping[str, bool] | None = None,
            after_payment: Mapping[str, str] | None = None,
            status: PaymentLinkStatus | None = None,
            idempotency_key: str | None = None,
            options: RequestOptions | None = None,
        ) -> PaymentLink:
            return _service(link).update(
                _payment_link_id(link, "no se puede actualizar"),
                title=title,
                max_quantity=max_quantity,
                max_payments=max_payments,
                collect=collect,
                after_payment=after_payment,
                status=status,
                idempotency_key=idempotency_key,
                options=options,
            )

        return modify


class _ModifyAsyncMethod:
    """Como ``_ModifyMethod``, para asyncio (``modify_async``)."""

    @overload
    def __get__(self, link: None, owner: type | None = None) -> _ModifyByIdAsync: ...

    @overload
    def __get__(self, link: PaymentLink, owner: type | None = None) -> _ModifySelfAsync: ...

    def __get__(
        self, link: PaymentLink | None, owner: type | None = None
    ) -> _ModifyByIdAsync | _ModifySelfAsync:
        if link is None:

            async def modify_by_id(
                payment_link_id: str,
                *,
                title: str | None = None,
                max_quantity: int | None = None,
                max_payments: int | Literal[""] | None = None,
                collect: Mapping[str, bool] | None = None,
                after_payment: Mapping[str, str] | None = None,
                status: PaymentLinkStatus | None = None,
                idempotency_key: str | None = None,
                options: RequestOptions | None = None,
            ) -> PaymentLink:
                return await _service().update_async(
                    payment_link_id,
                    title=title,
                    max_quantity=max_quantity,
                    max_payments=max_payments,
                    collect=collect,
                    after_payment=after_payment,
                    status=status,
                    idempotency_key=idempotency_key,
                    options=options,
                )

            return modify_by_id

        async def modify(
            *,
            title: str | None = None,
            max_quantity: int | None = None,
            max_payments: int | Literal[""] | None = None,
            collect: Mapping[str, bool] | None = None,
            after_payment: Mapping[str, str] | None = None,
            status: PaymentLinkStatus | None = None,
            idempotency_key: str | None = None,
            options: RequestOptions | None = None,
        ) -> PaymentLink:
            return await _service(link).update_async(
                _payment_link_id(link, "no se puede actualizar"),
                title=title,
                max_quantity=max_quantity,
                max_payments=max_payments,
                collect=collect,
                after_payment=after_payment,
                status=status,
                idempotency_key=idempotency_key,
                options=options,
            )

        return modify


class _DeleteMethod:
    """``PaymentLink.delete(payment_link_id)`` desde la clase y ``link.delete()`` desde un link,
    con el ``RayaClient`` del que vino."""

    @overload
    def __get__(self, link: None, owner: type | None = None) -> _DeleteById: ...

    @overload
    def __get__(self, link: PaymentLink, owner: type | None = None) -> _DeleteSelf: ...

    def __get__(
        self, link: PaymentLink | None, owner: type | None = None
    ) -> _DeleteById | _DeleteSelf:
        if link is None:

            def delete_by_id(
                payment_link_id: str, *, options: RequestOptions | None = None
            ) -> PaymentLink:
                return _service().delete(payment_link_id, options=options)

            return delete_by_id

        def delete(*, options: RequestOptions | None = None) -> PaymentLink:
            return _service(link).delete(
                _payment_link_id(link, "no se puede eliminar"), options=options
            )

        return delete


class _DeleteAsyncMethod:
    """Como ``_DeleteMethod``, para asyncio (``delete_async``)."""

    @overload
    def __get__(self, link: None, owner: type | None = None) -> _DeleteByIdAsync: ...

    @overload
    def __get__(self, link: PaymentLink, owner: type | None = None) -> _DeleteSelfAsync: ...

    def __get__(
        self, link: PaymentLink | None, owner: type | None = None
    ) -> _DeleteByIdAsync | _DeleteSelfAsync:
        if link is None:

            async def delete_by_id(
                payment_link_id: str, *, options: RequestOptions | None = None
            ) -> PaymentLink:
                return await _service().delete_async(payment_link_id, options=options)

            return delete_by_id

        async def delete(*, options: RequestOptions | None = None) -> PaymentLink:
            return await _service(link).delete_async(
                _payment_link_id(link, "no se puede eliminar"), options=options
            )

        return delete


class _ListPaymentsMethod:
    """``PaymentLink.list_payments(payment_link_id, …)`` desde la clase y
    ``link.list_payments(…)`` desde un link, con el ``RayaClient`` del que vino."""

    @overload
    def __get__(self, link: None, owner: type | None = None) -> _ListPaymentsById: ...

    @overload
    def __get__(self, link: PaymentLink, owner: type | None = None) -> _ListPaymentsSelf: ...

    def __get__(
        self, link: PaymentLink | None, owner: type | None = None
    ) -> _ListPaymentsById | _ListPaymentsSelf:
        if link is None:

            def list_payments_by_id(
                payment_link_id: str,
                *,
                status: PaymentStatus | None = None,
                limit: int | None = None,
                cursor: str | None = None,
                options: RequestOptions | None = None,
            ) -> ListObject[Payment]:
                return _service().list_payments(
                    payment_link_id, status=status, limit=limit, cursor=cursor, options=options
                )

            return list_payments_by_id

        def list_payments(
            *,
            status: PaymentStatus | None = None,
            limit: int | None = None,
            cursor: str | None = None,
            options: RequestOptions | None = None,
        ) -> ListObject[Payment]:
            return _service(link).list_payments(
                _payment_link_id(link, "no se pueden listar sus pagos"),
                status=status,
                limit=limit,
                cursor=cursor,
                options=options,
            )

        return list_payments


class _ListPaymentsAsyncMethod:
    """Como ``_ListPaymentsMethod``, para asyncio (``list_payments_async``)."""

    @overload
    def __get__(self, link: None, owner: type | None = None) -> _ListPaymentsByIdAsync: ...

    @overload
    def __get__(self, link: PaymentLink, owner: type | None = None) -> _ListPaymentsSelfAsync: ...

    def __get__(
        self, link: PaymentLink | None, owner: type | None = None
    ) -> _ListPaymentsByIdAsync | _ListPaymentsSelfAsync:
        if link is None:

            async def list_payments_by_id(
                payment_link_id: str,
                *,
                status: PaymentStatus | None = None,
                limit: int | None = None,
                cursor: str | None = None,
                options: RequestOptions | None = None,
            ) -> ListObject[Payment]:
                return await _service().list_payments_async(
                    payment_link_id, status=status, limit=limit, cursor=cursor, options=options
                )

            return list_payments_by_id

        async def list_payments(
            *,
            status: PaymentStatus | None = None,
            limit: int | None = None,
            cursor: str | None = None,
            options: RequestOptions | None = None,
        ) -> ListObject[Payment]:
            return await _service(link).list_payments_async(
                _payment_link_id(link, "no se pueden listar sus pagos"),
                status=status,
                limit=limit,
                cursor=cursor,
                options=options,
            )

        return list_payments


class PaymentLink(RayaObject):
    """Un link de pago: una página para cobrar, que compartís con su ``checkout_url``.

    Lo creás con ``client.payment_links.create(...)`` y le mandás ``checkout_url`` a quien te
    paga. Cada pago es un ``Payment`` común: te avisamos con ``payment.succeeded``, y
    ``payment.metadata["payment_link"]`` es el ``id`` del link.

    Los ítems se leen con ``link["items"]`` (una lista de ``PaymentLink.Item``): como todo
    ``RayaObject`` es un ``dict``, ``link.items`` es el método ``items()`` de ``dict``. Por lo
    mismo, ``link.update`` es ``dict.update``: para cambiar el link, ``link.modify(...)`` o
    ``client.payment_links.update(...)``.

    Los datos que pide ``collect`` los ves en Negocios › Links de pago, en el dashboard: no llegan
    por la API ni por los webhooks.
    """

    OBJECT_NAME = "payment_link"

    class Item(RayaObject):
        """Lo que vende el link: uno de tus productos o un ítem suelto. Si hay varios, quien paga
        elige uno."""

        #: ``lit_`` y 24 letras o números. En los pagos del link es ``metadata["item"]``.
        id: str
        #: El ``id`` del producto (``prod_…``), o ``None`` si es un ítem suelto.
        product: str | None
        name: str
        description: str | None
        #: El precio de cada unidad, en pesos.
        unit_price: float
        #: La imagen del producto, en nuestro CDN, o ``None``.
        image_url: str | None

    class Promotion(RayaObject):
        """Una promoción por cantidad: lleva ``buy`` y paga ``pay``."""

        #: Como la ve quien paga: ``"3x2"`` si no le pusiste un nombre.
        name: str
        buy: int
        pay: int

    class Collect(RayaObject):
        """Qué datos le pide el link a quien paga. Siempre las cinco claves."""

        email: bool
        dni: bool
        #: El DNI de cada persona, cuando quien paga elige más de una unidad.
        dni_each: bool
        phone: bool
        address: bool

    class AfterPayment(RayaObject):
        """Qué ve quien paga cuando se acredita el pago. Siempre las tres claves."""

        #: ``message`` (un mensaje) o ``redirect`` (un botón para volver a tu sitio).
        type: Literal["message", "redirect"]
        #: Tu mensaje. En ``None``, con ``type`` en ``message``, va el de siempre: «¡Gracias por tu
        #: pago!».
        message: str | None
        #: A dónde lleva el botón, o ``None`` con ``type`` en ``message``.
        url: str | None

    _inner_class_types: ClassVar[dict[str, type[RayaObject]]] = {
        "items": Item,
        "promotion": Promotion,
        "collect": Collect,
        "after_payment": AfterPayment,
    }

    #: ``plink_`` y 24 letras o números.
    id: str
    object: Literal["payment_link"]
    #: ``active`` (se puede pagar, salvo que esté ``sold_out`` o que tu negocio se quede sin nombre
    #: comercial aprobado) o ``inactive`` (eliminado: su página no acepta pagos). Pueden sumarse
    #: valores.
    status: PaymentLinkStatus
    #: Cómo se llama en tu dashboard. En uno de monto abierto es el concepto: lo ve quien paga y es
    #: la ``description`` de sus pagos.
    title: str
    #: El link que compartís con quien paga. Es siempre el mismo, también si lo eliminás y lo
    #: volvés a activar.
    checkout_url: str
    #: ``True`` si el monto lo elige quien paga (``link["items"]`` es ``[]``).
    open_amount: bool
    # items: list[Item] -> se lee con link["items"]: el atributo es dict.items(). Anotarlo acá le
    # mentiría al type checker (y pisa el método para mypy y pyright).
    #: Siempre ``"ARS"``.
    currency: str
    #: La promoción por cantidad, o ``None``.
    promotion: Promotion | None
    #: ``True`` si es una suscripción mensual.
    recurring: bool
    #: Cuántas unidades puede elegir quien paga.
    max_quantity: int
    #: Cuántas veces se puede pagar, o ``None`` si no tiene tope.
    max_payments: int | None
    collect: Collect
    after_payment: AfterPayment
    #: ``True`` si llegó a ``max_payments`` y no se puede pagar. También ocupan lugar los pagos en
    #: curso y los que reembolsaste.
    sold_out: bool
    #: Cuántos pagos se acreditaron (también las cuotas de sus suscripciones), sin los reembolsados.
    paid_count: int
    #: Cuánto suman esos pagos, en pesos, antes de comisiones.
    paid_amount: float
    #: Cuándo lo creaste (ISO 8601 en UTC), como ``"2026-12-23T15:04:05Z"``.
    created_at: str
    #: Cuándo lo eliminaste (ISO 8601 en UTC), o ``None`` si está ``active``.
    deactivated_at: str | None

    #: Cambia el link o lo vuelve a activar (``client.payment_links.update``):
    #: ``PaymentLink.modify(payment_link_id, …)`` o ``link.modify(…)``.
    modify = _ModifyMethod()
    modify_async = _ModifyAsyncMethod()
    #: Lo elimina (queda ``inactive``): ``PaymentLink.delete(payment_link_id)`` o
    #: ``link.delete()``.
    delete = _DeleteMethod()
    delete_async = _DeleteAsyncMethod()
    #: Sus pagos: ``PaymentLink.list_payments(payment_link_id, …)`` o ``link.list_payments(…)``.
    list_payments = _ListPaymentsMethod()
    list_payments_async = _ListPaymentsAsyncMethod()

    # --- Estilo global (rayacash.PaymentLink.*); ver PaymentLinkService para el detalle. ----

    @classmethod
    def create(
        cls,
        *,
        items: Sequence[Mapping[str, Any]] | None = None,
        title: str | None = None,
        open_amount: bool | None = None,
        promotion: Mapping[str, Any] | None = None,
        recurring: bool | None = None,
        max_quantity: int | None = None,
        max_payments: int | None = None,
        collect: Mapping[str, bool] | None = None,
        after_payment: Mapping[str, str] | None = None,
        idempotency_key: str | None = None,
        options: RequestOptions | None = None,
    ) -> PaymentLink:
        """Crea un link de pago con tu clave secreta en ``rayacash.api_key`` (o en
        ``options["api_key"]``). Ver ``client.payment_links.create``."""
        return _service().create(
            items=items,
            title=title,
            open_amount=open_amount,
            promotion=promotion,
            recurring=recurring,
            max_quantity=max_quantity,
            max_payments=max_payments,
            collect=collect,
            after_payment=after_payment,
            idempotency_key=idempotency_key,
            options=options,
        )

    @classmethod
    async def create_async(
        cls,
        *,
        items: Sequence[Mapping[str, Any]] | None = None,
        title: str | None = None,
        open_amount: bool | None = None,
        promotion: Mapping[str, Any] | None = None,
        recurring: bool | None = None,
        max_quantity: int | None = None,
        max_payments: int | None = None,
        collect: Mapping[str, bool] | None = None,
        after_payment: Mapping[str, str] | None = None,
        idempotency_key: str | None = None,
        options: RequestOptions | None = None,
    ) -> PaymentLink:
        return await _service().create_async(
            items=items,
            title=title,
            open_amount=open_amount,
            promotion=promotion,
            recurring=recurring,
            max_quantity=max_quantity,
            max_payments=max_payments,
            collect=collect,
            after_payment=after_payment,
            idempotency_key=idempotency_key,
            options=options,
        )

    @classmethod
    def retrieve(
        cls, payment_link_id: str, *, options: RequestOptions | None = None
    ) -> PaymentLink:
        return _service().retrieve(payment_link_id, options=options)

    @classmethod
    async def retrieve_async(
        cls, payment_link_id: str, *, options: RequestOptions | None = None
    ) -> PaymentLink:
        return await _service().retrieve_async(payment_link_id, options=options)

    @classmethod
    def list(
        cls,
        *,
        status: PaymentLinkStatus | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        options: RequestOptions | None = None,
    ) -> ListObject[PaymentLink]:
        return _service().list(status=status, limit=limit, cursor=cursor, options=options)

    @classmethod
    async def list_async(
        cls,
        *,
        status: PaymentLinkStatus | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        options: RequestOptions | None = None,
    ) -> ListObject[PaymentLink]:
        return await _service().list_async(
            status=status, limit=limit, cursor=cursor, options=options
        )

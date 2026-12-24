"""Los productos: lo que vendés con tus links de pago (``product``).

Un ``Product`` es un ``dict`` (como todo ``RayaObject``): ``product.update`` es ``dict.update``.
Por eso, en el estilo global, ``client.products.update`` se llama ``modify``:
``rayacash.Product.modify(product_id, …)`` desde la clase y ``product.modify(…)`` desde un
producto.
"""

from __future__ import annotations

from collections.abc import Coroutine
from typing import (
    TYPE_CHECKING,
    Any,
    overload,
)

from typing_extensions import Literal, Protocol

from rayacash._encoding import Amount
from rayacash._raya_object import RayaObject
from rayacash._request_options import RequestOptions

if TYPE_CHECKING:
    from rayacash._list_object import ListObject
    from rayacash._product_service import ProductService

ProductStatus = Literal["active", "archived"]


def _service(product: RayaObject | None = None) -> ProductService:
    from rayacash._global import default_requestor
    from rayacash._product_service import ProductService

    requestor = product._resolve_requestor() if product is not None else default_requestor()
    return ProductService(requestor)


def _product_id(product: RayaObject) -> str:
    product_id = product.get("id")
    if not isinstance(product_id, str) or not product_id:
        raise ValueError("Este Product no tiene id: no se puede actualizar.")
    return product_id


class _ModifyById(Protocol):
    def __call__(
        self,
        product_id: str,
        *,
        name: str | None = ...,
        unit_price: Amount | None = ...,
        description: str | None = ...,
        image_url: str | None = ...,
        status: ProductStatus | None = ...,
        idempotency_key: str | None = ...,
        options: RequestOptions | None = ...,
    ) -> Product: ...


class _ModifySelf(Protocol):
    def __call__(
        self,
        *,
        name: str | None = ...,
        unit_price: Amount | None = ...,
        description: str | None = ...,
        image_url: str | None = ...,
        status: ProductStatus | None = ...,
        idempotency_key: str | None = ...,
        options: RequestOptions | None = ...,
    ) -> Product: ...


class _ModifyByIdAsync(Protocol):
    def __call__(
        self,
        product_id: str,
        *,
        name: str | None = ...,
        unit_price: Amount | None = ...,
        description: str | None = ...,
        image_url: str | None = ...,
        status: ProductStatus | None = ...,
        idempotency_key: str | None = ...,
        options: RequestOptions | None = ...,
    ) -> Coroutine[Any, Any, Product]: ...


class _ModifySelfAsync(Protocol):
    def __call__(
        self,
        *,
        name: str | None = ...,
        unit_price: Amount | None = ...,
        description: str | None = ...,
        image_url: str | None = ...,
        status: ProductStatus | None = ...,
        idempotency_key: str | None = ...,
        options: RequestOptions | None = ...,
    ) -> Coroutine[Any, Any, Product]: ...


class _ModifyMethod:
    """``client.products.update`` en el estilo global, con dos formas:
    ``Product.modify(product_id, …)`` desde la clase y ``product.modify(…)`` desde un producto,
    con el ``RayaClient`` del que vino. No se llama ``update``: en un ``dict`` es
    ``dict.update``."""

    @overload
    def __get__(self, product: None, owner: type | None = None) -> _ModifyById: ...

    @overload
    def __get__(self, product: Product, owner: type | None = None) -> _ModifySelf: ...

    def __get__(
        self, product: Product | None, owner: type | None = None
    ) -> _ModifyById | _ModifySelf:
        if product is None:

            def modify_by_id(
                product_id: str,
                *,
                name: str | None = None,
                unit_price: Amount | None = None,
                description: str | None = None,
                image_url: str | None = None,
                status: ProductStatus | None = None,
                idempotency_key: str | None = None,
                options: RequestOptions | None = None,
            ) -> Product:
                return _service().update(
                    product_id,
                    name=name,
                    unit_price=unit_price,
                    description=description,
                    image_url=image_url,
                    status=status,
                    idempotency_key=idempotency_key,
                    options=options,
                )

            return modify_by_id

        def modify(
            *,
            name: str | None = None,
            unit_price: Amount | None = None,
            description: str | None = None,
            image_url: str | None = None,
            status: ProductStatus | None = None,
            idempotency_key: str | None = None,
            options: RequestOptions | None = None,
        ) -> Product:
            return _service(product).update(
                _product_id(product),
                name=name,
                unit_price=unit_price,
                description=description,
                image_url=image_url,
                status=status,
                idempotency_key=idempotency_key,
                options=options,
            )

        return modify


class _ModifyAsyncMethod:
    """Como ``_ModifyMethod``, para asyncio (``modify_async``)."""

    @overload
    def __get__(self, product: None, owner: type | None = None) -> _ModifyByIdAsync: ...

    @overload
    def __get__(self, product: Product, owner: type | None = None) -> _ModifySelfAsync: ...

    def __get__(
        self, product: Product | None, owner: type | None = None
    ) -> _ModifyByIdAsync | _ModifySelfAsync:
        if product is None:

            async def modify_by_id(
                product_id: str,
                *,
                name: str | None = None,
                unit_price: Amount | None = None,
                description: str | None = None,
                image_url: str | None = None,
                status: ProductStatus | None = None,
                idempotency_key: str | None = None,
                options: RequestOptions | None = None,
            ) -> Product:
                return await _service().update_async(
                    product_id,
                    name=name,
                    unit_price=unit_price,
                    description=description,
                    image_url=image_url,
                    status=status,
                    idempotency_key=idempotency_key,
                    options=options,
                )

            return modify_by_id

        async def modify(
            *,
            name: str | None = None,
            unit_price: Amount | None = None,
            description: str | None = None,
            image_url: str | None = None,
            status: ProductStatus | None = None,
            idempotency_key: str | None = None,
            options: RequestOptions | None = None,
        ) -> Product:
            return await _service(product).update_async(
                _product_id(product),
                name=name,
                unit_price=unit_price,
                description=description,
                image_url=image_url,
                status=status,
                idempotency_key=idempotency_key,
                options=options,
            )

        return modify


class Product(RayaObject):
    """Un producto: lo que vendés con tus links de pago, con su precio.

    Lo creás con ``client.products.create(...)`` y lo ponés en los links que quieras:
    ``client.payment_links.create(items=[{"product": product.id}])``. Si le cambiás el nombre, la
    descripción, el precio o la imagen, cambia en todos los links que lo tienen. No se elimina: se
    archiva (``client.products.update(product.id, status="archived")``).

    Como es un ``dict``, ``product.update`` es ``dict.update``: para cambiarlo,
    ``product.modify(...)`` o ``client.products.update(...)``.
    """

    OBJECT_NAME = "product"

    #: ``prod_`` y 24 letras o números.
    id: str
    object: Literal["product"]
    #: ``active`` (lo podés poner en un link nuevo) o ``archived`` (no; los links que ya lo tienen
    #: siguen andando). Pueden sumarse valores.
    status: ProductStatus
    name: str
    description: str | None
    #: El precio de cada unidad, en pesos.
    unit_price: float
    #: Siempre ``"ARS"``.
    currency: str
    #: Su imagen, en nuestro CDN (nunca la URL que mandaste). ``None`` si no tiene una o mientras
    #: la procesamos.
    image_url: str | None
    #: Cuándo lo creaste (ISO 8601 en UTC), como ``"2026-12-23T15:04:05Z"``.
    created_at: str
    #: Cuándo lo archivaste (ISO 8601 en UTC), o ``None`` si está ``active``.
    archived_at: str | None

    #: Cambia el producto, lo archiva o lo vuelve a activar (``client.products.update``):
    #: ``Product.modify(product_id, …)`` o ``product.modify(…)``.
    modify = _ModifyMethod()
    modify_async = _ModifyAsyncMethod()

    # --- Estilo global (rayacash.Product.*); ver ProductService para el detalle. ------------

    @classmethod
    def create(
        cls,
        *,
        name: str,
        unit_price: Amount,
        description: str | None = None,
        image_url: str | None = None,
        idempotency_key: str | None = None,
        options: RequestOptions | None = None,
    ) -> Product:
        """Crea un producto con tu clave secreta en ``rayacash.api_key`` (o en
        ``options["api_key"]``). Ver ``client.products.create``."""
        return _service().create(
            name=name,
            unit_price=unit_price,
            description=description,
            image_url=image_url,
            idempotency_key=idempotency_key,
            options=options,
        )

    @classmethod
    async def create_async(
        cls,
        *,
        name: str,
        unit_price: Amount,
        description: str | None = None,
        image_url: str | None = None,
        idempotency_key: str | None = None,
        options: RequestOptions | None = None,
    ) -> Product:
        return await _service().create_async(
            name=name,
            unit_price=unit_price,
            description=description,
            image_url=image_url,
            idempotency_key=idempotency_key,
            options=options,
        )

    @classmethod
    def retrieve(cls, product_id: str, *, options: RequestOptions | None = None) -> Product:
        return _service().retrieve(product_id, options=options)

    @classmethod
    async def retrieve_async(
        cls, product_id: str, *, options: RequestOptions | None = None
    ) -> Product:
        return await _service().retrieve_async(product_id, options=options)

    @classmethod
    def list(
        cls,
        *,
        status: ProductStatus | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        options: RequestOptions | None = None,
    ) -> ListObject[Product]:
        return _service().list(status=status, limit=limit, cursor=cursor, options=options)

    @classmethod
    async def list_async(
        cls,
        *,
        status: ProductStatus | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        options: RequestOptions | None = None,
    ) -> ListObject[Product]:
        return await _service().list_async(
            status=status, limit=limit, cursor=cursor, options=options
        )

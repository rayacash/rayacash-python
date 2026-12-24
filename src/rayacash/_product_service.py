"""``client.products``: lo que vendés con tus links de pago.

Van con tu clave secreta. Los parámetros viajan en el orden de la API (``name``, ``unit_price``,
``description`` e ``image_url``; al actualizar, también ``status``; en la lista, ``status``,
``limit`` y ``cursor``) y solo los que vinieron: los ``None`` se omiten y ``""`` viaja (al
actualizar, borra ``description`` o ``image_url``).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast

from rayacash._encoding import Amount, canonical_amount, encode_query, path_id
from rayacash._list_object import ListObject
from rayacash._product import Product, ProductStatus
from rayacash._request_options import RequestOptions

if TYPE_CHECKING:
    from rayacash._requestor import APIRequestor

_PRODUCTS = "/v1/products"


def _product_path(product_id: str) -> str:
    return f"{_PRODUCTS}/{path_id('product_id', product_id)}"


def _create_body(
    name: str, unit_price: Amount, description: str | None, image_url: str | None
) -> dict[str, Any]:
    """El body en el orden de la API. Acá, solo el precio como número exacto: los largos, el rango
    y la URL de la imagen los responde la API con ``data.field``."""
    return {
        "name": name,
        "unit_price": canonical_amount(unit_price, "unit_price"),
        "description": description,
        "image_url": image_url,
    }


def _update_body(
    name: str | None,
    unit_price: Amount | None,
    description: str | None,
    image_url: str | None,
    status: str | None,
) -> dict[str, Any]:
    """El body de ``update``, en el orden de la API: solo lo que cambia (los ``None`` se omiten y,
    sin ninguno, va ``{}``). Un ``""`` viaja: borra ``description`` o ``image_url``."""
    return {
        "name": name,
        "unit_price": (
            canonical_amount(unit_price, "unit_price") if unit_price is not None else None
        ),
        "description": description,
        "image_url": image_url,
        "status": status,
    }


def _list_query(status: str | None, limit: int | None, cursor: str | None) -> dict[str, str]:
    return encode_query({"status": status, "limit": limit, "cursor": cursor})


class ProductService:
    """``client.products``: lo que vendés con tus links de pago (``client.payment_links``).

    Un producto tiene su nombre, su precio y, si querés, una descripción y una imagen, y va en los
    links que quieras. Usá un ``RayaClient`` con tu clave secreta (``raya_sk_live_…``), siempre
    desde tu servidor. Todavía no está disponible en un sandbox (``PermissionDeniedError`` con
    ``code == "SANDBOX_NOT_SUPPORTED"``). Referencia: https://raya.cash/api/payment-links
    """

    def __init__(self, requestor: APIRequestor) -> None:
        self._requestor = requestor

    def create(
        self,
        *,
        name: str,
        unit_price: Amount,
        description: str | None = None,
        image_url: str | None = None,
        idempotency_key: str | None = None,
        options: RequestOptions | None = None,
    ) -> Product:
        """Crea un producto ``active`` (``POST /v1/products``).

        Después ponelo en un link: ``client.payment_links.create(items=[{"product": product.id}])``.
        Si tu cuenta todavía no tiene un negocio (Configuración › Negocio),
        ``PermissionDeniedError`` con ``code == "MERCHANT_NOT_CONFIGURED"``. Si llegaste al máximo
        de productos (los archivados también cuentan) o de imágenes del día,
        ``UnprocessableEntityError`` con ``code == "LIMIT_EXCEEDED"`` y ``error.data["limit"]`` en
        ``"products"`` o ``"product_images"``.

        :param name: Qué vendés: de 1 a 120 caracteres, en una línea.
        :param unit_price: El precio de cada unidad, en pesos, hasta 2 decimales, entre 1 y
            99999999.99.
        :param description: Hasta 500 caracteres.
        :param image_url: La URL ``https://`` pública de una imagen JPG o PNG. La bajamos y la
            guardamos en nuestro CDN: ``product.image_url`` es ``None`` hasta que la procesamos
            (volvé a pedir el producto un rato después; si no la pudimos usar, queda sin imagen).
        :param idempotency_key: Recomendada: guardala con tu producto y reusala si reintentás.
            Si no la pasás, generamos una que protege los reintentos de esta llamada.
        """
        return cast(
            Product,
            self._requestor.request(
                "POST",
                _PRODUCTS,
                body=_create_body(name, unit_price, description, image_url),
                idempotency_key=idempotency_key,
                options=options,
                expected=Product,
            ),
        )

    async def create_async(
        self,
        *,
        name: str,
        unit_price: Amount,
        description: str | None = None,
        image_url: str | None = None,
        idempotency_key: str | None = None,
        options: RequestOptions | None = None,
    ) -> Product:
        """Como ``create()``, para asyncio."""
        return cast(
            Product,
            await self._requestor.request_async(
                "POST",
                _PRODUCTS,
                body=_create_body(name, unit_price, description, image_url),
                idempotency_key=idempotency_key,
                options=options,
                expected=Product,
            ),
        )

    def retrieve(self, product_id: str, *, options: RequestOptions | None = None) -> Product:
        """Un producto tuyo (``GET /v1/products/:id``). Uno que no existe o no es tuyo da
        ``NotFoundError`` con ``code == "PRODUCT_NOT_FOUND"``."""
        return cast(
            Product,
            self._requestor.request(
                "GET", _product_path(product_id), options=options, expected=Product
            ),
        )

    async def retrieve_async(
        self, product_id: str, *, options: RequestOptions | None = None
    ) -> Product:
        """Como ``retrieve()``, para asyncio."""
        return cast(
            Product,
            await self._requestor.request_async(
                "GET", _product_path(product_id), options=options, expected=Product
            ),
        )

    def list(
        self,
        *,
        status: ProductStatus | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        options: RequestOptions | None = None,
    ) -> ListObject[Product]:
        """Tus productos, del más nuevo al más viejo (``GET /v1/products``).

        Devuelve una página. Para recorrer todos: ``.auto_paging_iter()``.

        :param status: ``active`` o ``archived``. Sin él, todos.
        :param limit: De 1 a 100 por página (por defecto, 20).
        :param cursor: El ``next_cursor`` de la página anterior.
        """
        return cast(
            "ListObject[Product]",
            self._requestor.request_list(
                _PRODUCTS, query=_list_query(status, limit, cursor), options=options
            ),
        )

    async def list_async(
        self,
        *,
        status: ProductStatus | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        options: RequestOptions | None = None,
    ) -> ListObject[Product]:
        """Como ``list()``, para asyncio."""
        return cast(
            "ListObject[Product]",
            await self._requestor.request_list_async(
                _PRODUCTS, query=_list_query(status, limit, cursor), options=options
            ),
        )

    def update(
        self,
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
        """Cambia un producto, lo archiva o lo vuelve a activar (``POST /v1/products/:id``).

        Mandá solo lo que cambia: lo que no pasás (o pasás en ``None``) queda igual. Para borrar
        ``description`` o ``image_url``, pasá ``""``.

        El nombre, la descripción, el precio y la imagen cambian en todos los links que tienen el
        producto, también en los que ya compartiste. Lo que ya te pagaron no cambia, y las
        suscripciones activas pagan el precio nuevo desde la próxima cuota, después de que les
        avisamos por email.

        Si mandás una ``image_url`` y llegaste al máximo de imágenes del día,
        ``UnprocessableEntityError`` con ``code == "LIMIT_EXCEEDED"``, y no cambia nada.

        En el estilo global es ``rayacash.Product.modify(product_id, …)`` (o
        ``product.modify(…)``): en un ``Product``, que es un ``dict``, ``update`` es
        ``dict.update``.

        :param name: El nombre nuevo: de 1 a 120 caracteres, en una línea.
        :param unit_price: El precio nuevo de cada unidad, en pesos.
        :param description: La descripción nueva, o ``""`` para borrarla.
        :param image_url: La URL ``https://`` de la imagen nueva (hasta que la procesamos, sigue la
            anterior), o ``""`` para sacarla.
        :param status: ``archived`` para archivarlo (no se puede poner en links nuevos; los que ya
            lo tienen siguen andando) o ``active`` para volver a activarlo.
        :param idempotency_key: Recomendada. Si no la pasás, generamos una que protege los
            reintentos de esta llamada.
        """
        return cast(
            Product,
            self._requestor.request(
                "POST",
                _product_path(product_id),
                body=_update_body(name, unit_price, description, image_url, status),
                idempotency_key=idempotency_key,
                options=options,
                expected=Product,
            ),
        )

    async def update_async(
        self,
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
        """Como ``update()``, para asyncio."""
        return cast(
            Product,
            await self._requestor.request_async(
                "POST",
                _product_path(product_id),
                body=_update_body(name, unit_price, description, image_url, status),
                idempotency_key=idempotency_key,
                options=options,
                expected=Product,
            ),
        )

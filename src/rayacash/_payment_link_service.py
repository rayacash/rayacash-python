"""``client.payment_links``: cobrar con un link, con el pago en nuestra página.

Van con tu clave secreta. Los parámetros viajan en el orden de la API y solo los que vinieron: los
``None`` se omiten, también adentro de un ítem o de un objeto, y ``""`` viaja (al actualizar,
``max_payments=""`` saca el tope). ``delete`` es un ``DELETE``: va sin body y sin
``Idempotency-Key``, y se reintenta como un GET.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import TYPE_CHECKING, Any, cast

from typing_extensions import Literal

from rayacash._encoding import canonical_amount, encode_query, path_id
from rayacash._list_object import ListObject
from rayacash._payment import Payment, PaymentStatus
from rayacash._payment_link import PaymentLink, PaymentLinkStatus
from rayacash._request_options import RequestOptions

if TYPE_CHECKING:
    from rayacash._requestor import APIRequestor

_PAYMENT_LINKS = "/v1/payment_links"

#: Cómo es cada objeto, para el ``TypeError`` de uno que no es un dict.
_OBJECT_HINTS: dict[str, str] = {
    "promotion": 'con buy y pay, como {"buy": 3, "pay": 2}',
    "collect": 'con los datos que pedís en True, como {"email": True}',
    "after_payment": (
        'con type, como {"type": "redirect", "url": "https://tienda.example.com/gracias"}'
    ),
}


def _payment_link_path(payment_link_id: str, suffix: str = "") -> str:
    return f"{_PAYMENT_LINKS}/{path_id('payment_link_id', payment_link_id)}{suffix}"


def _present(value: Mapping[str, Any]) -> dict[str, Any]:
    """Un ítem o un objeto, solo con lo que vino: un ``None`` no viaja y un ``""`` sí, como en los
    parámetros."""
    return {key: item for key, item in value.items() if item is not None}


def _items_body(items: object) -> list[dict[str, Any]]:
    """Los ítems con lo que vino en cada uno y ``unit_price`` como ``Decimal`` exacto (igual que en
    un producto).

    Lo demás (claves, cantidad de ítems, rangos) lo valida la API: una clave de más da
    ``PARAMETER_UNKNOWN`` con el campo, como ``items[0].quantity``.
    """
    if isinstance(items, (str, bytes, Mapping)) or not isinstance(items, Sequence):
        raise TypeError(
            "items tiene que ser una lista de dicts con product, o con name y unit_price, como "
            '[{"product": "prod_…"}] o [{"name": "Pedido 1042", "unit_price": 48500.5}].'
        )
    result: list[dict[str, Any]] = []
    for index, item in enumerate(items):
        if not isinstance(item, Mapping):
            raise TypeError(
                f"items[{index}] tiene que ser un dict con product, o con name y unit_price."
            )
        body = _present(item)
        if "product" in body and not isinstance(body["product"], str):
            # El error más común: pasar el Product (un dict) en vez de su id.
            raise TypeError(
                f"items[{index}].product tiene que ser un str: el id de uno de tus productos "
                f"(prod_…), no {type(body['product']).__name__}."
            )
        if "unit_price" in body:
            body["unit_price"] = canonical_amount(body["unit_price"], f"items[{index}].unit_price")
        result.append(body)
    return result


def _object_body(field: str, value: object) -> dict[str, Any] | None:
    """``promotion``, ``collect`` o ``after_payment``, si vino. Sus claves y sus reglas las valida
    la API, que nombra el campo entero: ``after_payment.url``."""
    if value is None:
        return None
    if not isinstance(value, Mapping):
        raise TypeError(
            f"{field} tiene que ser un dict {_OBJECT_HINTS[field]}, no {type(value).__name__}."
        )
    return _present(value)


def _create_body(
    items: Sequence[Mapping[str, Any]] | None,
    title: str | None,
    open_amount: bool | None,
    promotion: Mapping[str, Any] | None,
    recurring: bool | None,
    max_quantity: int | None,
    max_payments: int | None,
    collect: Mapping[str, bool] | None,
    after_payment: Mapping[str, str] | None,
) -> dict[str, Any]:
    """El body en el orden de la API. Acá, solo la forma (los ítems, sus precios y los objetos):
    los rangos y las reglas de cada tipo de link los responde la API con ``data.field``."""
    return {
        "items": _items_body(items) if items is not None else None,
        "title": title,
        "open_amount": open_amount,
        "promotion": _object_body("promotion", promotion),
        "recurring": recurring,
        "max_quantity": max_quantity,
        "max_payments": max_payments,
        "collect": _object_body("collect", collect),
        "after_payment": _object_body("after_payment", after_payment),
    }


def _update_body(
    title: str | None,
    max_quantity: int | None,
    max_payments: int | Literal[""] | None,
    collect: Mapping[str, bool] | None,
    after_payment: Mapping[str, str] | None,
    status: str | None,
) -> dict[str, Any]:
    """El body de ``update``, en el orden de la API: solo lo que cambia (los ``None`` se omiten y,
    sin ninguno, va ``{}``). Un ``""`` en ``max_payments`` viaja: saca el tope."""
    return {
        "title": title,
        "max_quantity": max_quantity,
        "max_payments": max_payments,
        "collect": _object_body("collect", collect),
        "after_payment": _object_body("after_payment", after_payment),
        "status": status,
    }


def _list_query(status: str | None, limit: int | None, cursor: str | None) -> dict[str, str]:
    return encode_query({"status": status, "limit": limit, "cursor": cursor})


class PaymentLinkService:
    """``client.payment_links``: cobrar con un link, con el pago en nuestra página.

    Creás el link, le mandás ``checkout_url`` a quien te paga y te avisamos con
    ``payment.succeeded``. Usá un ``RayaClient`` con tu clave secreta (``raya_sk_live_…``), siempre
    desde tu servidor. Son los mismos links que ves en Negocios › Links de pago, en el dashboard.
    Todavía no está disponible en un sandbox (``PermissionDeniedError`` con
    ``code == "SANDBOX_NOT_SUPPORTED"``). Referencia: https://raya.cash/api/payment-links
    """

    def __init__(self, requestor: APIRequestor) -> None:
        self._requestor = requestor

    def create(
        self,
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
        """Crea un link de pago ``active`` (``POST /v1/payment_links``).

        Compartí ``link.checkout_url`` con quien te paga. Para un link por pedido, mandá un ítem
        suelto con el total, ``max_quantity=1`` y ``max_payments=1``: se agota con el primer pago.

        La página es pública: cualquiera que tenga la URL ve el nombre, la descripción y el
        precio, y los buscadores la pueden mostrar. No pongas datos personales de tu cliente.

        Necesita tu negocio configurado y con su nombre comercial aprobado: si no,
        ``PermissionDeniedError`` con ``code == "MERCHANT_NOT_CONFIGURED"`` o
        ``"BUSINESS_NAME_REQUIRED"``. Un producto que no existe o no es tuyo da ``NotFoundError``
        con ``PRODUCT_NOT_FOUND`` y uno archivado, ``ConflictError`` con ``PRODUCT_ARCHIVED``:
        ``error.data["field"]`` dice cuál, como ``"items[0].product"``. Si llegaste al máximo de
        links activos, ``UnprocessableEntityError`` con ``code == "LIMIT_EXCEEDED"`` y
        ``error.data["limit"]`` en ``"payment_links"``.

        :param items: De 1 a 20 dicts: cada uno ``{"product": "prod_…"}`` (uno de tus productos) o
            un ítem suelto, ``{"name", "unit_price", "description"}`` (``description`` es
            opcional), que queda solo en este link y no crea un producto. Si hay varios, quien paga
            elige uno. Obligatorio, salvo con ``open_amount=True``. La página del link es pública:
            no pongas datos personales de tu cliente en ``name`` ni en ``description``.
        :param title: Cómo se llama en tu dashboard: de 1 a 120 caracteres. Sin él, el nombre del
            ítem (o «<nombre> y N más»). No pongas nada interno: puede verse en la vista previa al
            compartir el link. Obligatorio con ``open_amount=True``: es el concepto que ve quien
            paga.
        :param open_amount: ``True`` para que quien paga elija el monto. Va sin ``items``,
            ``promotion`` ni ``recurring``.
        :param promotion: ``{"buy": 3, "pay": 2, "name": "3x2"}``: lleva ``buy`` y paga ``pay``.
            ``name`` es opcional.
        :param recurring: ``True`` para una suscripción mensual: todos los meses le mandamos a
            quien pagó un email para pagar la cuota. Siempre pide el email.
        :param max_quantity: Cuántas unidades puede elegir quien paga, de 1 a 10 (por defecto,
            10).
        :param max_payments: Cuántas veces se puede pagar, de 1 a 100000. Sin él, sin tope. En una
            suscripción, las cuotas no cuentan.
        :param collect: Qué datos le pide a quien paga: ``{"email", "dni", "dni_each", "phone",
            "address"}`` en ``True`` o ``False``. ``dni_each`` (el DNI de cada persona) necesita
            ``dni``. Los ves en Negocios › Links de pago: no llegan por la API ni por los webhooks.
        :param after_payment: Qué ve quien paga cuando se acredita el pago:
            ``{"type": "message", "message": …}`` (sin ``message``, el de siempre) o
            ``{"type": "redirect", "url": …}``, un botón para volver a tu sitio.
        :param idempotency_key: Recomendada: guardala con el pedido y reusala si reintentás. Si no
            la pasás, generamos una que protege los reintentos de esta llamada.
        """
        return cast(
            PaymentLink,
            self._requestor.request(
                "POST",
                _PAYMENT_LINKS,
                body=_create_body(
                    items,
                    title,
                    open_amount,
                    promotion,
                    recurring,
                    max_quantity,
                    max_payments,
                    collect,
                    after_payment,
                ),
                idempotency_key=idempotency_key,
                options=options,
                expected=PaymentLink,
            ),
        )

    async def create_async(
        self,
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
        """Como ``create()``, para asyncio."""
        return cast(
            PaymentLink,
            await self._requestor.request_async(
                "POST",
                _PAYMENT_LINKS,
                body=_create_body(
                    items,
                    title,
                    open_amount,
                    promotion,
                    recurring,
                    max_quantity,
                    max_payments,
                    collect,
                    after_payment,
                ),
                idempotency_key=idempotency_key,
                options=options,
                expected=PaymentLink,
            ),
        )

    def retrieve(
        self, payment_link_id: str, *, options: RequestOptions | None = None
    ) -> PaymentLink:
        """Un link tuyo, también uno eliminado (``GET /v1/payment_links/:id``). Uno que no existe o
        no es tuyo da ``NotFoundError`` con ``code == "PAYMENT_LINK_NOT_FOUND"``."""
        return cast(
            PaymentLink,
            self._requestor.request(
                "GET", _payment_link_path(payment_link_id), options=options, expected=PaymentLink
            ),
        )

    async def retrieve_async(
        self, payment_link_id: str, *, options: RequestOptions | None = None
    ) -> PaymentLink:
        """Como ``retrieve()``, para asyncio."""
        return cast(
            PaymentLink,
            await self._requestor.request_async(
                "GET", _payment_link_path(payment_link_id), options=options, expected=PaymentLink
            ),
        )

    def list(
        self,
        *,
        status: PaymentLinkStatus | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        options: RequestOptions | None = None,
    ) -> ListObject[PaymentLink]:
        """Tus links, del más nuevo al más viejo (``GET /v1/payment_links``).

        Devuelve una página. Para recorrer todos: ``.auto_paging_iter()``.

        :param status: ``active`` o ``inactive``. Sin él, todos.
        :param limit: De 1 a 100 por página (por defecto, 20).
        :param cursor: El ``next_cursor`` de la página anterior.
        """
        return cast(
            "ListObject[PaymentLink]",
            self._requestor.request_list(
                _PAYMENT_LINKS, query=_list_query(status, limit, cursor), options=options
            ),
        )

    async def list_async(
        self,
        *,
        status: PaymentLinkStatus | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        options: RequestOptions | None = None,
    ) -> ListObject[PaymentLink]:
        """Como ``list()``, para asyncio."""
        return cast(
            "ListObject[PaymentLink]",
            await self._requestor.request_list_async(
                _PAYMENT_LINKS, query=_list_query(status, limit, cursor), options=options
            ),
        )

    def update(
        self,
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
        """Cambia un link o lo vuelve a activar (``POST /v1/payment_links/:id``).

        Mandá solo lo que cambia: lo que no pasás (o pasás en ``None``) queda igual. Para sacar el
        tope de pagos, pasá ``max_payments=""``. Los ítems, ``promotion``, ``recurring`` y
        ``open_amount`` no se cambian: creá un link nuevo (el nombre y el precio de un producto se
        cambian en ``client.products.update``).

        En el estilo global es ``rayacash.PaymentLink.modify(payment_link_id, …)`` (o
        ``link.modify(…)``): en un ``PaymentLink``, que es un ``dict``, ``update`` es
        ``dict.update``.

        :param title: El nombre nuevo: de 1 a 120 caracteres.
        :param max_quantity: Cuántas unidades puede elegir quien paga: de 1 a 10 y nunca menos que
            el ``buy`` de su promoción.
        :param max_payments: Cuántas veces se puede pagar, contando las que ya se pagó, o ``""``
            para dejarlo sin tope.
        :param collect: Los datos que cambian: las claves que no mandás quedan como están. Si
            apagás ``dni``, se apaga ``dni_each``; en una suscripción, ``email`` queda siempre en
            ``True``.
        :param after_payment: Reemplaza entero al anterior: ``type`` va siempre.
        :param status: ``active`` para volver a activar un link eliminado, con la misma
            ``checkout_url`` (como al crearlo, necesita tu negocio configurado, con su nombre
            comercial aprobado, y no haber llegado al máximo de links activos, con los mismos
            errores), o ``inactive``, que es lo mismo que ``delete()``.
        :param idempotency_key: Recomendada. Si no la pasás, generamos una que protege los
            reintentos de esta llamada.
        """
        return cast(
            PaymentLink,
            self._requestor.request(
                "POST",
                _payment_link_path(payment_link_id),
                body=_update_body(
                    title, max_quantity, max_payments, collect, after_payment, status
                ),
                idempotency_key=idempotency_key,
                options=options,
                expected=PaymentLink,
            ),
        )

    async def update_async(
        self,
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
        """Como ``update()``, para asyncio."""
        return cast(
            PaymentLink,
            await self._requestor.request_async(
                "POST",
                _payment_link_path(payment_link_id),
                body=_update_body(
                    title, max_quantity, max_payments, collect, after_payment, status
                ),
                idempotency_key=idempotency_key,
                options=options,
                expected=PaymentLink,
            ),
        )

    def delete(self, payment_link_id: str, *, options: RequestOptions | None = None) -> PaymentLink:
        """Elimina un link (``DELETE /v1/payment_links/:id``): queda ``inactive``.

        Su página deja de aceptar pagos al instante. Sus pagos no se borran y los que ya estaban
        empezados se acreditan igual; sus suscripciones siguen, con sus cuotas (las das de baja en
        el dashboard). Devuelve el link, y eliminar uno que ya estaba ``inactive`` lo devuelve como
        está. Lo volvés a activar, con la misma ``checkout_url``, con
        ``client.payment_links.update(payment_link_id, status="active")``.

        No lleva ``idempotency_key``: repetirlo deja todo igual, y el SDK lo reintenta solo.
        """
        return cast(
            PaymentLink,
            self._requestor.request(
                "DELETE",
                _payment_link_path(payment_link_id),
                options=options,
                expected=PaymentLink,
            ),
        )

    async def delete_async(
        self, payment_link_id: str, *, options: RequestOptions | None = None
    ) -> PaymentLink:
        """Como ``delete()``, para asyncio."""
        return cast(
            PaymentLink,
            await self._requestor.request_async(
                "DELETE",
                _payment_link_path(payment_link_id),
                options=options,
                expected=PaymentLink,
            ),
        )

    def list_payments(
        self,
        payment_link_id: str,
        *,
        status: PaymentStatus | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        options: RequestOptions | None = None,
    ) -> ListObject[Payment]:
        """Los pagos de un link, del más nuevo al más viejo
        (``GET /v1/payment_links/:id/payments``), también las cuotas de sus suscripciones.

        Cada uno es el ``Payment`` de siempre (``payment.refund()`` lo reembolsa), con
        ``metadata["payment_link"]`` (el ``id`` del link), ``metadata["item"]`` (el ítem que
        eligió quien pagó; no viene en un link de monto abierto) y ``metadata["quantity"]``
        (cuántas unidades: un número, no un texto). Devuelve una página. Para recorrer todos:
        ``.auto_paging_iter()``.

        :param status: ``pending``, ``succeeded``, ``expired``, ``failed`` o ``refunded``. Sin él,
            todos.
        :param limit: De 1 a 100 por página (por defecto, 20).
        :param cursor: El ``next_cursor`` de la página anterior.
        """
        return cast(
            "ListObject[Payment]",
            self._requestor.request_list(
                _payment_link_path(payment_link_id, "/payments"),
                query=_list_query(status, limit, cursor),
                options=options,
            ),
        )

    async def list_payments_async(
        self,
        payment_link_id: str,
        *,
        status: PaymentStatus | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        options: RequestOptions | None = None,
    ) -> ListObject[Payment]:
        """Como ``list_payments()``, para asyncio."""
        return cast(
            "ListObject[Payment]",
            await self._requestor.request_list_async(
                _payment_link_path(payment_link_id, "/payments"),
                query=_list_query(status, limit, cursor),
                options=options,
            ),
        )

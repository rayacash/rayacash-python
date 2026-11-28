"""``client.payments.merchants``: las empresas a cuyo nombre cobrás (tus merchants).

Van con tu clave secreta. Los parámetros viajan en el orden de la API (``name``, ``descriptor`` y
``tax_id`` al crear; ``name`` y ``descriptor`` al actualizar; en la lista, ``status``, ``limit`` y
``cursor``) y solo los que vinieron: los ``None`` se omiten. ``deactivate`` y ``reactivate`` van
sin body.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast

from rayacash._encoding import encode_query, path_id
from rayacash._list_object import ListObject
from rayacash._merchant import Merchant, MerchantAction, MerchantStatus
from rayacash._request_options import RequestOptions

if TYPE_CHECKING:
    from rayacash._requestor import APIRequestor

_MERCHANTS = "/v1/payments/merchants"

#: Qué va en cada campo, para el ``TypeError`` de uno que no es un ``str``.
_FIELD_HINTS: dict[str, str] = {
    "name": "el nombre de tu merchant, de 2 a 120 caracteres",
    "descriptor": "el nombre que ve quien paga, de 3 a 40 caracteres",
    "tax_id": "su CUIL o CUIT, 11 dígitos sin guiones",
}


def _merchant_path(merchant_id: str, suffix: str = "") -> str:
    return f"{_MERCHANTS}/{path_id('merchant_id', merchant_id)}{suffix}"


def _require_str(field: str, value: object) -> None:
    if not isinstance(value, str):
        raise TypeError(
            f"{field} tiene que ser un str: {_FIELD_HINTS[field]}, no {type(value).__name__}."
        )


def _create_body(name: str, descriptor: str, tax_id: str) -> dict[str, Any]:
    """El body en el orden de la API (``name``, ``descriptor``, ``tax_id``), validado en ese mismo
    orden.

    Acá, solo la forma que nunca puede andar: los tres son texto. Los largos, los caracteres y los
    términos reservados del descriptor y el CUIL o CUIT los responde la API con ``data.field``.
    """
    _require_str("name", name)
    _require_str("descriptor", descriptor)
    _require_str("tax_id", tax_id)
    return {"name": name, "descriptor": descriptor, "tax_id": tax_id}


def _update_body(name: str | None, descriptor: str | None) -> dict[str, Any]:
    """El body de ``update``, en el orden de la API: solo lo que cambia (los ``None`` se omiten y,
    sin ninguno, va ``{}``)."""
    if name is not None:
        _require_str("name", name)
    if descriptor is not None:
        _require_str("descriptor", descriptor)
    return {"name": name, "descriptor": descriptor}


def _list_query(status: str | None, limit: int | None, cursor: str | None) -> dict[str, str]:
    return encode_query({"status": status, "limit": limit, "cursor": cursor})


class MerchantService:
    """``client.payments.merchants``: las empresas a cuyo nombre cobrás (tus merchants).

    Cada merchant tiene su descriptor, el nombre que ve quien paga en su banco o billetera y en la
    página de pago: con ``client.payments.create(..., merchant=merchant.id)``, el CVU del pago sale
    a nombre de ese descriptor y la plata se acredita en tu cuenta, como la de cualquier pago. Usá
    un ``RayaClient`` con tu clave secreta (``raya_sk_live_…``), siempre desde tu servidor; en un
    sandbox, con su clave de prueba. Si tu cuenta todavía no tiene los merchants habilitados,
    ``PermissionDeniedError`` con ``code == "API_NOT_ENABLED"``. Referencia:
    https://raya.cash/api/payments/merchants
    """

    def __init__(self, requestor: APIRequestor) -> None:
        self._requestor = requestor

    def create(
        self,
        *,
        name: str,
        descriptor: str,
        tax_id: str,
        idempotency_key: str | None = None,
        options: RequestOptions | None = None,
    ) -> Merchant:
        """Da de alta un merchant (``POST /v1/payments/merchants``).

        Antes de crearlo verificamos el descriptor con el banco, así que puede tardar hasta ~45 s
        (el timeout por defecto es de 65 s): responde ``201`` con el merchant ``active``. Si el
        banco no acepta el descriptor, no se crea: ``UnprocessableEntityError`` con
        ``code == "DESCRIPTOR_REJECTED"`` (``error.data["field"] == "descriptor"``): probá con
        otro. Si el banco no responde, tampoco se crea: ``APIError`` con
        ``code == "BANK_UNAVAILABLE"`` y ``error.retry_after``, que el SDK no espera (es de más de
        60 s). Reintentar más tarde, también con la misma ``idempotency_key``, es un intento nuevo
        con el banco. Si llegaste al tope diario de altas, ``RateLimitError`` con
        ``error.data["limit"] == "daily"`` y ``error.retry_after``.

        :param name: El nombre de la empresa: de 2 a 120 caracteres, en una línea. Quien paga ve
            el descriptor, no el nombre.
        :param descriptor: El nombre que ve quien paga: de 3 a 40 caracteres (letras, números,
            espacios y ``.`` ``&`` ``-``), al menos una letra y ningún número de 6 cifras o más. Lo
            guardamos en mayúsculas y sin tildes (``"Panadería Ejemplo"`` queda
            ``"PANADERIA EJEMPLO"``).
        :param tax_id: Su CUIL o CUIT: 11 dígitos, sin guiones. No puede ser el de tu cuenta.
        :param idempotency_key: Recomendada: una por alta, guardada con tu merchant, y la misma si
            reintentás. Si no la pasás, generamos una que protege los reintentos de esta llamada.
        """
        return cast(
            Merchant,
            self._requestor.request(
                "POST",
                _MERCHANTS,
                body=_create_body(name, descriptor, tax_id),
                idempotency_key=idempotency_key,
                options=options,
                expected=Merchant,
            ),
        )

    async def create_async(
        self,
        *,
        name: str,
        descriptor: str,
        tax_id: str,
        idempotency_key: str | None = None,
        options: RequestOptions | None = None,
    ) -> Merchant:
        """Como ``create()``, para asyncio."""
        return cast(
            Merchant,
            await self._requestor.request_async(
                "POST",
                _MERCHANTS,
                body=_create_body(name, descriptor, tax_id),
                idempotency_key=idempotency_key,
                options=options,
                expected=Merchant,
            ),
        )

    def retrieve(self, merchant_id: str, *, options: RequestOptions | None = None) -> Merchant:
        """Un merchant de tu cuenta (``GET /v1/payments/merchants/:id``). Uno que no existe o no
        es tuyo da ``NotFoundError`` con ``code == "MERCHANT_NOT_FOUND"``."""
        return cast(
            Merchant,
            self._requestor.request(
                "GET", _merchant_path(merchant_id), options=options, expected=Merchant
            ),
        )

    async def retrieve_async(
        self, merchant_id: str, *, options: RequestOptions | None = None
    ) -> Merchant:
        """Como ``retrieve()``, para asyncio."""
        return cast(
            Merchant,
            await self._requestor.request_async(
                "GET", _merchant_path(merchant_id), options=options, expected=Merchant
            ),
        )

    def list(
        self,
        *,
        status: MerchantStatus | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        options: RequestOptions | None = None,
    ) -> ListObject[Merchant]:
        """Tus merchants, del más nuevo al más viejo (``GET /v1/payments/merchants``).

        Devuelve una página. Para recorrer todos: ``.auto_paging_iter()``. No se filtra por CUIL ni
        por CUIT (sería un dato personal en la URL): guardá el ``id`` de cada merchant.

        :param status: ``active`` o ``inactive``.
        :param limit: De 1 a 100 por página (por defecto, 20).
        :param cursor: El ``next_cursor`` de la página anterior.
        """
        return cast(
            "ListObject[Merchant]",
            self._requestor.request_list(
                _MERCHANTS, query=_list_query(status, limit, cursor), options=options
            ),
        )

    async def list_async(
        self,
        *,
        status: MerchantStatus | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        options: RequestOptions | None = None,
    ) -> ListObject[Merchant]:
        """Como ``list()``, para asyncio."""
        return cast(
            "ListObject[Merchant]",
            await self._requestor.request_list_async(
                _MERCHANTS, query=_list_query(status, limit, cursor), options=options
            ),
        )

    def update(
        self,
        merchant_id: str,
        *,
        name: str | None = None,
        descriptor: str | None = None,
        idempotency_key: str | None = None,
        options: RequestOptions | None = None,
    ) -> Merchant:
        """Cambia el nombre o el descriptor de un merchant (``POST /v1/payments/merchants/:id``).

        Mandá solo lo que cambia: lo que no pasás queda igual y, si no cambia nada, lo devuelve
        como está. Un descriptor nuevo lo verificamos con el banco, como al crearlo (hasta ~45 s;
        ``DESCRIPTOR_REJECTED`` o ``BANK_UNAVAILABLE``, y entonces no cambia nada, tampoco
        ``name``). Los pagos nuevos salen con el descriptor nuevo y los que ya creaste conservan su
        CVU. Un merchant ``inactive`` no se puede actualizar: ``ConflictError`` con
        ``code == "MERCHANT_STATUS_CONFLICT"`` y su estado en ``error.data``.

        En el estilo global es ``rayacash.Merchant.modify(merchant_id, …)`` (o
        ``merchant.modify(…)``): en un ``Merchant``, que es un ``dict``, ``update`` es
        ``dict.update``.

        :param name: El nombre nuevo: de 2 a 120 caracteres, en una línea.
        :param descriptor: El descriptor nuevo, con las mismas reglas que al crearlo.
        :param idempotency_key: Recomendada. Si no la pasás, generamos una que protege los
            reintentos de esta llamada.
        """
        return cast(
            Merchant,
            self._requestor.request(
                "POST",
                _merchant_path(merchant_id),
                body=_update_body(name, descriptor),
                idempotency_key=idempotency_key,
                options=options,
                expected=Merchant,
            ),
        )

    async def update_async(
        self,
        merchant_id: str,
        *,
        name: str | None = None,
        descriptor: str | None = None,
        idempotency_key: str | None = None,
        options: RequestOptions | None = None,
    ) -> Merchant:
        """Como ``update()``, para asyncio."""
        return cast(
            Merchant,
            await self._requestor.request_async(
                "POST",
                _merchant_path(merchant_id),
                body=_update_body(name, descriptor),
                idempotency_key=idempotency_key,
                options=options,
                expected=Merchant,
            ),
        )

    # --- Acciones: POST /v1/payments/merchants/:id/<acción>, sin body. -----------------------

    def _action(
        self,
        action: MerchantAction,
        merchant_id: str,
        idempotency_key: str | None,
        options: RequestOptions | None,
    ) -> Merchant:
        return cast(
            Merchant,
            self._requestor.request(
                "POST",
                _merchant_path(merchant_id, f"/{action}"),
                idempotency_key=idempotency_key,
                options=options,
                expected=Merchant,
            ),
        )

    async def _action_async(
        self,
        action: MerchantAction,
        merchant_id: str,
        idempotency_key: str | None,
        options: RequestOptions | None,
    ) -> Merchant:
        return cast(
            Merchant,
            await self._requestor.request_async(
                "POST",
                _merchant_path(merchant_id, f"/{action}"),
                idempotency_key=idempotency_key,
                options=options,
                expected=Merchant,
            ),
        )

    def deactivate(
        self,
        merchant_id: str,
        *,
        idempotency_key: str | None = None,
        options: RequestOptions | None = None,
    ) -> Merchant:
        """Desactiva un merchant (``POST /v1/payments/merchants/:id/deactivate``, sin body).

        Los pagos que ya creaste a su nombre siguen igual; uno nuevo con ``merchant`` da
        ``ConflictError`` con ``code == "MERCHANT_STATUS_CONFLICT"``. Si ya estaba ``inactive``,
        lo devuelve igual. Lo volvés a activar con ``reactivate()``.
        """
        return self._action("deactivate", merchant_id, idempotency_key, options)

    async def deactivate_async(
        self,
        merchant_id: str,
        *,
        idempotency_key: str | None = None,
        options: RequestOptions | None = None,
    ) -> Merchant:
        """Como ``deactivate()``, para asyncio."""
        return await self._action_async("deactivate", merchant_id, idempotency_key, options)

    def reactivate(
        self,
        merchant_id: str,
        *,
        idempotency_key: str | None = None,
        options: RequestOptions | None = None,
    ) -> Merchant:
        """Reactiva un merchant que desactivaste (``POST /v1/payments/merchants/:id/reactivate``,
        sin body).

        Si ya estaba ``active``, lo devuelve igual. Uno que desactivamos nosotros
        (``deactivated_by == "raya"``), o cuyo descriptor ya no se puede usar, no se reactiva:
        ``ConflictError`` con ``code == "MERCHANT_STATUS_CONFLICT"`` y su estado en
        ``error.data`` (``status`` y ``deactivated_by``). Si tenés dudas, escribinos a
        soporte@raya.cash.
        """
        return self._action("reactivate", merchant_id, idempotency_key, options)

    async def reactivate_async(
        self,
        merchant_id: str,
        *,
        idempotency_key: str | None = None,
        options: RequestOptions | None = None,
    ) -> Merchant:
        """Como ``reactivate()``, para asyncio."""
        return await self._action_async("reactivate", merchant_id, idempotency_key, options)

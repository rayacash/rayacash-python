"""``client.dedicated_accounts``: un CVU fijo, solo para un cliente que te paga (cuentas dedicadas).

Van con tu clave secreta. El body de ``create`` viaja en el orden de la API (``alias``,
``amount``, ``single_use``, ``description``, ``external_reference`` y ``metadata``) y solo con lo
que vino: los ``None`` se omiten (sin nada, el body es ``{}``) y ``single_use=False`` viaja tal
cual. ``close`` va sin body. El ``cvu`` va en la ruta, codificado como cualquier id: sus 22
dígitos los valida la API.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, cast

from rayacash._dedicated_account import DedicatedAccount
from rayacash._encoding import Amount, canonical_amount, path_id
from rayacash._request_options import RequestOptions

if TYPE_CHECKING:
    from rayacash._requestor import APIRequestor

_DEDICATED_ACCOUNTS = "/v1/dedicated_accounts"


def _account_path(cvu: str, suffix: str = "") -> str:
    return f"{_DEDICATED_ACCOUNTS}/{path_id('cvu', cvu)}{suffix}"


def _create_body(
    alias: str | None,
    amount: Amount | None,
    single_use: bool | None,
    description: str | None,
    external_reference: str | None,
    metadata: Mapping[str, str] | None,
) -> dict[str, Any]:
    """El body en el orden de la API, validado en ese mismo orden.

    Acá, solo la forma que nunca puede andar: ``amount``, si viene, con ``canonical_amount`` (sin
    él, la cuenta acepta cualquier monto y ``amount`` no viaja), y ``metadata``, un dict. El alias,
    ``single_use`` (``True`` o ``False``), los textos y los rangos los responde la API con
    ``data.field``.
    """
    exact = canonical_amount(amount) if amount is not None else None
    if metadata is not None and not isinstance(metadata, Mapping):
        raise TypeError('metadata tiene que ser un dict de str a str, como {"cliente_id": "8812"}.')
    return {
        "alias": alias,
        "amount": exact,
        "single_use": single_use,
        "description": description,
        "external_reference": external_reference,
        "metadata": metadata,
    }


class DedicatedAccountService:
    """``client.dedicated_accounts``: un CVU fijo, solo para un cliente que te paga.

    Cada cuenta dedicada es un CVU solo para esa cuenta, con su alias. Toda transferencia que
    llega a una cuenta ``active`` (si tiene ``amount``, por exactamente ese monto) se suma a tu
    saldo como un cobro, con el plazo de liquidación de tu cuenta, y te avisamos con el webhook
    ``dedicated_account.transfer_received``; la que no aceptamos se la devolvemos a quien la hizo
    (``dedicated_account.transfer_returned``; si no se puede devolver, la resolvemos por soporte).
    No hay un listado: los webhooks son el registro de lo que aceptamos y devolvemos. Una cuenta de
    un solo uso (``single_use=True``) acepta una sola transferencia y se cierra sola.

    Usá un ``RayaClient`` con tu clave secreta (``raya_sk_live_…``), siempre desde tu servidor.
    Todavía no está disponible en un sandbox (``PermissionDeniedError`` con
    ``code == "SANDBOX_NOT_SUPPORTED"``). Si tu cuenta todavía no tiene las cuentas dedicadas
    habilitadas, la API responde ``PermissionDeniedError`` con ``code == "API_NOT_ENABLED"``:
    escribinos a soporte@raya.cash. Referencia: https://raya.cash/api/dedicated-accounts
    """

    def __init__(self, requestor: APIRequestor) -> None:
        self._requestor = requestor

    def create(
        self,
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
        """Crea una cuenta dedicada (``POST /v1/dedicated_accounts``).

        Damos de alta el CVU, así que puede tardar hasta ~45 s (el timeout por defecto es de 65 s):
        responde ``201`` con la cuenta ``active``, su ``cvu`` y su ``alias``.

        Necesita tu negocio configurado y con su nombre comercial aprobado: si no,
        ``PermissionDeniedError`` con ``code == "MERCHANT_NOT_CONFIGURED"`` o, si solo falta el
        nombre comercial, ``"BUSINESS_NAME_REQUIRED"``.

        Si el alias que pediste no está disponible, no se crea: ``UnprocessableEntityError`` con
        ``code == "ALIAS_UNAVAILABLE"`` (``error.data["field"] == "alias"``): probá con otro,
        también si te lo respondemos al reintentar. Si no pudimos dar de alta el CVU, tampoco:
        ``APIError`` con ``code == "BANK_UNAVAILABLE"`` y ``error.retry_after``, que el SDK no
        espera (es de más de 60 s); reintentar más tarde, también con la misma
        ``idempotency_key``, es un intento nuevo. En cambio, si no te llegó la respuesta
        (``APIConnectionError``) o el error es ``APIError`` con ``code == "INTERNAL_ERROR"`` o
        ``IdempotencyError`` con ``code == "IDEMPOTENCY_KEY_IN_USE"``, la cuenta puede haberse
        creado: reintentá más tarde con la misma ``idempotency_key`` (``error.idempotency_key``),
        nunca con otra. Cada alta que intentás, también las que no se crearon, suma a un tope por
        día: pasado, ``RateLimitError`` con ``error.data["limit"] == "daily"`` y
        ``error.retry_after``. Creá de a una: varias a la vez pueden dar ``APIError`` con
        ``code == "TEMPORARILY_UNAVAILABLE"``.

        :param alias: El alias que querés: de 6 a 20 caracteres (letras sin tildes ni ñ, números,
            punto o guion), que empiece y termine con una letra o un número; lo guardamos en
            minúsculas. Sin él, le generamos uno (si no lo pudimos registrar, la cuenta vuelve con
            ``alias`` en ``None``).
        :param amount: El único monto que acepta, en pesos, hasta 2 decimales: una transferencia
            por otro monto se la devolvemos a quien la hizo. Sin él, acepta cualquier monto hasta
            99999999.99 por transferencia.
        :param single_use: ``True`` para una cuenta de un solo uso: acepta una sola transferencia
            y, con la primera que aceptamos (si tiene ``amount``, solo una por ese monto), la
            cerramos sola (``status`` en ``"closed"`` y ``closed_by`` en ``"single_use"``). Te
            llegan ``dedicated_account.transfer_received`` y ``dedicated_account.closed``, en
            cualquier orden. Las que no aceptamos no la usan, y las que llegan después se las
            devolvemos a quien las hizo (``account_closed``). Sin él (o con ``False``), recibe
            hasta que la cerrás.
        :param description: Tu descripción de la cuenta (hasta 255 caracteres).
        :param external_reference: Tu identificador (por ejemplo, el de tu cliente). Vuelve en la
            cuenta y en los eventos de sus transferencias.
        :param metadata: Hasta 20 pares clave-valor de texto. Vuelven en la cuenta y en los
            eventos de sus transferencias.
        :param idempotency_key: Recomendada: una por cuenta, guardada con tu cliente, y la misma si
            reintentás. Si no la pasás, generamos una que protege los reintentos de esta llamada.
        """
        return cast(
            DedicatedAccount,
            self._requestor.request(
                "POST",
                _DEDICATED_ACCOUNTS,
                body=_create_body(
                    alias, amount, single_use, description, external_reference, metadata
                ),
                idempotency_key=idempotency_key,
                options=options,
                expected=DedicatedAccount,
            ),
        )

    async def create_async(
        self,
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
        """Como ``create()``, para asyncio."""
        return cast(
            DedicatedAccount,
            await self._requestor.request_async(
                "POST",
                _DEDICATED_ACCOUNTS,
                body=_create_body(
                    alias, amount, single_use, description, external_reference, metadata
                ),
                idempotency_key=idempotency_key,
                options=options,
                expected=DedicatedAccount,
            ),
        )

    def retrieve(self, cvu: str, *, options: RequestOptions | None = None) -> DedicatedAccount:
        """Una cuenta dedicada tuya, por su CVU (``GET /v1/dedicated_accounts/:cvu``).

        Pasá el CVU como texto (un ``str``): como número perdería los ceros del principio. Una que
        no existe o no es tuya da ``NotFoundError`` con ``code == "DEDICATED_ACCOUNT_NOT_FOUND"``.
        """
        return cast(
            DedicatedAccount,
            self._requestor.request(
                "GET", _account_path(cvu), options=options, expected=DedicatedAccount
            ),
        )

    async def retrieve_async(
        self, cvu: str, *, options: RequestOptions | None = None
    ) -> DedicatedAccount:
        """Como ``retrieve()``, para asyncio."""
        return cast(
            DedicatedAccount,
            await self._requestor.request_async(
                "GET", _account_path(cvu), options=options, expected=DedicatedAccount
            ),
        )

    def close(
        self,
        cvu: str,
        *,
        idempotency_key: str | None = None,
        options: RequestOptions | None = None,
    ) -> DedicatedAccount:
        """Cierra una cuenta dedicada (``POST /v1/dedicated_accounts/:cvu/close``, sin body).

        Es definitivo: deja de aceptar transferencias y las que lleguen después se las devolvemos a
        quien las hizo (``account_closed``). Responde la cuenta ``closed`` (``closed_by`` en
        ``"account"``) y te avisamos con ``dedicated_account.closed``. Si ya estaba cerrada
        (también una de un solo uso que ya se usó), la devuelve como está. No confundir con
        ``client.close()``, que cierra las conexiones del cliente.

        El CVU y su alias no se reusan, salvo que tu negocio tenga vencimiento: después de
        ``expires_at`` pueden pasar a otra cuenta tuya. Si ya venció, no la cierres por su CVU:
        cerrarías la que hoy lo tiene.

        :param idempotency_key: Recomendada. Si no la pasás, generamos una que protege los
            reintentos de esta llamada.
        """
        return cast(
            DedicatedAccount,
            self._requestor.request(
                "POST",
                _account_path(cvu, "/close"),
                idempotency_key=idempotency_key,
                options=options,
                expected=DedicatedAccount,
            ),
        )

    async def close_async(
        self,
        cvu: str,
        *,
        idempotency_key: str | None = None,
        options: RequestOptions | None = None,
    ) -> DedicatedAccount:
        """Como ``close()``, para asyncio."""
        return cast(
            DedicatedAccount,
            await self._requestor.request_async(
                "POST",
                _account_path(cvu, "/close"),
                idempotency_key=idempotency_key,
                options=options,
                expected=DedicatedAccount,
            ),
        )

"""``client.reconciliations``: dónde está una transferencia que te hicieron, por su COELSA ID.

Va con tu clave secreta. ``create`` manda solo ``{"coelsa_id": ...}``, tal como lo pasaste: los
espacios y las minúsculas los saca la API, que también valida el formato (22 letras y números).
El COELSA ID viaja solo en el body, nunca en la ruta ni en la query, así que el SDK nunca lo
loguea. Es solo una consulta: no lleva ``Idempotency-Key`` (``idempotent=False``, como el helper
del sandbox) y reintentarla no cambia nada.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

from rayacash._reconciliation import Reconciliation
from rayacash._request_options import RequestOptions

if TYPE_CHECKING:
    from rayacash._requestor import APIRequestor

_RECONCILIATIONS = "/v1/reconciliations"


def _create_body(coelsa_id: str) -> dict[str, str]:
    """El body: ``coelsa_id``, tal cual. Acá solo se mira que sea texto; el formato lo responde la
    API (``PARAMETER_INVALID``, con ``data.field`` en ``coelsa_id``)."""
    if not isinstance(coelsa_id, str):
        raise TypeError(
            "coelsa_id tiene que ser un str: el COELSA ID del comprobante de la transferencia "
            f"(22 letras y números), no {type(coelsa_id).__name__}."
        )
    return {"coelsa_id": coelsa_id}


class ReconciliationService:
    """``client.reconciliations``: dónde está una transferencia que te hicieron, por su COELSA ID.

    Si alguien te dice que te transfirió y no tenés el webhook, consultala: te decimos si ya la
    registramos, si la recibimos y el aviso está por llegar, si llegó pero no suma a tu saldo o
    qué hacer. Sirve para las transferencias a tu CVU, a tus pagos (de la API, de un link de pago,
    de Raya.js o de Raya Connect a tu nombre) y a tus cuentas dedicadas. No sirve para las
    transferencias a los CVUs de tus clientes de Raya PSP ni para los pagos que tu app de Raya
    Connect cobra para tus cuentas conectadas: esas responden ``not_found``. La excepción es una
    transferencia a un cliente de Raya PSP que ya registramos: responde ``listed``, con
    ``destination`` en ``account`` y ``listed`` en ``None``. Es solo una consulta: no acredita ni
    devuelve nada.

    Usá un ``RayaClient`` con tu clave secreta, siempre desde tu servidor. No está disponible en un
    sandbox (``PermissionDeniedError`` con ``code == "SANDBOX_NOT_SUPPORTED"``): como solo
    consulta, probala con la clave secreta de tu cuenta (``raya_sk_live_…``).
    Referencia: https://raya.cash/api/reconciliations
    """

    def __init__(self, requestor: APIRequestor) -> None:
        self._requestor = requestor

    def create(self, *, coelsa_id: str, options: RequestOptions | None = None) -> Reconciliation:
        """Consulta dónde está una transferencia que te hicieron (``POST /v1/reconciliations``).

        Es solo una consulta: no acredita, no devuelve ni cambia nada. Responde siempre ``200``
        con una ``Reconciliation``, también si no la encontramos (``status == "not_found"`` no es
        un error). Lo que pasó está en ``status``:

        - ``listed``: ya la registramos: está en tus movimientos, en el objeto de ``listed`` (el
          ``Payment``, la ``Transfer`` o la ``DedicatedAccountTransfer`` donde la ves). Mirá el
          ``status`` de ese objeto: entregá solo con un pago ``succeeded``, una transferencia
          ``completed`` o una transferencia de cuenta dedicada ``received`` (un pago ``failed`` o
          ``refunded``, o una transferencia ``returned``, no suman a tu saldo). Si ``listed`` es
          ``None`` (lo que no tiene un objeto en esta API: por ejemplo, un pago de la integración
          anterior, o una transferencia a una cuenta dedicada que no aceptamos y todavía estamos
          devolviendo), no la des por cobrada: mirala en Transacciones, en el dashboard.
        - ``received``: la recibimos y el aviso de la red de transferencias está por llegar. No
          entregues nada todavía. Cuando llega el aviso, te mandamos el webhook de siempre:
          ``transfer.received`` en tu CVU, ``payment.succeeded`` (o ``payment.failed``, si
          transfirieron de menos) en un pago y ``dedicated_account.transfer_received`` (o
          ``dedicated_account.transfer_returned``, si no la aceptamos) en una cuenta dedicada. Si
          el pago ya no la toma, no hay evento: la conciliación pasa a decir ``returned``. Si
          pasaron más de 24 h y el aviso no llegó, sale ``support``.
        - ``returned``: llegó, pero ningún pago la tomó y no suma a tu saldo. Normalmente se la
          devolvemos automáticamente a quien la hizo: ``returned`` dice en qué está. No entregues
          nada. Con ``returning`` o ``returned``, si quien te pagó todavía te debe, pedile que
          vuelva a pagar; con ``review`` o ``closed``, escribinos a soporte@raya.cash con el
          comprobante.
        - ``not_credited``: es para tu cuenta, pero no figura como acreditada. Si a quien la
          envió le figura como hecha, que lo consulte con su banco o billetera.
        - ``support``: es para tu cuenta, pero no la podemos resolver sola: escribinos a
          soporte@raya.cash con el comprobante.
        - ``not_found``: no hay una transferencia a tu cuenta con ese COELSA ID. No distinguimos
          una que no existe de una que no es tuya (o que salió de tu cuenta).

        Nunca entregues con ``received``. En ``listed``, mirá el ``status`` del objeto: entregá
        solo con un ``Payment`` ``succeeded``, una ``Transfer`` ``completed`` o una
        ``DedicatedAccountTransfer`` ``received``.

        No lleva ``idempotency_key``: solo consulta, así que reintentarla no cambia nada (pasarla,
        también en ``options``, es ``TypeError``). Un COELSA ID con otro formato da
        ``InvalidRequestError`` con ``code == "PARAMETER_INVALID"`` y
        ``error.param == "coelsa_id"``. Si no pudimos consultar la transferencia, ``APIError``
        con ``code == "BANK_UNAVAILABLE"`` (o ``TEMPORARILY_UNAVAILABLE``) y un
        ``error.retry_after`` corto: el SDK la reintenta sola y, si sigue, levanta el error.

        :param coelsa_id: El COELSA ID de la transferencia: está en el comprobante (en algunos
            bancos figura como «Código de identificación») y tiene 22 letras y números. Es el
            mismo identificador que ``reference`` en una ``Transfer`` o en una
            ``DedicatedAccountTransfer``. Pasalo tal como te lo dieron: los espacios y las
            minúsculas los sacamos nosotros.
        """
        return cast(
            Reconciliation,
            self._requestor.request(
                "POST",
                _RECONCILIATIONS,
                body=_create_body(coelsa_id),
                options=options,
                expected=Reconciliation,
                idempotent=False,
            ),
        )

    async def create_async(
        self, *, coelsa_id: str, options: RequestOptions | None = None
    ) -> Reconciliation:
        """Como ``create()``, para asyncio."""
        return cast(
            Reconciliation,
            await self._requestor.request_async(
                "POST",
                _RECONCILIATIONS,
                body=_create_body(coelsa_id),
                options=options,
                expected=Reconciliation,
                idempotent=False,
            ),
        )

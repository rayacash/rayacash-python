"""Conciliar una transferencia: dónde está una que te hicieron, por su COELSA ID.

Solo consulta (POST /v1/reconciliations): no acredita, no devuelve ni mueve nada. Va con tu
clave secreta y todavía no está disponible en un sandbox (SANDBOX_NOT_SUPPORTED). El COELSA ID
está en el comprobante de la transferencia (en algunos bancos figura como «Código de
identificación»): 22 letras y números.

    RAYA_SECRET_KEY=raya_sk_live_… python examples/conciliar_una_transferencia.py <coelsa_id>
"""

from __future__ import annotations

import sys

import rayacash

# Registrada no quiere decir cobrada: con qué status del objeto de listed se entrega, según su
# object. Un pago failed o refunded, o una transferencia a una cuenta dedicada returned, no suman a
# tu saldo.
DELIVER_ON = {
    "payment": "succeeded",
    "transfer": "completed",
    "dedicated_account.transfer": "received",
}


def describe_listed(
    listed: rayacash.Payment | rayacash.Transfer | rayacash.DedicatedAccountTransfer | None,
) -> str:
    """Ya la registramos: está en tus movimientos, en el objeto de listed. Mirá su status."""
    if listed is None:
        # Lo que no tiene un objeto en esta API (por ejemplo, un pago de la integración anterior, o
        # una transferencia a una cuenta dedicada que no aceptamos y todavía estamos devolviendo).
        return (
            "Está registrada, pero sin un objeto en esta API: no la des por cobrada, mirala en "
            "Transacciones, en el dashboard."
        )
    if isinstance(listed, rayacash.Payment):
        what = f"un pago {listed.status} ({listed.id})"
    elif isinstance(listed, rayacash.Transfer):
        what = f"un depósito {listed.status} ({listed.id})"
    else:
        what = (
            f"una transferencia {listed.status} ({listed.id}) a la cuenta dedicada "
            f"{listed.dedicated_account}"
        )
    if listed.status == DELIVER_ON.get(listed.object):
        return f"Está registrada como {what}: suma a tu saldo, podés entregar."
    return f"Está registrada como {what}: no suma a tu saldo, no entregues nada."


def describe_returned(returned: rayacash.Reconciliation.Returned | None) -> str:
    """Llegó, pero ningún pago la tomó y no suma a tu saldo: returned dice en qué está la
    devolución. Normalmente se la devolvemos automáticamente a quien la hizo, pero no siempre."""
    arrived = "Llegó, pero ningún pago la tomó y no suma a tu saldo"
    if returned is None:
        return f"{arrived}: no entregues nada."
    # returned.reason: por qué no se acreditó (None en una cuenta dedicada).
    detail = returned.status if returned.reason is None else f"{returned.status}, {returned.reason}"
    if returned.status == "returning":
        return (
            f"{arrived}: se la estamos devolviendo a quien la hizo ({detail}). Si todavía te debe, "
            "pedile que vuelva a pagar."
        )
    if returned.status == "returned":
        return (
            f"{arrived}: se la devolvimos a quien la hizo ({detail}). Si todavía te debe, pedile "
            "que vuelva a pagar."
        )
    if returned.status == "review":
        return (
            f"{arrived}: la estamos revisando antes de devolverla ({detail}). Escribinos a "
            "soporte@raya.cash con el comprobante."
        )
    if returned.status == "closed":
        return (
            f"{arrived}: no la devolvemos automáticamente ({detail}). Escribinos a "
            "soporte@raya.cash con el comprobante."
        )
    # returned.status es un string abierto: pueden sumarse valores.
    return f"{arrived} ({detail}): no entregues nada."


def describe(reconciliation: rayacash.Reconciliation) -> str:
    """Qué pasó y qué hacer, en una línea. Sin transfer.payer_name: es un dato personal y esta
    línea puede terminar en tus logs."""
    status = reconciliation.status
    if status == "listed":
        return describe_listed(reconciliation.listed)
    if status == "received":
        # Todavía no entregues nada: el aviso está por llegar, con el webhook de siempre.
        return "La recibimos y el aviso está por llegar: esperá el webhook antes de entregar."
    if status == "returned":
        return describe_returned(reconciliation.returned)
    if status == "not_credited":
        return (
            "No figura como acreditada: si a quien la envió le figura como hecha, que lo "
            "consulte con su banco o billetera."
        )
    if status == "support":
        return "No la podemos resolver sola: escribinos a soporte@raya.cash con el comprobante."
    if status == "not_found":
        return (
            "No hay una transferencia a tu cuenta con ese COELSA ID: revisá que esté bien "
            "escrito o, si la hicieron hace unos minutos, probá de nuevo en un rato."
        )
    # status es un string abierto: pueden sumarse valores.
    return f"Un estado nuevo ({status}): mirá https://raya.cash/api/reconciliations."


def main() -> None:
    if len(sys.argv) != 2:
        print(__doc__)
        return
    with rayacash.RayaClient() as client:
        try:
            # Tal como te lo pasaron: los espacios y las minúsculas los sacamos nosotros.
            reconciliation = client.reconciliations.create(coelsa_id=sys.argv[1])
        except rayacash.InvalidRequestError as error:
            # PARAMETER_INVALID con error.param == "coelsa_id": el mensaje dice qué está mal.
            print(f"No se pudo consultar: {error.message}")
            return
        except rayacash.APIError as error:
            if error.code not in ("BANK_UNAVAILABLE", "TEMPORARILY_UNAVAILABLE"):
                raise
            # El SDK ya reintentó: no pudimos consultar la transferencia en este momento.
            print("No pudimos consultar la transferencia: probá de nuevo en unos minutos.")
            return
    print(f"{reconciliation.coelsa_id}: {reconciliation.status} ({reconciliation.destination})")
    print(describe(reconciliation))


if __name__ == "__main__":
    main()

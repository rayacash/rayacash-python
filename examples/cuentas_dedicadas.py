"""Cuentas dedicadas: darle a un cliente un CVU fijo, consultarlo, cerrarlo y procesar sus eventos.

Si tu cuenta todavía no tiene las cuentas dedicadas habilitadas, la API responde 403
API_NOT_ENABLED: escribinos a soporte@raya.cash. Van con tu clave secreta y todavía no están
disponibles en un sandbox (SANDBOX_NOT_SUPPORTED).
ATENCIÓN: crea un CVU real. «crear» da de alta un CVU que recibe transferencias de verdad hasta
que cerrás la cuenta, y «cerrar» es definitivo. El CVU y su alias no se reusan, salvo que tu
negocio tenga vencimiento: después de expires_at pueden pasar a otra cuenta tuya, así que no
cierres por su CVU una que ya venció (cerrarías la que hoy lo tiene).

Con RAYA_SECRET_KEY=raya_sk_live_… en el entorno:

    python examples/cuentas_dedicadas.py crear <referencia> [monto] [alias]
    python examples/cuentas_dedicadas.py consultar <cvu>
    python examples/cuentas_dedicadas.py cerrar <cvu>
"""

from __future__ import annotations

import sys
import uuid
from decimal import Decimal

import rayacash


def create(
    client: rayacash.RayaClient,
    reference: str,
    amount: Decimal | None = None,
    alias: str | None = None,
) -> None:
    # En tu sistema: generá la clave, guardala con tu cliente ANTES de llamar y reusala si
    # reintentás. Damos de alta el CVU: puede tardar hasta ~45 s.
    key = str(uuid.uuid4())
    try:
        account = client.dedicated_accounts.create(
            alias=alias,  # sin alias, le generamos uno
            amount=amount,  # sin monto, acepta cualquiera
            external_reference=reference,
            metadata={"referencia": reference},
            idempotency_key=key,
        )
    except rayacash.InvalidRequestError as error:
        # Por ejemplo, un alias con caracteres que no van (error.param == "alias").
        print(f"No se pudo crear: {error.message} ({error.param})")
        return
    except rayacash.UnprocessableEntityError as error:
        # ALIAS_UNAVAILABLE: «Ese alias no está disponible. Probá con otro.»
        print(f"No se creó ({error.code}): {error.message}")
        return
    except rayacash.APIError as error:
        if error.code != "BANK_UNAVAILABLE":
            raise
        # No pudimos dar de alta el CVU: no se creó nada. El SDK no espera error.retry_after (es
        # largo).
        print(f"No se creó: probá de nuevo en {error.retry_after} s.")
        return

    # Lo que le mostrás a tu cliente: el CVU, el alias (si es None, solo el CVU) y el titular.
    print(f"Cuenta {account.cvu} ({account.status}), alias {account.alias}")
    print(f"Titular: {account.holder_name}")
    if account.amount is not None:
        print(f"Acepta solo transferencias de ${account.amount}: otro monto se devuelve.")


def retrieve(client: rayacash.RayaClient, cvu: str) -> None:
    try:
        account = client.dedicated_accounts.retrieve(cvu)  # el CVU como texto, nunca un número
    except rayacash.NotFoundError:
        print(f"{cvu} no es una de tus cuentas dedicadas (DEDICATED_ACCOUNT_NOT_FOUND).")
        return
    print(f"Cuenta {account.cvu}: {account.status} ({account.external_reference})")


def close(client: rayacash.RayaClient, cvu: str) -> None:
    # Es definitivo: lo que llegue después se lo devolvemos a quien lo transfirió.
    account = client.dedicated_accounts.close(cvu, idempotency_key=str(uuid.uuid4()))
    print(f"Cuenta {account.cvu}: {account.status} ({account.closed_by}, {account.closed_at})")


def handle_event(event: rayacash.Event, processed: set[str]) -> None:
    """Para tu endpoint de webhooks: los eventos son el registro de lo que aceptamos y devolvemos
    (no hay un listado). Un evento puede llegar más de una vez: deduplicá cada transferencia por
    su id (dat_…) y los demás eventos por event.id (una cuenta no tiene id)."""
    obj = event.data.object
    if isinstance(obj, rayacash.DedicatedAccountTransfer):
        if obj.id in processed:
            return
        processed.add(obj.id)
        if event.type == "dedicated_account.transfer_received":
            # Se sumó a tu saldo como un cobro. payer son datos personales: no los loguees.
            print(f"Recibimos ${obj.amount} en {obj.dedicated_account} ({obj.external_reference})")
        elif event.type == "dedicated_account.transfer_returned":
            # amount_mismatch, account_closed, account_unavailable o amount_not_supported (pueden
            # sumarse otros).
            print(f"Devolvimos ${obj.amount} a quien transfirió: {obj.return_reason}")
    elif isinstance(obj, rayacash.DedicatedAccount):
        if event.id in processed:
            return
        processed.add(event.id)
        print(f"{event.type}: {obj.cvu} quedó {obj.status}")


def main() -> None:
    command, args = (sys.argv[1], sys.argv[2:]) if len(sys.argv) > 1 else ("", [])
    with rayacash.RayaClient() as client:
        if command == "crear":
            amount = Decimal(args[1]) if len(args) > 1 else None
            alias = args[2] if len(args) > 2 else None
            create(client, args[0], amount, alias)
        elif command == "consultar":
            retrieve(client, args[0])
        elif command == "cerrar":
            close(client, args[0])
        else:
            print(__doc__)


if __name__ == "__main__":
    main()

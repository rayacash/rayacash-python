"""Cobrar a nombre de tus merchants: darlos de alta, cobrar a su nombre, listarlos y desactivarlos.

Necesita los merchants habilitados en tu cuenta (están en piloto: si no, API_NOT_ENABLED).
ATENCIÓN: con una clave real, «crear» verifica el descriptor con el banco y da de alta el merchant,
y «cobrar» crea un pago real que reserva un CVU hasta que vence. Para probar sin mover plata, usá
la clave secreta de prueba de un sandbox (raya_sk_test_…).

Con RAYA_SECRET_KEY en el entorno:

    python examples/cobrar_con_merchants.py crear <nombre> <descriptor> <cuit>
    python examples/cobrar_con_merchants.py cobrar <mch_…> <monto>
    python examples/cobrar_con_merchants.py listar
    python examples/cobrar_con_merchants.py desactivar <mch_…>
    python examples/cobrar_con_merchants.py reactivar <mch_…>
"""

from __future__ import annotations

import sys
import uuid
from decimal import Decimal

import rayacash


def create(client: rayacash.RayaClient, name: str, descriptor: str, tax_id: str) -> None:
    # En tu sistema: generá la clave, guardala con tu comercio ANTES de llamar y reusala si
    # reintentás. Verificar el descriptor con el banco puede tardar hasta ~45 s.
    key = str(uuid.uuid4())
    try:
        merchant = client.payments.merchants.create(
            name=name, descriptor=descriptor, tax_id=tax_id, idempotency_key=key
        )
    except rayacash.InvalidRequestError as error:
        # Por ejemplo, un descriptor con caracteres que no van (error.param == "descriptor").
        print(f"No se pudo crear: {error.message} ({error.param})")
        return
    except rayacash.UnprocessableEntityError as error:
        # DESCRIPTOR_REJECTED: el banco no aceptó el descriptor. Probá con otro.
        print(f"No se creó ({error.code}): {error.message}")
        return
    except rayacash.APIError as error:
        if error.code != "BANK_UNAVAILABLE":
            raise
        # El banco no respondió: no se creó nada. El SDK no espera error.retry_after (es largo).
        print(f"No se creó: probá de nuevo en {error.retry_after} s.")
        return

    print(f"Merchant {merchant.id}: {merchant.descriptor} ({merchant.status})")
    print(f"Cobrale con: python examples/cobrar_con_merchants.py cobrar {merchant.id} 15000")


def charge(client: rayacash.RayaClient, merchant_id: str, amount: Decimal) -> None:
    try:
        payment = client.payments.create(
            amount=amount, merchant=merchant_id, idempotency_key=str(uuid.uuid4())
        )
    except rayacash.NotFoundError:
        print(f"{merchant_id} no es uno de tus merchants (MERCHANT_NOT_FOUND).")
        return
    except rayacash.ConflictError as error:
        # MERCHANT_STATUS_CONFLICT: está inactive (error.data dice quién lo desactivó).
        print(f"No se puede cobrar a su nombre: {error.message} ({error.data})")
        return

    # El CVU sale a nombre de su descriptor; payment.get("merchant") es su id.
    print(f"Pago {payment.id} de {payment.get('merchant')}: {payment.status}")
    print(f"Transferí ${payment.amount} al CVU {payment.bank_transfer.cvu}")
    print(f"O pagá en {payment.checkout_url}")


def list_active(client: rayacash.RayaClient) -> None:
    for merchant in client.payments.merchants.list(status="active", limit=100).auto_paging_iter():
        print(merchant.id, merchant.descriptor, merchant.name)


def deactivate(client: rayacash.RayaClient, merchant_id: str) -> None:
    merchant = client.payments.merchants.deactivate(merchant_id)
    print(f"Merchant {merchant.id}: {merchant.status} ({merchant.deactivated_by})")


def reactivate(client: rayacash.RayaClient, merchant_id: str) -> None:
    try:
        merchant = client.payments.merchants.reactivate(merchant_id)
    except rayacash.ConflictError as error:
        # Uno que desactivamos nosotros (deactivated_by == "raya"), o cuyo descriptor ya no se
        # puede usar, no se puede reactivar.
        print(f"No se puede reactivar: {error.data}. Escribinos a soporte@raya.cash.")
        return
    print(f"Merchant {merchant.id}: {merchant.status}")


def main() -> None:
    command, args = (sys.argv[1], sys.argv[2:]) if len(sys.argv) > 1 else ("", [])
    with rayacash.RayaClient() as client:
        if command == "crear":
            create(client, args[0], args[1], args[2])
        elif command == "cobrar":
            charge(client, args[0], Decimal(args[1]))
        elif command == "listar":
            list_active(client)
        elif command == "desactivar":
            deactivate(client, args[0])
        elif command == "reactivar":
            reactivate(client, args[0])
        else:
            print(__doc__)


if __name__ == "__main__":
    main()

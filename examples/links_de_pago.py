"""Links de pago: crear un producto, armar un link para compartir (o uno por pedido), ver sus pagos,
eliminarlo y volver a activarlo.

Van con tu clave secreta y necesitan tu negocio configurado y con su nombre comercial aprobado (si
no, MERCHANT_NOT_CONFIGURED o BUSINESS_NAME_REQUIRED). Todavía no están disponibles en un sandbox
(SANDBOX_NOT_SUPPORTED).
ATENCIÓN: crea links reales. Quien abra uno lo puede pagar, y ese pago se acredita en tu cuenta.

Con RAYA_SECRET_KEY=raya_sk_live_… en el entorno:

    python examples/links_de_pago.py producto <nombre> <precio>
    python examples/links_de_pago.py link <prod_…>
    python examples/links_de_pago.py pedido <número> <total>
    python examples/links_de_pago.py listar
    python examples/links_de_pago.py pagos <plink_…>
    python examples/links_de_pago.py eliminar <plink_…>
    python examples/links_de_pago.py activar <plink_…>
"""

from __future__ import annotations

import sys
import uuid
from decimal import Decimal

import rayacash


def create_product(client: rayacash.RayaClient, name: str, unit_price: Decimal) -> None:
    # Se hace una sola vez: guardá su id y ponelo en todos los links que quieras. En tu sistema,
    # generá la clave, guardala con tu artículo ANTES de llamar y reusala si reintentás.
    key = str(uuid.uuid4())
    try:
        product = client.products.create(name=name, unit_price=unit_price, idempotency_key=key)
    except rayacash.InvalidRequestError as error:
        # Por ejemplo, un precio con más de 2 decimales (error.param == "unit_price").
        print(f"No se pudo crear: {error.message} ({error.param})")
        return
    except (rayacash.PermissionDeniedError, rayacash.UnprocessableEntityError) as error:
        explain(error)
        return
    print(f"Producto {product.id}: {product.name}, ${product.unit_price}")
    print(f"Creá su link con: python examples/links_de_pago.py link {product.id}")


def create_link(client: rayacash.RayaClient, product_id: str) -> None:
    try:
        link = client.payment_links.create(
            items=[{"product": product_id}], idempotency_key=str(uuid.uuid4())
        )
    except (rayacash.NotFoundError, rayacash.ConflictError) as error:
        # PRODUCT_NOT_FOUND o PRODUCT_ARCHIVED: error.data dice cuál de los ítems.
        print(f"No se creó ({error.code}): {error.message} {error.data}")
        return
    except (rayacash.PermissionDeniedError, rayacash.UnprocessableEntityError) as error:
        explain(error)
        return
    show(link)


def create_order_link(client: rayacash.RayaClient, number: str, total: Decimal) -> None:
    """Un link por pedido: un ítem suelto con el total, de una unidad, que se agota con el
    primer pago."""
    try:
        link = client.payment_links.create(
            items=[{"name": f"Pedido {number}", "unit_price": total}],
            max_quantity=1,
            max_payments=1,
            # Los datos que pedís los ves en Negocios › Links de pago: no llegan por la API ni por
            # los webhooks.
            collect={"email": True, "phone": True},
            idempotency_key=str(uuid.uuid4()),
        )
    except (rayacash.PermissionDeniedError, rayacash.UnprocessableEntityError) as error:
        explain(error)
        return
    # En tu sistema: guardá link.id con el pedido. Es el metadata["payment_link"] de su pago.
    show(link)


def explain(error: rayacash.RayaError) -> None:
    if error.code in ("MERCHANT_NOT_CONFIGURED", "BUSINESS_NAME_REQUIRED"):
        print("Completá tu negocio en https://raya.cash/dashboard/settings/business y reintentá.")
    else:
        # Por ejemplo, LIMIT_EXCEEDED: llegaste a un máximo, y error.data["limit"] dice a cuál (los
        # links activos, los productos…).
        print(f"No se pudo ({error.code}): {error.message}")


def show(link: rayacash.PaymentLink) -> None:
    print(f"Link {link.id} ({link.status}): {link.title}")
    for item in link["items"]:  # por clave: link.items es el método items() de dict
        print(f"- {item.name}: ${item.unit_price}")
    print(f"Compartilo: {link.checkout_url}")


def list_active(client: rayacash.RayaClient) -> None:
    for link in client.payment_links.list(status="active", limit=100).auto_paging_iter():
        print(f"{link.id} {link.title}: {link.paid_count} pagos, ${link.paid_amount}")


def list_payments(client: rayacash.RayaClient, payment_link_id: str) -> None:
    try:
        page = client.payment_links.list_payments(payment_link_id, status="succeeded", limit=100)
    except rayacash.NotFoundError:
        print(f"{payment_link_id} no es uno de tus links (PAYMENT_LINK_NOT_FOUND).")
        return
    for payment in page.auto_paging_iter():
        # metadata dice qué se pagó: item (no viene en un link de monto abierto) y quantity.
        item = payment.metadata.get("item", "monto abierto")
        quantity = payment.metadata["quantity"]
        print(f"{payment.id}: ${payment.amount_received} ({quantity} de {item})")


def delete(client: rayacash.RayaClient, payment_link_id: str) -> None:
    # No borra nada: su página deja de aceptar pagos y el link queda inactive, con sus pagos.
    link = client.payment_links.delete(payment_link_id)
    print(f"Link {link.id}: {link.status} ({link.deactivated_at})")


def activate(client: rayacash.RayaClient, payment_link_id: str) -> None:
    try:
        link = client.payment_links.update(payment_link_id, status="active")
    except (rayacash.PermissionDeniedError, rayacash.UnprocessableEntityError) as error:
        explain(error)
        return
    show(link)  # con la misma checkout_url de antes


def handle_event(event: rayacash.Event, processed: set[str]) -> None:
    """Para tu endpoint de webhooks, después de verificar la firma (ver
    examples/webhook_flask.py): un pago de un link es un payment.succeeded con
    metadata["payment_link"]. Un evento puede llegar más de una vez: deduplicá por event.id."""
    if event.type != "payment.succeeded" or event.id in processed:
        return
    processed.add(event.id)
    payment = event.data.object
    if not isinstance(payment, rayacash.Payment):
        return
    payment_link_id = payment.metadata.get("payment_link")
    if payment_link_id is None:
        print(f"Pago {payment.id}: no es de un link")
        return
    # Buscá tu pedido por el id del link y entregalo. Si el pedido ya tiene otro pago, no lo
    # entregues: reembolsá este.
    print(f"Pago {payment.id}: ${payment.amount_received} del link {payment_link_id}")


def main() -> None:
    command, args = (sys.argv[1], sys.argv[2:]) if len(sys.argv) > 1 else ("", [])
    with rayacash.RayaClient() as client:
        if command == "producto":
            create_product(client, args[0], Decimal(args[1]))
        elif command == "link":
            create_link(client, args[0])
        elif command == "pedido":
            create_order_link(client, args[0], Decimal(args[1]))
        elif command == "listar":
            list_active(client)
        elif command == "pagos":
            list_payments(client, args[0])
        elif command == "eliminar":
            delete(client, args[0])
        elif command == "activar":
            activate(client, args[0])
        else:
            print(__doc__)


if __name__ == "__main__":
    main()

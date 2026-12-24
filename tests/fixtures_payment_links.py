"""Los objetos de ejemplo de los productos y los links de pago (api.md › Links de pago).

Son los JSON de ejemplo de la referencia (raya.cash/api/payment-links) y los mismos vectores en
los tres SDKs: un producto (recién creado, con su imagen y archivado) y un link de cada tipo (con
un producto, el de un pedido con un ítem suelto, una suscripción con promoción y uno de monto
abierto). Los textos de los errores son los literales de la API. Se importa como
``from tests import fixtures_payment_links as links``.
"""

from __future__ import annotations

from typing import Any

from tests.fixtures import PAYMENT_OPEN_SUCCEEDED, PAYMENT_PENDING, PAYMENT_SUCCEEDED

PRODUCT_ID = "prod_8kJ2mNq4RsTuVwXyZaBcDeFg"
LINK_ID = "plink_3FhJkLmNpQrStUvWxYzAbCdE"
LINK_ITEM_ID = "lit_7GhJkLmNpQrStUvWxYzAbCdE"
ORDER_LINK_ID = "plink_5KmNpQrStUvWxYzAbCdEfGhJ"
SUBSCRIPTION_LINK_ID = "plink_6NpQrStUvWxYzAbCdEfGhJkL"
OPEN_AMOUNT_LINK_ID = "plink_7QrStUvWxYzAbCdEfGhJkLmN"
CHECKOUT_URL = "https://checkout.raya.cash/abcdefghjkmn"

PRODUCT_IMAGE_URL = "https://cdn.raya.cash/rapidshared/0f1e2d3c4b5a69788796a5b4c3d2e1f0.jpg"

# Las 10 claves de un producto, en el orden de la API: el mismo objeto al crearlo, en el GET, en la
# lista y al actualizarlo. Recién creado, image_url es None aunque hayas mandado una.
PRODUCT: dict[str, Any] = {
    "id": "prod_8kJ2mNq4RsTuVwXyZaBcDeFg",
    "object": "product",
    "status": "active",
    "name": "Remera negra",
    "description": "Algodón peinado, talle único.",
    "unit_price": 15000,
    "currency": "ARS",
    "image_url": None,
    "created_at": "2026-12-23T15:04:05Z",
    "archived_at": None,
}

# Con la imagen ya procesada: la URL de nuestro CDN, nunca la que mandaste.
PRODUCT_WITH_IMAGE: dict[str, Any] = {**PRODUCT, "image_url": PRODUCT_IMAGE_URL}

# Archivado, sin descripción y con centavos en el precio.
PRODUCT_ARCHIVED: dict[str, Any] = {
    **PRODUCT,
    "status": "archived",
    "description": None,
    "unit_price": 15000.5,
    "archived_at": "2026-12-24T12:00:00Z",
}

# Las 19 claves de un link, en el orden de la API: el mismo objeto al crearlo, en el GET, en la
# lista, al actualizarlo y al eliminarlo.
PAYMENT_LINK: dict[str, Any] = {
    "id": "plink_3FhJkLmNpQrStUvWxYzAbCdE",
    "object": "payment_link",
    "status": "active",
    "title": "Remera negra",
    "checkout_url": "https://checkout.raya.cash/abcdefghjkmn",
    "open_amount": False,
    "items": [
        {
            "id": "lit_7GhJkLmNpQrStUvWxYzAbCdE",
            "product": "prod_8kJ2mNq4RsTuVwXyZaBcDeFg",
            "name": "Remera negra",
            "description": "Algodón peinado, talle único.",
            "unit_price": 15000,
            "image_url": None,
        }
    ],
    "currency": "ARS",
    "promotion": None,
    "recurring": False,
    "max_quantity": 10,
    "max_payments": None,
    "collect": {
        "email": False,
        "dni": False,
        "dni_each": False,
        "phone": False,
        "address": False,
    },
    "after_payment": {"type": "message", "message": None, "url": None},
    "sold_out": False,
    "paid_count": 0,
    "paid_amount": 0,
    "created_at": "2026-12-23T15:04:05Z",
    "deactivated_at": None,
}

# El link de un pedido: un ítem suelto (product en None), que se agota con el primer pago.
PAYMENT_LINK_ORDER: dict[str, Any] = {
    "id": "plink_5KmNpQrStUvWxYzAbCdEfGhJ",
    "object": "payment_link",
    "status": "active",
    "title": "Pedido 1042",
    "checkout_url": "https://checkout.raya.cash/pqrstuvwxyz2",
    "open_amount": False,
    "items": [
        {
            "id": "lit_9RsTuVwXyZaBcDeFgHjKmNpQ",
            "product": None,
            "name": "Pedido 1042",
            "description": "3 remeras y envío",
            "unit_price": 48500.5,
            "image_url": None,
        }
    ],
    "currency": "ARS",
    "promotion": None,
    "recurring": False,
    "max_quantity": 1,
    "max_payments": 1,
    "collect": {
        "email": True,
        "dni": False,
        "dni_each": False,
        "phone": True,
        "address": True,
    },
    "after_payment": {
        "type": "redirect",
        "message": None,
        "url": "https://tienda.example.com/pedidos/1042",
    },
    "sold_out": False,
    "paid_count": 0,
    "paid_amount": 0,
    "created_at": "2026-12-23T15:10:00Z",
    "deactivated_at": None,
}

# Una suscripción con dos productos y promoción, ya con pagos.
PAYMENT_LINK_SUBSCRIPTION: dict[str, Any] = {
    "id": "plink_6NpQrStUvWxYzAbCdEfGhJkL",
    "object": "payment_link",
    "status": "active",
    "title": "Club de vinos y 1 más",
    "checkout_url": "https://checkout.raya.cash/3456789abcde",
    "open_amount": False,
    "items": [
        {
            "id": "lit_2BcDeFgHjKmNpQrStUvWxYzA",
            "product": "prod_4CdEfGhJkLmNpQrStUvWxYzA",
            "name": "Club de vinos",
            "description": None,
            "unit_price": 30000,
            "image_url": PRODUCT_IMAGE_URL,
        },
        {
            "id": "lit_3DeFgHjKmNpQrStUvWxYzAbC",
            "product": "prod_5EfGhJkLmNpQrStUvWxYzAbC",
            "name": "Club de cafés",
            "description": None,
            "unit_price": 18000,
            "image_url": None,
        },
    ],
    "currency": "ARS",
    "promotion": {"name": "3x2", "buy": 3, "pay": 2},
    "recurring": True,
    "max_quantity": 6,
    "max_payments": 100,
    "collect": {
        "email": True,
        "dni": True,
        "dni_each": False,
        "phone": False,
        "address": False,
    },
    "after_payment": {"type": "message", "message": "¡Bienvenido al club!", "url": None},
    "sold_out": False,
    "paid_count": 12,
    "paid_amount": 372000,
    "created_at": "2026-12-01T12:00:00Z",
    "deactivated_at": None,
}

# De monto abierto: sin ítems.
PAYMENT_LINK_OPEN_AMOUNT: dict[str, Any] = {
    "id": "plink_7QrStUvWxYzAbCdEfGhJkLmN",
    "object": "payment_link",
    "status": "active",
    "title": "Donación",
    "checkout_url": "https://checkout.raya.cash/fghjkmnpqrst",
    "open_amount": True,
    "items": [],
    "currency": "ARS",
    "promotion": None,
    "recurring": False,
    "max_quantity": 1,
    "max_payments": None,
    "collect": {
        "email": False,
        "dni": False,
        "dni_each": False,
        "phone": False,
        "address": False,
    },
    "after_payment": {"type": "message", "message": None, "url": None},
    "sold_out": False,
    "paid_count": 0,
    "paid_amount": 0,
    "created_at": "2026-12-23T15:04:05Z",
    "deactivated_at": None,
}

# Eliminado (la respuesta del DELETE): la misma checkout_url, para volver a activarlo.
PAYMENT_LINK_INACTIVE: dict[str, Any] = {
    **PAYMENT_LINK,
    "status": "inactive",
    "deactivated_at": "2026-12-24T12:00:00Z",
}

# La metadata de un pago del link: quantity es un número.
LINK_PAYMENT_METADATA: dict[str, Any] = {
    "payment_link": "plink_3FhJkLmNpQrStUvWxYzAbCdE",
    "item": "lit_7GhJkLmNpQrStUvWxYzAbCdE",
    "quantity": 1,
}

# Los pagos del link: el Payment de siempre, con esa metadata. La description la arma la API,
# external_reference no tiene y return_url es la página del link. En uno de monto abierto no hay
# item y la description es el title del link.
_LINK_PAYMENT: dict[str, Any] = {
    "description": "Remera negra × 1",
    "external_reference": None,
    "return_url": CHECKOUT_URL,
    "metadata": LINK_PAYMENT_METADATA,
}
LINK_PAYMENT_PENDING: dict[str, Any] = {**PAYMENT_PENDING, **_LINK_PAYMENT}
LINK_PAYMENT_SUCCEEDED: dict[str, Any] = {**PAYMENT_SUCCEEDED, **_LINK_PAYMENT}
OPEN_AMOUNT_LINK_PAYMENT: dict[str, Any] = {
    **PAYMENT_OPEN_SUCCEEDED,
    "description": PAYMENT_LINK_OPEN_AMOUNT["title"],
    "external_reference": None,
    "return_url": PAYMENT_LINK_OPEN_AMOUNT["checkout_url"],
    "metadata": {"payment_link": OPEN_AMOUNT_LINK_ID, "quantity": 1},
}

# El payment.succeeded de un pago del link, de la cuenta real (con livemode).
EVENT_LINK_PAYMENT_SUCCEEDED: dict[str, Any] = {
    "id": "evt_6Tn3Wq8Lk1Xz5Bv9Rc2Hd7Mp",
    "object": "event",
    "type": "payment.succeeded",
    "api_version": "2026-10-23",
    "created_at": "2026-10-24T14:12:09Z",
    "livemode": True,
    "data": {"object": LINK_PAYMENT_SUCCEEDED},
}

NEXT_CURSOR = "MjAyNi0xMi0yM1QxNTowNDowNVp8cGxpbmtfM0ZoSmtMbU5wUXJTdFV2V3hZekFiQ2RF"


def page_of(items: list[dict[str, Any]], *, next_cursor: str | None = None) -> dict[str, Any]:
    return {
        "object": "list",
        "data": items,
        "has_more": next_cursor is not None,
        "next_cursor": next_cursor,
    }


PRODUCT_LIST: dict[str, Any] = page_of([PRODUCT_WITH_IMAGE, PRODUCT_ARCHIVED])
PAYMENT_LINK_LIST: dict[str, Any] = page_of([PAYMENT_LINK_ORDER, PAYMENT_LINK])
LINK_PAYMENT_LIST: dict[str, Any] = page_of([LINK_PAYMENT_PENDING, LINK_PAYMENT_SUCCEEDED])


def product_page(ids: list[str], *, next_cursor: str | None) -> dict[str, Any]:
    return page_of([{**PRODUCT, "id": item_id} for item_id in ids], next_cursor=next_cursor)


def link_page(ids: list[str], *, next_cursor: str | None) -> dict[str, Any]:
    return page_of([{**PAYMENT_LINK, "id": item_id} for item_id in ids], next_cursor=next_cursor)


def link_payment_page(ids: list[str], *, next_cursor: str | None) -> dict[str, Any]:
    return page_of(
        [{**LINK_PAYMENT_SUCCEEDED, "id": item_id} for item_id in ids], next_cursor=next_cursor
    )


# Los mensajes de los 3 códigos de los links de pago, literales de la API.
ERROR_MESSAGES = {
    "PRODUCT_NOT_FOUND": "No encontramos ese producto.",
    "PAYMENT_LINK_NOT_FOUND": "No encontramos ese link de pago.",
    "PRODUCT_ARCHIVED": "Ese producto está archivado. Volvé a activarlo o usá otro.",
}

# Los topes: LIMIT_EXCEEDED, con cuál es en data.limit y cuánto vale en data.max.
LIMIT_MESSAGES = {
    "payment_links": ("Llegaste al máximo de links de pago activos. Eliminá los que ya no uses."),
    "products": (
        "Llegaste al máximo de productos (los archivados también cuentan). Podés crear el link "
        "con un ítem suelto: name y unit_price."
    ),
    "product_images": (
        "Llegaste al máximo de imágenes de productos por hoy. Probá de nuevo mañana."
    ),
}

# Un negocio sin sus datos, con cuáles faltan en data.missing: crear un link o volver a activarlo.
# Sin negocio faltan los cuatro, y tampoco se pueden crear productos.
MERCHANT_NOT_CONFIGURED_MESSAGE = (
    "Debes configurar los datos de tu negocio (industria, sitio web y descripción del producto) en "
    "'https://raya.cash/dashboard/settings/business' para usar este endpoint"
)
MERCHANT_NOT_CONFIGURED_DATA: dict[str, Any] = {
    "missing": ["business_name", "industry", "website", "description"]
}
# Si solo falta el nombre comercial, es este otro.
BUSINESS_NAME_REQUIRED_MESSAGE = (
    "Debes configurar tu nombre comercial en 'https://raya.cash/dashboard/settings/business' para "
    "usar este endpoint"
)
BUSINESS_NAME_REQUIRED_DATA: dict[str, Any] = {"missing": ["business_name"]}

# Los 400 PARAMETER_INVALID de los parámetros (data.field), literales de la API: el SDK no repite
# estas reglas.
NAME_INVALID_MESSAGE = "name tiene que ser un texto de 1 a 120 caracteres, en una sola línea."
UNIT_PRICE_INVALID_MESSAGE = (
    "unit_price tiene que ser un número con hasta 2 decimales (por ejemplo, 1500 o 1500.5)."
)
IMAGE_URL_INVALID_MESSAGE = (
    "image_url tiene que ser una URL https:// pública de una imagen JPG o PNG, de hasta 2048 "
    "caracteres."
)
PRODUCT_STATUS_INVALID_MESSAGE = "status tiene que ser active o archived."
ITEMS_INVALID_MESSAGE = "items tiene que ser una lista de 1 a 20 productos."
ITEM_INVALID_MESSAGE = "Cada ítem lleva product (el id de un producto), o name y unit_price."
MAX_QUANTITY_INVALID_MESSAGE = "max_quantity tiene que ser un número entero de 1 a 10."
MAX_PAYMENTS_INVALID_MESSAGE = "max_payments tiene que ser un número entero de 1 a 100000."
LINK_STATUS_INVALID_MESSAGE = "status tiene que ser active o inactive."

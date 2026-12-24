"""Los objetos de ejemplo de las cuentas dedicadas (api.md › Cuentas dedicadas).

ACCOUNT_ACTIVE, ACCOUNT_SINGLE_USE_USED, ACCOUNT_EXPIRED, TRANSFER_RECEIVED y TRANSFER_RETURNED
son copias literales de los JSON de ejemplo de la referencia (raya.cash/api/dedicated-accounts):
los tres SDKs testean con los mismos vectores. El CVU es el demoCvu("api-reference-cuenta-dedicada")
de la web (el de la cuenta de un solo uso, demoCvu("api-reference-cuenta-dedicada-2"), y el de la
que venció, demoCvu("api-reference-cuenta-dedicada-3")), los alias llevan guion bajo (un alias real
no lo admite) y quien paga es «Juan Ejemplo», con el CUIL y la cuenta de ejemplo de la
referencia. Los estados que la referencia no muestra (cerrada por Raya, sin amount, la de un solo
uso antes de usarse y su transferencia, una transferencia sin payer o con un importe ilegible)
salen de los mismos objetos. Los textos de los errores son los literales de la API. Se importa
como ``from tests import fixtures_dedicated_accounts as dedicated``.
"""

from __future__ import annotations

from typing import Any

CVU = "0000123360268641645335"
ALIAS = "cliente_ejemplo_8812"
HOLDER_NAME = "COMERCIO EJEMPLO"
PAYER_TAX_ID = "20123456785"
PAYER_ACCOUNT = "0000123319112992888845"
RECEIVED_ID = "dat_7Qm2Xv9Kp4Rt8Wz1Lc6Nb3Hd"
RETURNED_ID = "dat_2Fj8Tn5Yq1Ws7Kd4Mx9Pb6Rg"
# La cuenta de un solo uso de la referencia y la transferencia que la usó.
SINGLE_USE_CVU = "0000123340523348525682"
SINGLE_USE_ALIAS = "cliente_ejemplo_9031"
SINGLE_USE_RECEIVED_ID = "dat_4Hx9Qm2Tz7Kc1Wv5Rb8Nd3Lp"
# La que venció sin usarse.
EXPIRED_CVU = "0000123319103589148136"

# Las Idempotency-Keys de los ejemplos de crear y de cerrar.
CREATE_KEY = "6c1f9a2e-7b4d-4e85-9a3c-2d8e5f1b7a64"
CLOSE_KEY = "b8e2d4f6-1a3c-4b57-8d9e-0f2a4c6e8b13"

# Las 15 claves, en el orden de la API: el mismo objeto al crearla, en el GET, al cerrarla y en
# los eventos dedicated_account.created y dedicated_account.closed.
ACCOUNT_ACTIVE: dict[str, Any] = {
    "cvu": "0000123360268641645335",
    "object": "dedicated_account",
    "alias": "cliente_ejemplo_8812",
    "holder_name": "COMERCIO EJEMPLO",
    "status": "active",
    "amount": 45000,
    "single_use": False,
    "currency": "ARS",
    "description": "Cuenta del cliente 8812",
    "external_reference": "cliente-8812",
    "metadata": {"cliente_id": "8812"},
    "created_at": "2026-10-24T13:05:12Z",
    "expires_at": None,
    "closed_at": None,
    "closed_by": None,
}

# Cerrada por la cuenta (la cerraste vos) y por Raya.
ACCOUNT_CLOSED: dict[str, Any] = {
    **ACCOUNT_ACTIVE,
    "status": "closed",
    "closed_at": "2026-10-24T18:40:00Z",
    "closed_by": "account",
}
ACCOUNT_CLOSED_BY_RAYA: dict[str, Any] = {**ACCOUNT_CLOSED, "closed_by": "raya"}

# Sin amount (acepta cualquier monto), sin textos y sin alias (no pediste uno y no lo pudimos
# registrar): metadata es siempre un objeto.
ACCOUNT_ANY_AMOUNT: dict[str, Any] = {
    **ACCOUNT_ACTIVE,
    "alias": None,
    "amount": None,
    "description": None,
    "external_reference": None,
    "metadata": {},
}

# Una cuenta de un solo uso, ya usada: con la primera transferencia que aceptamos la cerramos sola,
# en ese mismo momento (closed_by en single_use y closed_at, cuando la aceptamos).
ACCOUNT_SINGLE_USE_USED: dict[str, Any] = {
    "cvu": "0000123340523348525682",
    "object": "dedicated_account",
    "alias": "cliente_ejemplo_9031",
    "holder_name": "COMERCIO EJEMPLO",
    "status": "closed",
    "amount": 45000,
    "single_use": True,
    "currency": "ARS",
    "description": "Pago único del cliente 9031",
    "external_reference": "cliente-9031",
    "metadata": {"cliente_id": "9031"},
    "created_at": "2026-10-24T13:10:44Z",
    "expires_at": None,
    "closed_at": "2026-10-24T16:45:09Z",
    "closed_by": "single_use",
}

# La misma, recién creada (antes de usarse): active, sin closed_at ni closed_by.
ACCOUNT_SINGLE_USE_ACTIVE: dict[str, Any] = {
    **ACCOUNT_SINGLE_USE_USED,
    "status": "active",
    "closed_at": None,
    "closed_by": None,
}

# Una de un solo uso que venció sin usarse, en un negocio con vencimiento: la cerramos sola a esa
# hora (closed_by en expired y closed_at igual a expires_at).
ACCOUNT_EXPIRED: dict[str, Any] = {
    "cvu": "0000123319103589148136",
    "object": "dedicated_account",
    "alias": "cliente_ejemplo_7754",
    "holder_name": "COMERCIO EJEMPLO",
    "status": "closed",
    "amount": 45000,
    "single_use": True,
    "currency": "ARS",
    "description": "Pago único del cliente 7754",
    "external_reference": "cliente-7754",
    "metadata": {"cliente_id": "7754"},
    "created_at": "2026-10-24T13:20:05Z",
    "expires_at": "2026-10-31T13:20:05Z",
    "closed_at": "2026-10-31T13:20:05Z",
    "closed_by": "expired",
}

# El body de la request de ejemplo de crear, en el orden de la API: amount, description,
# external_reference y metadata (sin alias: le generamos uno).
CREATE_BODY: dict[str, Any] = {
    "amount": 45000,
    "description": "Cuenta del cliente 8812",
    "external_reference": "cliente-8812",
    "metadata": {"cliente_id": "8812"},
}

# El de la de un solo uso: single_use va entre amount y description.
CREATE_BODY_SINGLE_USE: dict[str, Any] = {
    "amount": 45000,
    "single_use": True,
    "description": "Pago único del cliente 9031",
    "external_reference": "cliente-9031",
    "metadata": {"cliente_id": "9031"},
}

# Las 13 claves de una transferencia, en el orden de la API: la que aceptamos (data.object de
# dedicated_account.transfer_received) y la que devolvimos (de dedicated_account.transfer_returned).
TRANSFER_RECEIVED: dict[str, Any] = {
    "id": "dat_7Qm2Xv9Kp4Rt8Wz1Lc6Nb3Hd",
    "object": "dedicated_account.transfer",
    "dedicated_account": "0000123360268641645335",
    "status": "received",
    "amount": 45000,
    "currency": "ARS",
    "payer": {
        "name": "Juan Ejemplo",
        "tax_id": "20123456785",
        "account": "0000123319112992888845",
    },
    "reference": "K3P8Q1T6W9Z2B5D7F4H0JM",
    "external_reference": "cliente-8812",
    "metadata": {"cliente_id": "8812"},
    "return_reason": None,
    "created_at": "2026-10-24T14:20:31Z",
    "returned_at": None,
}

TRANSFER_RETURNED: dict[str, Any] = {
    "id": "dat_2Fj8Tn5Yq1Ws7Kd4Mx9Pb6Rg",
    "object": "dedicated_account.transfer",
    "dedicated_account": "0000123360268641645335",
    "status": "returned",
    "amount": 40000,
    "currency": "ARS",
    "payer": {
        "name": "Juan Ejemplo",
        "tax_id": "20123456785",
        "account": "0000123319112992888845",
    },
    "reference": "M6R1V8X3Z5C2E9G4J7L0NP",
    "external_reference": "cliente-8812",
    "metadata": {"cliente_id": "8812"},
    "return_reason": "amount_mismatch",
    "created_at": "2026-10-24T15:02:47Z",
    "returned_at": "2026-10-24T15:04:12Z",
}

# Desde una cuenta de Raya: sin reference. Y una que devolvimos porque no pudimos leer el importe:
# amount en None, como payer.
TRANSFER_FROM_RAYA: dict[str, Any] = {**TRANSFER_RECEIVED, "reference": None}
TRANSFER_UNREADABLE_AMOUNT: dict[str, Any] = {
    **TRANSFER_RETURNED,
    "amount": None,
    "payer": None,
    "return_reason": "amount_not_supported",
}

# La que usó la cuenta de un solo uso: la aceptamos en el mismo momento en que se cerró
# (created_at es el closed_at de la cuenta), con su external_reference y su metadata.
TRANSFER_SINGLE_USE_RECEIVED: dict[str, Any] = {
    **TRANSFER_RECEIVED,
    "id": "dat_4Hx9Qm2Tz7Kc1Wv5Rb8Nd3Lp",
    "dedicated_account": "0000123340523348525682",
    "reference": "R7T2W5Y8A1C4E6G9J3L0NQ",
    "external_reference": "cliente-9031",
    "metadata": {"cliente_id": "9031"},
    "created_at": "2026-10-24T16:45:09Z",
}


def event(event_id: str, event_type: str, obj: dict[str, Any]) -> dict[str, Any]:
    """Un evento de tu cuenta real (livemode): las cuentas dedicadas no existen en un sandbox."""
    return {
        "id": event_id,
        "object": "event",
        "type": event_type,
        "api_version": "2026-10-23",
        "created_at": "2026-10-24T14:20:32Z",
        "livemode": True,
        "data": {"object": obj},
    }


EVENT_ACCOUNT_CREATED = event(
    "evt_3Gd8Lq1Wz6Tn4Rx9Bk2Mv7Hc", "dedicated_account.created", ACCOUNT_ACTIVE
)
EVENT_TRANSFER_RECEIVED = event(
    "evt_8Kc2Tz5Qm9Wv1Lx4Rb7Nd3Hf", "dedicated_account.transfer_received", TRANSFER_RECEIVED
)
EVENT_TRANSFER_RETURNED = event(
    "evt_5Vn1Xd7Hq3Kb9Wt2Mz6Lr8Pc", "dedicated_account.transfer_returned", TRANSFER_RETURNED
)
EVENT_ACCOUNT_CLOSED = event(
    "evt_1Bw6Rk3Zt8Mq4Hv9Xd2Ln5Gs", "dedicated_account.closed", ACCOUNT_CLOSED
)
# Al usarse, una cuenta de un solo uso manda los dos (pueden llegar en cualquier orden).
EVENT_SINGLE_USE_TRANSFER_RECEIVED = {
    **event(
        "evt_9Rk4Tw1Zq6Hm3Xv8Lc2Nb5Pd",
        "dedicated_account.transfer_received",
        TRANSFER_SINGLE_USE_RECEIVED,
    ),
    "created_at": "2026-10-24T16:45:09Z",
}
EVENT_SINGLE_USE_CLOSED = {
    **event("evt_2Mz7Hq4Xw9Kb1Tv6Rd3Lc8Np", "dedicated_account.closed", ACCOUNT_SINGLE_USE_USED),
    "created_at": "2026-10-24T16:45:09Z",
}

# Los mensajes de los 2 códigos de las cuentas dedicadas, literales de publicapi/errors.py.
ERROR_MESSAGES = {
    "DEDICATED_ACCOUNT_NOT_FOUND": "No encontramos esa cuenta dedicada.",
    "ALIAS_UNAVAILABLE": "Ese alias no está disponible. Probá con otro.",
}

# Los 400 PARAMETER_INVALID de los parámetros de crear (data.field), literales de la API: el SDK
# no repite estas reglas.
ALIAS_INVALID_MESSAGE = (
    "alias tiene que tener de 6 a 20 caracteres: letras sin tildes ni ñ, números, punto o guion, y "
    "empezar y terminar con una letra o un número."
)
AMOUNT_INVALID_MESSAGE = (
    "amount tiene que ser un número con hasta 2 decimales (por ejemplo, 1500 o 1500.5)."
)
SINGLE_USE_INVALID_MESSAGE = "single_use tiene que ser true o false."
DESCRIPTION_INVALID_MESSAGE = (
    "description tiene que ser un texto de hasta 255 caracteres, sin caracteres de control."
)
EXTERNAL_REFERENCE_INVALID_MESSAGE = (
    "external_reference tiene que ser un texto de una sola línea, de hasta 255 caracteres."
)
METADATA_INVALID_MESSAGE = (
    "metadata tiene que ser un objeto de hasta 20 claves de 1 a 40 caracteres, con valores de "
    "texto de hasta 500."
)

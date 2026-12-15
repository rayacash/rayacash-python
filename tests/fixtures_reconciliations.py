"""Los objetos de ejemplo de la conciliación (api.md › Conciliación).

Los siete de EXAMPLES (LISTED_PAYMENT, LISTED_ACCOUNT, LISTED_DEDICATED_ACCOUNT, RECEIVED_PAYMENT,
RECEIVED_DEDICATED_ACCOUNT, RETURNED_PAYMENT y NOT_FOUND) son copias literales de los JSON de
ejemplo de la referencia (raya.cash/api/reconciliations), con las claves en el orden de la API:
este archivo es la fuente de los vectores que usan los tres SDKs. El objeto de cada listed es el
ejemplo de la referencia de su recurso: el pago succeeded de Pagos (PAYMENT_SUCCEEDED), el depósito
de Transferencias (TRANSFER_INBOUND, con taxes) y la transferencia aceptada de Cuentas dedicadas
(TRANSFER_RECEIVED). Quien transfiere es «María Ejemplo» o «Juan Ejemplo», como en esos ejemplos, y
los COELSA ID son sintéticos (22 letras y números). Los estados que la referencia no muestra salen
de los mismos objetos. Los textos de los errores de coelsa_id son los literales de la API
(publicapi/reconciliation_params.py). Se importa como
``from tests import fixtures_reconciliations as reconciliations``.
"""

from __future__ import annotations

from typing import Any

# El COELSA ID del ejemplo de la request (el del pago de LISTED_PAYMENT y RECEIVED_PAYMENT).
COELSA_ID = "M8R2T5W1Z4C7F0H3K6N9PQ"
CREATE_BODY: dict[str, Any] = {"coelsa_id": "M8R2T5W1Z4C7F0H3K6N9PQ"}

# Las 8 claves, en el orden de la API (todas siempre presentes): sin id, así que object va primero.
LISTED_PAYMENT: dict[str, Any] = {
    "object": "reconciliation",
    "coelsa_id": "M8R2T5W1Z4C7F0H3K6N9PQ",
    "status": "listed",
    "destination": "payment",
    "dedicated_account": None,
    "transfer": None,
    "listed": {
        "id": "c2a7e5d1-9b34-4f0a-8e62-71d5b3c9a0f8",
        "object": "payment",
        "status": "succeeded",
        "amount": 15000,
        "amount_received": 15000,
        "currency": "ARS",
        "description": "Pedido #1042",
        "external_reference": "pedido-1042",
        "bank_transfer": {"cvu": "0000123322813466534007", "alias": "raya.cash.ejemplo"},
        "checkout_url": "https://raya.cash/payments/c2a7e5d1-9b34-4f0a-8e62-71d5b3c9a0f8",
        "return_url": "https://tienda.example.com/pedidos/1042",
        "payer": {
            "name": "María Ejemplo",
            "tax_id": "27123456781",
            "account": "0000123300602983525937",
        },
        "merchant": None,
        "failure_code": None,
        "metadata": {"cliente_id": "8812"},
        "expires_at": "2026-10-25T14:00:00Z",
        "paid_at": "2026-10-24T14:12:09Z",
        "refunded_at": None,
        "created_at": "2026-10-24T14:00:00Z",
    },
    "returned": None,
}

LISTED_ACCOUNT: dict[str, Any] = {
    "object": "reconciliation",
    "coelsa_id": "K4P9W2X7M1Q8V3B6N5D0RT",
    "status": "listed",
    "destination": "account",
    "dedicated_account": None,
    "transfer": None,
    "listed": {
        "id": "3b9e7a14-2c5d-4f86-a1b0-9d8c7e6f5a43",
        "object": "transfer",
        "direction": "inbound",
        "status": "completed",
        "amount": 48300,
        "fee": 130.41,
        "net_amount": 48169.59,
        "taxes": [],
        "currency": "ARS",
        "counterparty": {
            "name": "Juan Ejemplo",
            "tax_id": "20123456785",
            "account": "0000123319112992888845",
            "alias": None,
        },
        "description": "Alquiler octubre",
        "reference": "K4P9W2X7M1Q8V3B6N5D0RT",
        "created_at": "2026-10-24T14:05:41Z",
    },
    "returned": None,
}

LISTED_DEDICATED_ACCOUNT: dict[str, Any] = {
    "object": "reconciliation",
    "coelsa_id": "K3P8Q1T6W9Z2B5D7F4H0JM",
    "status": "listed",
    "destination": "dedicated_account",
    "dedicated_account": "0000123360268641645335",
    "transfer": None,
    "listed": {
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
    },
    "returned": None,
}

RECEIVED_PAYMENT: dict[str, Any] = {
    "object": "reconciliation",
    "coelsa_id": "M8R2T5W1Z4C7F0H3K6N9PQ",
    "status": "received",
    "destination": "payment",
    "dedicated_account": None,
    "transfer": {
        "amount": 15000,
        "created_at": "2026-10-24T14:10:52Z",
        "payer_name": "María Ejemplo",
    },
    "listed": None,
    "returned": None,
}

RECEIVED_DEDICATED_ACCOUNT: dict[str, Any] = {
    "object": "reconciliation",
    "coelsa_id": "H5J2K8L4M1N7P3Q9R6S0TU",
    "status": "received",
    "destination": "dedicated_account",
    "dedicated_account": "0000123360268641645335",
    "transfer": {
        "amount": 45000,
        "created_at": "2026-10-24T16:03:27Z",
        "payer_name": "Juan Ejemplo",
    },
    "listed": None,
    "returned": None,
}

RETURNED_PAYMENT: dict[str, Any] = {
    "object": "reconciliation",
    "coelsa_id": "Q2W8E4R6T1Y9U3I7O5P0AS",
    "status": "returned",
    "destination": "payment",
    "dedicated_account": None,
    "transfer": {
        "amount": 15000,
        "created_at": "2026-10-25T15:32:18Z",
        "payer_name": "María Ejemplo",
    },
    "listed": None,
    "returned": {
        "status": "returned",
        "reason": "expired_unpaid",
        "returned_at": "2026-10-25T15:40:03Z",
    },
}

# Siempre así, byte a byte: para un COELSA ID que no existe, el de una transferencia a otra cuenta,
# una que salió de tu cuenta o una que no podemos asignar a una sola (no distinguimos lo ajeno de
# lo que no existe).
NOT_FOUND: dict[str, Any] = {
    "object": "reconciliation",
    "coelsa_id": "Z9X8C7V6B5N4M3L2K1J0HG",
    "status": "not_found",
    "destination": None,
    "dedicated_account": None,
    "transfer": None,
    "listed": None,
    "returned": None,
}

# Los siete, con los nombres de los ejemplos de la referencia y en su orden.
EXAMPLES: dict[str, dict[str, Any]] = {
    "listed_payment": LISTED_PAYMENT,
    "listed_account": LISTED_ACCOUNT,
    "listed_dedicated_account": LISTED_DEDICATED_ACCOUNT,
    "received_payment": RECEIVED_PAYMENT,
    "received_dedicated_account": RECEIVED_DEDICATED_ACCOUNT,
    "returned_payment": RETURNED_PAYMENT,
    "not_found": NOT_FOUND,
}

# --- Los estados que la referencia no muestra, armados con los mismos objetos ------------------

# Un depósito a tu CVU que recibimos y todavía no nos avisaron.
RECEIVED_ACCOUNT: dict[str, Any] = {
    **RECEIVED_PAYMENT,
    "coelsa_id": "K4P9W2X7M1Q8V3B6N5D0RT",
    "destination": "account",
    "transfer": {
        "amount": 48300,
        "created_at": "2026-10-24T14:05:39Z",
        "payer_name": "Juan Ejemplo",
    },
}
# Para tu cuenta, pero no figura como acreditada.
NOT_CREDITED_PAYMENT: dict[str, Any] = {**RECEIVED_PAYMENT, "status": "not_credited"}
# No la podemos resolver sola (también un received de más de 24 h): con el mismo transfer.
SUPPORT_DEDICATED_ACCOUNT: dict[str, Any] = {**RECEIVED_DEDICATED_ACCOUNT, "status": "support"}
# Registrada, pero sin un objeto en esta API (por ejemplo, una transferencia a una cuenta dedicada
# que no aceptamos y todavía estamos devolviendo): listed en None y el CVU de la cuenta igual.
LISTED_DEDICATED_ACCOUNT_WITHOUT_OBJECT: dict[str, Any] = {
    **LISTED_DEDICATED_ACCOUNT,
    "listed": None,
}
# Registrada no quiere decir cobrada: también son listed, con su objeto, un pago que falló
# (transfirieron de menos) y una transferencia a una cuenta dedicada que no aceptamos (la
# devolvimos). Ninguno suma al saldo. El de la cuenta dedicada es la transferencia devuelta de
# Cuentas dedicadas (TRANSFER_RETURNED), y su COELSA ID es su reference.
LISTED_PAYMENT_FAILED: dict[str, Any] = {
    **LISTED_PAYMENT,
    "coelsa_id": "B7N4Q9T2W6Z1C8F3H5K0MR",
    "listed": {
        **LISTED_PAYMENT["listed"],
        "status": "failed",
        "amount_received": 12000,
        "failure_code": "amount_mismatch",
        "paid_at": None,
    },
}
LISTED_DEDICATED_ACCOUNT_RETURNED: dict[str, Any] = {
    **LISTED_DEDICATED_ACCOUNT,
    "coelsa_id": "M6R1V8X3Z5C2E9G4J7L0NP",
    "listed": {
        **LISTED_DEDICATED_ACCOUNT["listed"],
        "id": "dat_2Fj8Tn5Yq1Ws7Kd4Mx9Pb6Rg",
        "status": "returned",
        "amount": 40000,
        "reference": "M6R1V8X3Z5C2E9G4J7L0NP",
        "return_reason": "amount_mismatch",
        "created_at": "2026-10-24T15:02:47Z",
        "returned_at": "2026-10-24T15:04:12Z",
    },
}
# Se está devolviendo desde una cuenta dedicada: returned.reason es siempre None ahí.
RETURNED_DEDICATED_ACCOUNT: dict[str, Any] = {
    **RECEIVED_DEDICATED_ACCOUNT,
    "status": "returned",
    "returned": {"status": "returning", "reason": None, "returned_at": None},
}
# La devolución que estamos revisando y una que no devolvemos automáticamente (closed): sin
# returned_at, que va solo con returned.status en returned.
RETURNED_PAYMENT_REVIEW: dict[str, Any] = {
    **RETURNED_PAYMENT,
    "returned": {"status": "review", "reason": "expired_unpaid", "returned_at": None},
}
RETURNED_PAYMENT_CLOSED: dict[str, Any] = {
    **RETURNED_PAYMENT,
    "returned": {"status": "closed", "reason": "expired_unpaid", "returned_at": None},
}
# Lo que no pudimos leer de la red de transferencias viene en None.
RECEIVED_UNREADABLE: dict[str, Any] = {
    **RECEIVED_PAYMENT,
    "transfer": {"amount": None, "created_at": None, "payer_name": None},
}

# Los 400 de coelsa_id (data.field en coelsa_id), literales de la API: el SDK no repite estas
# reglas. Sin el parámetro (o en null), PARAMETER_MISSING; los demás, PARAMETER_INVALID.
COELSA_ID_MISSING_MESSAGE = "Falta el parámetro coelsa_id."
COELSA_ID_INVALID_MESSAGE = "coelsa_id tiene que tener 22 letras y números."
COELSA_ID_DIGITS_MESSAGE = (
    "coelsa_id tiene que tener 22 letras y números: eso parece un CBU, un CVU o un número de "
    "operación."
)
COELSA_ID_SANDBOX_MESSAGE = (
    "coelsa_id es de una transferencia simulada en un sandbox, no de una transferencia real."
)

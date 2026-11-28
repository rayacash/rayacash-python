"""Los objetos de ejemplo de los merchants (api.md › Pagos › Merchants), con datos sintéticos.

Usan los datos de ejemplo de la documentación (raya.cash/api/payments/merchants): «Panadería
Ejemplo», con su descriptor «PANADERIA EJEMPLO», y CUITs y CUILs con el dígito verificador mal a
propósito. Los textos de los errores son los literales de la API (publicapi/errors.py), los mismos
en los tres SDKs. Se importa como ``from tests import fixtures_merchants as merchants``.
"""

from __future__ import annotations

from typing import Any

from tests.fixtures import PAYMENT_PENDING, PAYMENT_SUCCEEDED
from tests.fixtures_sandbox import SANDBOX_PAYMENT_PENDING

MERCHANT_ID = "mch_8fK2nQ4xLz7Rb1Tv9Wc3Yd5H"
OTHER_ID = "mch_3Lp9Vx2Qr7Tz5Nb1Wk8Hd4Gs"
SANDBOX_MERCHANT_ID = "mch_6Yt1Kd8Rm3Wq5Zx9Pb2Nf7Lc"

NAME = "Panadería Ejemplo"
DESCRIPTOR = "PANADERIA EJEMPLO"
TAX_ID = "30715986423"

# Las 8 claves, en el orden de la API (§2.1 del contrato): el mismo objeto en el alta, el GET, la
# lista y las acciones.
MERCHANT_ACTIVE: dict[str, Any] = {
    "id": MERCHANT_ID,
    "object": "merchant",
    "name": NAME,
    "descriptor": DESCRIPTOR,
    "tax_id": TAX_ID,
    "status": "active",
    "deactivated_by": None,
    "created_at": "2026-11-27T14:00:00Z",
}

# Desactivado por la cuenta (se puede reactivar) y por Raya (no: ni reactivar ni actualizar).
MERCHANT_INACTIVE: dict[str, Any] = {
    **MERCHANT_ACTIVE,
    "status": "inactive",
    "deactivated_by": "account",
}
MERCHANT_INACTIVE_BY_RAYA: dict[str, Any] = {
    **MERCHANT_ACTIVE,
    "status": "inactive",
    "deactivated_by": "raya",
}

# Con el descriptor cambiado (update): el mismo id.
NEW_DESCRIPTOR = "PANADERIA EJEMPLO CENTRO"
MERCHANT_RENAMED: dict[str, Any] = {**MERCHANT_ACTIVE, "descriptor": NEW_DESCRIPTOR}

# Otro merchant, una persona humana (un CUIL), creado antes.
OTHER_MERCHANT: dict[str, Any] = {
    "id": OTHER_ID,
    "object": "merchant",
    "name": "Verdulería Ejemplo",
    "descriptor": "VERDULERIA EJEMPLO",
    "tax_id": "20345678907",
    "status": "active",
    "deactivated_by": None,
    "created_at": "2026-11-26T18:30:00Z",
}

NEXT_CURSOR = "MjAyNi0xMS0yN1QxNDowMDowMFp8bWNoXzhmSzJuUTR4THo3UmIxVHY5V2MzWWQ1SA"

MERCHANT_LIST: dict[str, Any] = {
    "object": "list",
    "data": [MERCHANT_ACTIVE, OTHER_MERCHANT],
    "has_more": False,
    "next_cursor": None,
}


def merchant_page(ids: list[str], *, next_cursor: str | None) -> dict[str, Any]:
    return {
        "object": "list",
        "data": [{**MERCHANT_ACTIVE, "id": merchant_id} for merchant_id in ids],
        "has_more": next_cursor is not None,
        "next_cursor": next_cursor,
    }


# Crear un merchant, en el orden de la API: name, descriptor y tax_id.
CREATE_BODY: dict[str, Any] = {"name": NAME, "descriptor": DESCRIPTOR, "tax_id": TAX_ID}

# Un pago a nombre del merchant: merchant es su id, justo después de payer.
PAYMENT_WITH_MERCHANT: dict[str, Any] = {**PAYMENT_PENDING, "merchant": MERCHANT_ID}

# El payment.succeeded de ese pago, de la cuenta real (con livemode).
EVENT_PAYMENT_SUCCEEDED_WITH_MERCHANT: dict[str, Any] = {
    "id": "evt_7Rk2Wq9Lm4Xt1Bz6Nc8Hd3Vp",
    "object": "event",
    "type": "payment.succeeded",
    "api_version": "2026-10-23",
    "created_at": "2026-10-24T14:12:09Z",
    "livemode": True,
    "data": {"object": {**PAYMENT_SUCCEEDED, "merchant": MERCHANT_ID}},
}

# En un sandbox: el merchant queda active al instante (sin el banco) y el pago usa el mismo CVU y
# alias de prueba que los demás.
SANDBOX_MERCHANT: dict[str, Any] = {
    **MERCHANT_ACTIVE,
    "id": SANDBOX_MERCHANT_ID,
    "created_at": "2026-11-27T15:10:42Z",
}
SANDBOX_PAYMENT_WITH_MERCHANT: dict[str, Any] = {
    **SANDBOX_PAYMENT_PENDING,
    "merchant": SANDBOX_MERCHANT_ID,
}

# Los mensajes de los 3 códigos de los merchants, literales de publicapi/errors.py de la API.
ERROR_MESSAGES = {
    "MERCHANT_NOT_FOUND": "No encontramos ese merchant.",
    "MERCHANT_STATUS_CONFLICT": (
        "El merchant no está en un estado que permita esta operación. Revisá su status."
    ),
    "DESCRIPTOR_REJECTED": "El banco no aceptó el descriptor. Probá con otro.",
}

# Los 400 PARAMETER_INVALID de los parámetros (data.field), literales de la API: el SDK no repite
# estas reglas.
NAME_INVALID_MESSAGE = "name tiene que tener de 2 a 120 caracteres, en una sola línea."
DESCRIPTOR_INVALID_MESSAGE = (
    "descriptor tiene que tener de 3 a 40 caracteres (letras, números, espacios y . & -), al menos "
    "una letra y ningún número de 6 cifras o más."
)
TAX_ID_INVALID_MESSAGE = "tax_id tiene que ser un CUIL o CUIT válido: 11 dígitos, sin guiones."
OWN_TAX_ID_MESSAGE = "tax_id no puede ser el CUIT o CUIL de tu propia cuenta."
BLOCKED_DESCRIPTOR_MESSAGE = (
    "No podés usar ese descriptor. Si tenés dudas, escribinos a soporte@raya.cash."
)
STATUS_INVALID_MESSAGE = "status tiene que ser active o inactive."
MERCHANT_PARAM_INVALID_MESSAGE = (
    "merchant tiene que ser el id de un merchant: mch_ seguido de 24 letras y números."
)

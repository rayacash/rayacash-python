"""Los ejemplos del README y de examples/ tienen que compilar (y algunos, correr)."""

from __future__ import annotations

import ast
import importlib.util
import re
from pathlib import Path
from typing import Any

import pytest

import rayacash
from tests import fixtures_dedicated_accounts as dedicated
from tests import fixtures_facturador as facturador
from tests import fixtures_merchants as merchants
from tests import fixtures_reconciliations as reconciliations

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
BLOCKS = re.findall(r"```python\n(.*?)```", README, flags=re.DOTALL)


def test_the_readme_has_python_examples() -> None:
    assert len(BLOCKS) >= 10


@pytest.mark.parametrize("index", range(len(BLOCKS)))
def test_readme_blocks_compile(index: int) -> None:
    compile(
        BLOCKS[index], f"README.md#bloque-{index}", "exec", flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT
    )


def _import_header(block: str) -> list[str]:
    """Los imports del principio de un ejemplo (hasta la primera línea de código)."""
    lines = block.split("\n")
    first = next((i for i, line in enumerate(lines) if re.match(r"(import|from)\s", line)), None)
    if first is None:
        return []
    header: list[str] = []
    for line in lines[first:]:
        if re.match(r"(import|from)\s", line) or not line.strip():
            header.append(line)
        else:
            break
    while header and not header[-1].strip():
        header.pop()
    return header


@pytest.mark.parametrize("index", range(len(BLOCKS)))
def test_the_imports_of_each_example_go_together(index: int) -> None:
    # Como en la doc web (/api): un solo bloque de imports, sin las líneas en blanco entre
    # secciones que dejaría isort.
    header = _import_header(BLOCKS[index])
    assert all(line.strip() for line in header), "\n".join(header)


def test_the_readme_covers_raya_connect() -> None:
    assert "## Raya Connect" in README
    assert any("client.oauth.token(" in block for block in BLOCKS)
    assert any("connect.orders.create(" in block for block in BLOCKS)
    assert any("users.retrieve(" in block for block in BLOCKS)
    assert "**4. Creá pagos a su nombre** con `connect.orders` (desde la 1.2.0)." in README
    assert "`connect.payouts`" in README
    assert any("connect.payouts.create(" in block for block in BLOCKS)
    assert any("connect.payouts.list(" in block for block in BLOCKS)
    # Los payouts van con la clave secreta, a diferencia de users y connect.orders.
    assert "Los payouts **van con tu clave secreta**" in README
    assert "`PAYOUTS_NOT_ACTIVATED`" in README
    assert "`PAYOUT_ORIGIN_UNAVAILABLE`" in README
    assert "`PAYOUT_NOT_FOUND`" in README


def test_the_readme_covers_the_payouts_activation() -> None:
    # PAYOUTS_NOT_ACTIVATED en «Antes de empezar», en Raya Connect (antes de
    # PAYOUT_ORIGIN_UNAVAILABLE: la API mira primero la activación) y en «Errores».
    transferencias = "[Transferencias](https://raya.cash/dashboard/connect/payouts)"
    before = README[README.index("## Antes de empezar\n") : README.index("## Instalación\n")]
    start = "7. **Para enviar payouts a tus vendedores:**"
    item = next(line for line in before.split("\n") if line.startswith(start))
    assert transferencias in item
    assert "hasta que la aprobemos, crear un payout da `PAYOUTS_NOT_ACTIVATED`" in item
    assert "`PAYOUT_ORIGIN_UNAVAILABLE`" in item
    connect = README[README.index("## Raya Connect\n") : README.index("## Identidad\n")]
    not_activated = connect.index('`code == "PAYOUTS_NOT_ACTIVATED"`')
    assert not_activated < connect.index("`PAYOUT_ORIGIN_UNAVAILABLE`")
    bullet = next(line for line in connect.split("\n") if "PAYOUTS_NOT_ACTIVATED" in line)
    for text in (transferencias, "no se descuenta nada", "`retrieve` y `list` funcionan"):
        assert text in bullet, text
    # En «Errores», en la fila del 403: entre los códigos y en «Qué hacer».
    errors = README[README.index("## Errores\n") : README.index("## Webhooks\n")]
    row = next(
        line for line in errors.split("\n") if line.startswith("| `PermissionDeniedError` | 403 | ")
    )
    cells = row.split(" | ")
    assert "`PAYOUTS_NOT_ACTIVATED`" in cells[2].split(", ")
    assert (
        "`PAYOUTS_NOT_ACTIVATED`: activá los payouts desde Negocios › Connect › Transferencias"
        in cells[3]
    )
    # Sin porcentajes ni el banco: la comisión y el origen no son parte de la activación.
    for text in (item, bullet):
        assert not re.search(r"\d\s?%|banco", text, flags=re.IGNORECASE), text


def test_the_readme_uses_the_new_names_and_one_line_for_1_1_0() -> None:
    # Los ejemplos usan solo los nombres de Raya Connect; los de la 1.1.0 (alias deprecados) van en
    # una sola línea, al final de la sección. Las guías para IA salen de este README.
    for block in BLOCKS:
        assert "checkout.orders" not in block
        assert "checkout_id" not in block
        assert not re.search(r"\bCheckout(Status)?\b", block)
    line = (
        "Si venís de la 1.1.0: `client.checkout.orders` y `rayacash.Checkout` siguen andando como "
        "alias deprecados (con un `DeprecationWarning`) hasta la 2.0.0; en código nuevo usá los "
        "nombres de arriba."
    )
    assert README.count(line) == 1
    assert README.count("checkout.orders") == README.count("rayacash.Checkout") == 1
    connect = README[README.index("## Raya Connect\n") : README.index("## Identidad\n")]
    assert connect.rstrip().endswith(line)
    # Antes, en el mismo párrafo, desde qué versión existe cada nombre (como en los otros SDKs).
    since = (
        "`client.oauth` y `client.users` existen desde la 1.1.0, y `client.connect` y "
        "`rayacash.ConnectOrder`, desde la 1.2.0. "
    )
    assert connect.rstrip().endswith("\n\n" + since + line)
    # Siempre «desde la 1.x.0», con «la».
    assert not re.search(r"desde \d", README)


def test_the_readme_covers_identity() -> None:
    # Crear → url o Identity.js → webhook → retrieve con person → files → cancel → list.
    assert "- [Identidad](#identidad)" in README
    identity = README[README.index("## Identidad\n") : README.index("## Raya PSP\n")]
    assert "https://raya.cash/api/identity" in identity
    assert "`npm install rayacash-identity`" in identity
    assert 'import { RayaIdentity } from "rayacash-identity";' in identity
    for method in ("create", "retrieve", "files", "cancel", "list"):
        assert any(f"identity.verifications.{method}(" in block for block in BLOCKS), method
        assert f"| `client.identity.verifications.{method}(" in identity, method
    for event_type in ("verified", "declined", "expired", "canceled"):
        assert f"`identity.verification.{event_type}`" in identity
        assert f"`identity.verification.{event_type}`" in README[README.index("## Webhooks\n") :]
    for code in (
        "VERIFICATION_NOT_FOUND",
        "VERIFICATION_NOT_CANCELABLE",
        "SANDBOX_NOT_SUPPORTED",
        "IDENTITY_NOT_ACTIVATED",
    ):
        assert f"`{code}`" in README[README.index("## Errores\n") :], code
    assert 'person.document["copy"]' in identity  # document.copy es dict.copy()
    # Identity.js va por npm (primero) o con el <script> del CDN de Raya, sin ninguna clave:
    # nunca por un CDN de terceros ni copiado a los estáticos del sitio. Del CDN, solo el
    # origen (en la CSP), v1 (la última 1.x) o una versión fija.
    script = '<script src="https://cdn.raya.cash/identity/v1/identity.js"></script>'
    assert identity.index("`npm install rayacash-identity`") < identity.index(script)
    assert "`frame-src https://raya.cash`" in identity
    assert "`https://cdn.raya.cash` a `script-src`" in identity
    for url in re.findall(r"https?://js\.raya\.cash[^\s\"'`)<>]*", README):
        assert re.fullmatch(
            r"https://js\.raya\.cash(/identity/v(1|\d+\.\d+\.\d+)/identity\.js)?", url
        ), url
    assert not re.search(r"unpkg|jsdelivr|esm\.sh|skypack|cdnjs", README, flags=re.IGNORECASE)
    assert not re.search(
        r"archivos estáticos|tus estáticos|node_modules/rayacash-identity/dist", README
    )
    scripts = re.findall(r"```js\n(.*?)```", README, flags=re.DOTALL)
    assert scripts
    for script in scripts:
        assert "raya_sk_" not in script
        assert "RAYA_SECRET_KEY" not in script
    # Sin precios.
    assert not re.search(r"\$\s?\d|\bARS\s?\d", identity)


PSP_ERROR_CODES = (
    "PSP_NOT_ACTIVATED",
    "CUSTOMER_NOT_FOUND",
    "CUSTOMER_ALREADY_EXISTS",
    "CUSTOMER_STATUS_CONFLICT",
    "CUSTOMER_INSUFFICIENT_BALANCE",
    "CUSTOMER_DATA_MISMATCH",
    "TAX_ID_NOT_REGISTERED",
)
PSP_EVENT_TYPES = (
    "psp.customer.activated",
    "psp.customer.updated",
    "psp.customer.failed",
    "psp.customer.rejected",
    "psp.customer.blocked",
    "psp.customer.unblocked",
    "psp.customer.closed",
    "psp.transfer.received",
    "psp.transfer.sent",
    "psp.transfer.failed",
    "psp.document_request.created",
    "psp.document_request.closed",
)


def test_the_readme_covers_raya_psp() -> None:
    # Va entre «Identidad» y «Facturador», con su entrada en el índice.
    contents = README[README.index("## Contenido\n") : README.index("## Antes de empezar\n")]
    assert (
        "- [Identidad](#identidad)\n- [Raya PSP](#raya-psp)\n- [Facturador](#facturador)\n"
        "- [Errores](#errores)\n"
    ) in contents
    assert (
        README.index("\n## Identidad\n")
        < README.index("\n## Raya PSP\n")
        < README.index("\n## Facturador\n")
        < README.index("\n## Errores\n")
    )
    psp = README[README.index("## Raya PSP\n") : README.index("## Facturador\n")]
    assert "https://raya.cash/api/psp" in psp
    assert "`client.psp` existe desde la 1.3.0." in psp
    # El flujo, en orden: crear → activated → retrieve → transferir → received → bloquear → listar.
    flow = [
        "psp.customers.create(",
        "`psp.customer.activated`",
        "psp.customers.retrieve(",
        "psp.transfers.create(",
        "`psp.transfer.received`",
        "psp.customers.block(",
        "psp.customers.list(",
    ]
    positions = [psp.index(step) for step in flow]
    assert positions == sorted(positions)
    for step in ("psp.customers.create(", "psp.transfers.create(", "psp.customers.block("):
        assert any(step in block for block in BLOCKS), step
    # La tabla con los 12 métodos.
    for method in (
        "create",
        "retrieve",
        "list",
        "retrieve_balance",
        "block",
        "unblock",
        "close",
        "recreate",
    ):
        assert f"| `client.psp.customers.{method}(" in psp, method
    for method in ("create", "retrieve", "list"):
        assert f"| `client.psp.transfers.{method}(" in psp, method
    assert "| `client.psp.balance.retrieve(" in psp
    # Tu saldo manda: primero el tuyo, después el de tu cliente.
    assert "**Tu saldo manda.**" in psp
    assert psp.index("`INSUFFICIENT_BALANCE`") < psp.index("`CUSTOMER_INSUFFICIENT_BALANCE`")
    # Las formas de crear un cliente y el 202; sin la activación, PSP_NOT_ACTIVATED; sin sandbox.
    for text in (
        "**Con Identidad:**",
        "**Con las fotos:**",
        "`202`",
        'code == "PSP_NOT_ACTIVATED"',
        "`SANDBOX_NOT_SUPPORTED`",
    ):
        assert text in psp, text
    for code in PSP_ERROR_CODES:
        assert f"`{code}`" in psp, code
    errors = README[README.index("## Errores\n") : README.index("## Webhooks\n")]
    for code in PSP_ERROR_CODES:
        assert f"`{code}`" in errors, code
    webhooks = README[README.index("## Webhooks\n") : README.index("## Sandbox\n")]
    for event_type in PSP_EVENT_TYPES:
        assert f"`{event_type}`" in webhooks, event_type
    sandbox = README[
        README.index("\n## Sandbox\n") : README.index("\n## Tests de tu integración\n")
    ]
    assert "Raya PSP (`client.psp`)" in sandbox
    # Sin términos (la API no los recibe), sin precios y sin hablar por el regulador.
    assert "terms_accepted_at" not in README
    assert not re.search(r"\$\s?\d|\bARS\s?\d|\bUSD\s?\d", psp)
    assert not re.search(r"autorizad[oa]s?\b|regulad[oa]s? por", psp, flags=re.IGNORECASE)


def test_the_readme_creates_psp_customers_in_three_forms() -> None:
    # Enmienda A7: con Identidad alcanza identity_verification; sin ella, los datos (y las fotos de
    # una persona humana). Sin gender en ningún lado: el sexo sale de la verificación o del DNI.
    psp = README[README.index("## Raya PSP\n") : README.index("## Facturador\n")]
    first = next(block for block in BLOCKS if "psp.customers.create(" in block)
    call = first[first.index("psp.customers.create(") : first.index("\n)\n")]
    assert 'identity_verification="idv_' in call
    for name in ("tax_id=", "name=", "person_type=", "_url="):
        assert name not in call, name
    for text in (
        "**Qué mandar para crearlo.**",
        "**Con Identidad:**",
        "**Con las fotos:**",
        "**Una persona jurídica:**",
        "con ella no mandes `tax_id`, `name`, `person_type` ni fotos",
        "con tu propio KYC o con otro proveedor",
        "`@overload`",
    ):
        assert text in psp, text
    assert not re.search("gender", README, flags=re.IGNORECASE)
    # La tabla, con la firma de la implementación: todo opcional, en el orden de la API.
    assert (
        "| `client.psp.customers.create(*, identity_verification=None, tax_id=None, name=None, "
        "person_type=None, document_front_url=None, document_back_url=None, selfie_url=None, "
        "external_reference=None, metadata=None, idempotency_key=None, options=None)` | "
        "`POST /v1/psp/customers` |"
    ) in psp
    # CUSTOMER_DATA_MISMATCH queda para la razón social de una persona jurídica, y
    # CUSTOMER_ALREADY_EXISTS también es una verificación que ya usaste.
    errors = README[README.index("## Errores\n") : README.index("## Webhooks\n")]
    for section in (psp, errors):
        assert "ya usaste esa verificación de Identidad para otro" in section
        assert "`tax_id` o `name`" not in section
    assert "`CUSTOMER_DATA_MISMATCH` (solo una persona jurídica" in psp
    assert "`CUSTOMER_DATA_MISMATCH`: la razón social de una persona jurídica" in errors


FACTURADOR_ERROR_CODES = ("FACTURADOR_NOT_READY", "INVOICE_NOT_FOUND")
INVOICE_EVENT_TYPES = ("invoice.issued", "invoice.rejected", "invoice.failed")


def test_the_readme_covers_the_facturador() -> None:
    # Va entre «Raya PSP» y «Errores», con su entrada en el índice.
    contents = README[README.index("## Contenido\n") : README.index("## Antes de empezar\n")]
    assert (
        "- [Raya PSP](#raya-psp)\n- [Facturador](#facturador)\n- [Errores](#errores)\n"
    ) in contents
    assert (
        README.index("\n## Raya PSP\n")
        < README.index("\n## Facturador\n")
        < README.index("\n## Errores\n")
    )
    section = README[README.index("## Facturador\n") : README.index("## Errores\n")]
    assert "https://raya.cash/api/invoices" in section
    assert "`client.invoices` existe desde la 1.4.0." in section
    # El flujo, en orden: configurar en el dashboard → crear (202 pending) → invoice.issued →
    # retrieve → listar.
    flow = [
        "**1. Configuralo en el dashboard.**",
        "invoices.create(",
        "`invoice.issued`",
        "invoices.retrieve(",
        "invoices.list(",
    ]
    positions = [section.index(step) for step in flow]
    assert positions == sorted(positions)
    for step in ("invoices.create(", "invoices.retrieve(", "invoices.list("):
        assert any(step in block for block in BLOCKS), step
    # Lo que se configura en Negocios › Facturador (y no viaja por la API), el 202, la clave
    # obligatoria, FACTURADOR_NOT_READY y que es solo para la cuenta real.
    for text in (
        "[Negocios › Facturador](https://raya.cash/dashboard/invoicing)",
        "tu punto de venta, el certificado y la clave privada de ARCA",
        "tu condición frente al IVA",
        "el concepto",
        "`202`",
        '`"pending"`',
        "`idempotency_key` es obligatoria",
        'code == "FACTURADOR_NOT_READY"',
        '`error.data["reason"]`',
        "`SANDBOX_NOT_SUPPORTED`",
        "Si no aparece, tu cuenta todavía no lo tiene.",
    ):
        assert text in section, text
    for reason in facturador.NOT_READY_REASONS:
        assert f"| `{reason}` |" in section, reason
    # failure_reason.code, con los mensajes literales de la API.
    for code, message in facturador.FAILURE_MESSAGES.items():
        assert f"| `{code}` | {message} |" in section, code
    # La tabla con los 3 métodos: create con la clave obligatoria (sin valor por defecto).
    for row in (
        "| `client.invoices.create(*, dni, amount, metadata=None, idempotency_key, options=None)` "
        "| `POST /v1/invoices` |",
        "| `client.invoices.retrieve(invoice_id, *, options=None)` | `GET /v1/invoices/:id` |",
        "| `client.invoices.list(*, status=None, created_gte=None, created_lt=None, limit=None, "
        "cursor=None, options=None)` | `GET /v1/invoices` |",
    ):
        assert row in section, row
    # Los códigos, en la sección y en la tabla de errores; los eventos, en Webhooks.
    errors = README[README.index("## Errores\n") : README.index("## Webhooks\n")]
    for code in FACTURADOR_ERROR_CODES:
        assert f"`{code}`" in section, code
        assert f"`{code}`" in errors, code
    webhooks = README[README.index("## Webhooks\n") : README.index("## Sandbox\n")]
    for event_type in INVOICE_EVENT_TYPES:
        assert f"`{event_type}`" in section, event_type
        assert f"`{event_type}`" in webhooks, event_type
    assert "en el grupo «Facturador»" in webhooks
    # Idempotencia: invoices.create exige la clave. Sandbox: todavía no está.
    idempotency = README[
        README.index("## Idempotencia\n") : README.index("## Reintentos y timeouts\n")
    ]
    assert "`psp.transfers.create` e `invoices.create` exigen `idempotency_key`" in idempotency
    sandbox = README[
        README.index("\n## Sandbox\n") : README.index("\n## Tests de tu integración\n")
    ]
    assert "el Facturador (`client.invoices`)" in sandbox
    # Los ejemplos crean con dni como texto y nunca filtran la lista por DNI (un dato personal).
    create = next(block for block in BLOCKS if "invoices.create(" in block)
    assert 'dni="12345678"' in create
    assert "dni=" not in next(block for block in BLOCKS if "invoices.list(" in block)
    # Sin precios.
    assert not re.search(r"\$\s?\d|\bARS\s?\d|\bUSD\s?\d", section)


RESTRICTED_KEY_ERROR_CODES = ("API_KEY_IP_NOT_ALLOWED", "API_KEY_DESTINATION_NOT_ALLOWED")


def test_the_readme_covers_restricted_keys() -> None:
    # Los 2 códigos de las claves restringidas, en la tabla de errores y en «Seguridad», con la IP
    # que vio la API en error.data["ip"]; las claves de prueba nunca son restringidas.
    errors = README[README.index("## Errores\n") : README.index("## Webhooks\n")]
    security = README[
        README.index("\n## Seguridad\n") : README.index("\n## Versionado y compatibilidad\n")
    ]
    for code in RESTRICTED_KEY_ERROR_CODES:
        assert f"`{code}`" in errors, code
        assert code in security, code
    assert '`error.data["ip"]`' in errors
    assert '`error.data["ip"]`' in security
    # Sin una IP confiable, data viene en None: un handler que hace error.data["ip"] sin mirarlo
    # levanta TypeError.
    null_data = "`error.data` es `None` si no pudimos determinarla"
    assert null_data in errors
    assert null_data in security
    assert "Las claves de prueba nunca son restringidas." in security
    # Una IP compartida (VPN, WARP sin IP dedicada) no protege: cualquiera sale por ella.
    shared_ip = "No cargues la IP de una VPN ni de un servicio que la comparte con otros usuarios"
    assert shared_ip in security


def test_the_readme_covers_the_account_destination_rule() -> None:
    # ACCOUNT_DESTINATION_NOT_ALLOWED: la marca de la cuenta (la pone Raya), con cualquier clave y
    # rotarla no la cambia. En la fila del 403 de «Errores», justo después del de la clave, y en
    # «Seguridad».
    errors = README[README.index("## Errores\n") : README.index("## Webhooks\n")]
    row = next(
        line for line in errors.split("\n") if line.startswith("| `PermissionDeniedError` | 403 | ")
    )
    cells = row.split(" | ")
    codes = cells[2].split(", ")
    assert "`ACCOUNT_DESTINATION_NOT_ALLOWED`" in codes
    assert codes.index("`ACCOUNT_DESTINATION_NOT_ALLOWED`") == (
        codes.index("`API_KEY_DESTINATION_NOT_ALLOWED`") + 1
    )
    assert (
        "`ACCOUNT_DESTINATION_NOT_ALLOWED`: tu cuenta solo puede transferir a cuentas del mismo "
        "titular, con cualquier clave" in cells[3]
    )
    security = README[
        README.index("\n## Seguridad\n") : README.index("\n## Versionado y compatibilidad\n")
    ]
    assert '`code == "ACCOUNT_DESTINATION_NOT_ALLOWED"`' in security
    assert "rotarla no lo cambia" in security


def test_the_readme_covers_the_transfers_access() -> None:
    # TRANSFERS_NOT_ENABLED: crear transferencias viene deshabilitado en todas las cuentas y lo
    # habilita Raya, a pedido por soporte@raya.cash (consultar y listar no cambia). En «Antes de
    # empezar» y en la fila del 403 de «Errores», justo después de PAYOUTS_NOT_ACTIVATED, como en
    # el catálogo.
    before = README[README.index("## Antes de empezar\n") : README.index("## Instalación\n")]
    item = next(line for line in before.split("\n") if "`TRANSFERS_NOT_ENABLED`" in line)
    assert re.match(r"\d+\. \*\*Para enviar transferencias desde tu saldo:\*\*", item), item
    for text in (
        "vienen deshabilitadas",
        "escribinos a soporte@raya.cash para habilitarlas",
        "`transfers.create` da `TRANSFERS_NOT_ENABLED`",
        "Consultar y listar tus transferencias funciona igual.",
    ):
        assert text in item, text
    errors = README[README.index("## Errores\n") : README.index("## Webhooks\n")]
    row = next(
        line for line in errors.split("\n") if line.startswith("| `PermissionDeniedError` | 403 | ")
    )
    cells = row.split(" | ")
    codes = cells[2].split(", ")
    assert "`TRANSFERS_NOT_ENABLED`" in codes
    assert codes.index("`TRANSFERS_NOT_ENABLED`") == codes.index("`PAYOUTS_NOT_ACTIVATED`") + 1
    assert (
        "`TRANSFERS_NOT_ENABLED`: escribinos a soporte@raya.cash para habilitar las transferencias "
        "por API en tu cuenta" in cells[3]
    )


MERCHANT_ERROR_CODES = ("MERCHANT_NOT_FOUND", "MERCHANT_STATUS_CONFLICT", "DESCRIPTOR_REJECTED")


def test_the_readme_covers_merchants() -> None:
    # Va entre «Paginación» y «Cuentas dedicadas» (son pagos: client.payments.merchants), con su
    # entrada en el índice y en «Antes de empezar».
    contents = README[README.index("## Contenido\n") : README.index("## Antes de empezar\n")]
    assert (
        "- [Paginación](#paginación)\n- [Merchants](#merchants)\n"
        "- [Cuentas dedicadas](#cuentas-dedicadas)\n"
    ) in contents
    assert (
        README.index("\n## Paginación\n")
        < README.index("\n## Merchants\n")
        < README.index("\n## Cuentas dedicadas\n")
    )
    before = README[README.index("## Antes de empezar\n") : README.index("## Instalación\n")]
    assert "Ver [Merchants](#merchants)." in before
    section = README[README.index("## Merchants\n") : README.index("## Cuentas dedicadas\n")]
    assert "https://raya.cash/api/payments/merchants" in section
    assert "`client.payments.merchants` existe desde la 1.5.0." in section
    # El flujo, en orden: alta → cobrar a su nombre → consultar y listar → cambiar el descriptor →
    # desactivar y reactivar.
    flow = [
        "payments.merchants.create(",
        "merchant=merchant.id",
        "payments.merchants.retrieve(",
        "payments.merchants.list(",
        "payments.merchants.update(",
        "payments.merchants.deactivate(",
        "payments.merchants.reactivate(",
    ]
    positions = [section.index(step) for step in flow]
    assert positions == sorted(positions)
    for step in flow:
        assert any(step in block for block in BLOCKS), step
    # La tabla con los 6 métodos y sus firmas.
    for row in (
        "| `client.payments.merchants.create(*, name, descriptor, tax_id, idempotency_key=None, "
        "options=None)` | `POST /v1/payments/merchants` |",
        "| `client.payments.merchants.retrieve(merchant_id, *, options=None)` | "
        "`GET /v1/payments/merchants/:id` |",
        "| `client.payments.merchants.list(*, status=None, limit=None, cursor=None, options=None)` "
        "| `GET /v1/payments/merchants` |",
        "| `client.payments.merchants.update(merchant_id, *, name=None, descriptor=None, "
        "idempotency_key=None, options=None)` | `POST /v1/payments/merchants/:id` |",
        "| `client.payments.merchants.deactivate(merchant_id, *, idempotency_key=None, "
        "options=None)` | `POST /v1/payments/merchants/:id/deactivate` |",
        "| `client.payments.merchants.reactivate(merchant_id, *, idempotency_key=None, "
        "options=None)` | `POST /v1/payments/merchants/:id/reactivate` |",
    ):
        assert row in section, row
    # Lo que tiene que saber quien integra: el descriptor es lo que ve quien paga, la verificación
    # con el banco tarda, el piloto, el estilo global con modify (un Merchant es un dict) y que
    # Payment.merchant se lee con get.
    for text in (
        "el nombre que ve quien paga en su banco o billetera y en la página de pago",
        "el CUIT del CVU no es el del merchant ni el tuyo",
        "La plata se acredita en tu cuenta",
        "hasta ~45 s",
        "hasta ~40 s",
        'code == "API_NOT_ENABLED"',
        "`rayacash.Merchant.modify(merchant_id, ...)`",
        "nunca `update`",
        "`dict.update`",
        'payment.get("merchant")',
        '`error.data["limit"] == "daily"`',
        "`error.retry_after`",
        "también funciona en el [sandbox](#sandbox)",
        "dato personal",
        "Developers › Logs",
    ):
        assert text in section, text
    # Los códigos, en la sección y en la tabla de errores.
    errors = README[README.index("## Errores\n") : README.index("## Webhooks\n")]
    for code in MERCHANT_ERROR_CODES:
        assert f"`{code}`" in section, code
        assert f"`{code}`" in errors, code
    # Payment.merchant en los webhooks, idempotencia, el timeout, el sandbox y «Seguridad».
    webhooks = README[README.index("## Webhooks\n") : README.index("## Sandbox\n")]
    assert 'leelo con `payment.get("merchant")`' in webhooks
    idempotency = README[
        README.index("## Idempotencia\n") : README.index("## Reintentos y timeouts\n")
    ]
    assert "(`payments.merchants.create`, `update`, `deactivate` y `reactivate`)" in idempotency
    retries = README[README.index("## Reintentos y timeouts\n") : README.index("## Paginación\n")]
    assert "crear un merchant o cambiar su descriptor, hasta 45 s" in retries
    sandbox = README[
        README.index("\n## Sandbox\n") : README.index("\n## Tests de tu integración\n")
    ]
    for text in (
        "**Merchants.**",
        "Nosotros nunca desactivamos un merchant de un sandbox.",
        "los `mch_…` del sandbox no existen en tu cuenta real",
        'code == "MERCHANT_NOT_FOUND"',
    ):
        assert text in sandbox, text
    security = README[
        README.index("\n## Seguridad\n") : README.index("\n## Versionado y compatibilidad\n")
    ]
    assert "**El CUIL o CUIT de tus merchants también puede ser un dato personal**" in security
    global_style = README[README.index("## Estilo global\n") : README.index("## Async\n")]
    assert "`rayacash.Merchant.create/retrieve/list/modify/deactivate/reactivate(...)`" in (
        global_style
    )
    # Los ejemplos: el alta con su clave y el CUIT como texto; el pago con el id, no el Merchant.
    create = next(block for block in BLOCKS if "payments.merchants.create(" in block)
    assert 'tax_id="30715986423"' in create
    assert "idempotency_key=" in create
    payment = next(block for block in BLOCKS if "merchant=merchant.id" in block)
    assert "merchant=merchant)" not in payment
    # Nunca la entidad que emite los CVUs, cómo los guardamos ni los interruptores: son internos.
    for word in ("PHILIDOR", "Coinag", "pool", "interruptor", "piloto de"):
        assert word.lower() not in section.lower(), word
    # Sin precios.
    assert not re.search(r"\$\s?\d|\bARS\s?\d|\bUSD\s?\d", section)


# Lo que lee quien integra los merchants, además de su sección del README.
MERCHANT_SOURCES = (
    "src/rayacash/_merchant.py",
    "src/rayacash/_merchant_service.py",
    "examples/cobrar_con_merchants.py",
)


def test_the_merchants_docs_never_name_the_bank() -> None:
    # El descriptor lo verificamos nosotros: el banco solo aparece donde quien paga ve el nombre
    # («su banco o billetera»), y DESCRIPTOR_REJECTED se cita con el mensaje literal de la API.
    section = README[README.index("## Merchants\n") : README.index("## Cuentas dedicadas\n")]
    texts = {"README.md#merchants": section}
    texts.update({path: (ROOT / path).read_text(encoding="utf-8") for path in MERCHANT_SOURCES})
    for name, text in texts.items():
        assert "banco" not in text.lower().replace("su banco o billetera", ""), name
    message = merchants.ERROR_MESSAGES["DESCRIPTOR_REJECTED"]
    assert f'print("{message}")' in section
    assert f"«{message}»" in texts["examples/cobrar_con_merchants.py"]
    errors = README[README.index("## Errores\n") : README.index("## Webhooks\n")]
    assert "`DESCRIPTOR_REJECTED`: no aceptamos el descriptor del merchant" in errors
    sandbox = README[
        README.index("\n## Sandbox\n") : README.index("\n## Tests de tu integración\n")
    ]
    assert "igual que en tu cuenta real, pero sin verificar el descriptor" in sandbox


def test_the_readme_covers_the_sandbox() -> None:
    # «Sandbox» va después de «Webhooks», condicionada a que la cuenta lo tenga: las guías para IA
    # salen de este README y el sandbox puede no estar abierto para todas las cuentas.
    contents = README[README.index("## Contenido\n") : README.index("## Antes de empezar\n")]
    assert "- [Webhooks](#webhooks)\n- [Sandbox](#sandbox)\n- [Tests de tu" in contents
    sandbox = README[
        README.index("\n## Sandbox\n") : README.index("\n## Tests de tu integración\n")
    ]
    assert README.index("\n## Webhooks\n") < README.index("\n## Sandbox\n")
    assert (
        "Si en el menú de tu perfil del dashboard aparece «Crear sandbox» o «Sandboxes», tu cuenta "
        "ya lo tiene"
    ) in sandbox
    assert "Si no aparece, tu cuenta todavía no lo tiene." in sandbox
    assert any("test_helpers.payments.simulate_transfer(" in block for block in BLOCKS)
    assert (
        "| `client.test_helpers.payments.simulate_transfer(payment_id, *, amount=None, "
        "options=None)` | `POST /v1/test/payments/:id/simulate_transfer` |"
    ) in sandbox
    for text in (
        "`raya_sk_test_…`",
        "`raya_pk_test_…`",
        "`raya_at_test_…`",
        "`raya_cs_test_…`",
        "`event.livemode`",
        "`rayacash.Payment.simulate_transfer(...)`",
        'code == "SANDBOX_NOT_SUPPORTED"',
        # Un evento sale solo hacia los destinos que ya existían cuando ocurrió.
        "antes de simular",
        "después de crearlo",
        # Al pasar a la cuenta real cambian la clave y el secreto del destino.
        "`RAYA_WEBHOOK_SECRET`",
        # Una orden simulada vuelve ligada al cliente de la clave secreta: el refund va con el
        # del access_token.
        "connected.connect.orders.refund(...)",
        'code == "ACCESS_TOKEN_INVALID"',
    ):
        assert text in sandbox, text
    # Los límites de reembolso del sandbox son los de la cuenta: no son «más bajos».
    assert "más bajos" not in sandbox
    # livemode puede faltar en un evento viejo: siempre con get, nunca por atributo.
    webhooks = README[README.index("## Webhooks\n") : README.index("## Sandbox\n")]
    assert 'leelo siempre con `event.get("livemode", True)`' in webhooks
    errors = README[README.index("## Errores\n") : README.index("## Webhooks\n")]
    for code in ("SANDBOX_NOT_SUPPORTED", "SANDBOX_ONLY", "PAYMENT_NOT_PENDING"):
        assert f"`{code}`" in errors, code
    # Lo que reemplazó el sandbox (las apps tenían una cuenta para probar) no vuelve a aparecer. Las
    # frases van armadas, así el grep de los términos retirados sigue limpio en el repo.
    retired = [
        "modo de " + "prueba",
        "modo " + "test",
        "test " + "mode",
        "cuenta de " + "prueba",
        "probar sin cuentas " + "reales",
        "› " + r"test\b",
    ]
    assert not re.search("|".join(retired), README, flags=re.IGNORECASE)


def test_the_docstrings_say_we_for_webhook_destinations() -> None:
    # Los destinos de Developers › Webhooks son ``we_…`` (``whe_`` fue el prefijo de un borrador).
    sources = sorted((ROOT / "src" / "rayacash").glob("*.py"))
    assert sources
    for path in sources:
        assert "whe_" not in path.read_text(encoding="utf-8"), path.name
    assert "whe_" not in README


def test_the_sources_do_not_name_other_providers() -> None:
    # Los docstrings y comentarios salen con el paquete (help(rayacash), el editor). El nombre
    # va armado, así el grep del repo sigue limpio.
    competitor = "str" + "ipe"
    sources = sorted((ROOT / "src" / "rayacash").glob("*.py"))
    assert sources
    for path in sources:
        assert competitor not in path.read_text(encoding="utf-8").lower(), path.name
    assert competitor not in README.lower()


def test_the_offline_testing_example_runs() -> None:
    (block,) = [b for b in BLOCKS if "httpx.MockTransport" in b]
    exec(compile(block, "README.md", "exec"), {})  # no sale a la red: usa MockTransport


def test_the_readme_covers_open_amount_payments() -> None:
    # Va entre «Montos» e «Idempotencia», con su entrada en el índice.
    contents = README[README.index("## Contenido\n") : README.index("## Antes de empezar\n")]
    assert (
        "- [Montos](#montos)\n- [Monto abierto](#monto-abierto)\n- [Idempotencia](#idempotencia)\n"
    ) in contents
    assert (
        README.index("\n## Montos\n")
        < README.index("\n## Monto abierto\n")
        < README.index("\n## Idempotencia\n")
    )
    section = README[README.index("## Monto abierto\n") : README.index("## Idempotencia\n")]
    for text in (
        "existen desde la 1.6.0",
        "`amount=None`",
        "`amount_received`",
        "`float | None`",
        "https://raya.cash/pago/",
        "Cuenta solo la primera transferencia",
        "Nunca mandes `amount=0`",
        '`code == "PARAMETER_INVALID"`',
        '`code == "IDEMPOTENCY_KEY_REUSED"`',
        "links de pago de monto abierto",
        '`code == "PARAMETER_MISSING"`',
    ):
        assert text in section, text
    # El ejemplo crea el pago sin amount y el del webhook decide con amount_received.
    blocks = re.findall(r"```python\n(.*?)```", section, flags=re.DOTALL)
    assert len(blocks) == 2
    assert 'client.payments.create(\n    description="Donación",' in blocks[0]
    assert "amount=" not in blocks[0]
    assert "payment.amount_received" in blocks[1]
    # El sandbox lo repite: simulate_transfer necesita el amount de un pago de monto abierto.
    sandbox = README[README.index("## Sandbox\n") : README.index("## Tests de tu integración\n")]
    assert "En un pago de [monto abierto](#monto-abierto), `amount` es obligatorio" in sandbox


@pytest.mark.parametrize(
    "path",
    sorted((ROOT / "examples").glob("*.py")) + sorted((ROOT / "scripts").glob("*.py")),
    ids=lambda path: path.name,
)
def test_examples_compile(path: Path) -> None:
    compile(path.read_text(encoding="utf-8"), str(path), "exec")


DEDICATED_ACCOUNT_ERROR_CODES = ("DEDICATED_ACCOUNT_NOT_FOUND", "ALIAS_UNAVAILABLE")
DEDICATED_ACCOUNT_EVENT_TYPES = (
    "dedicated_account.created",
    "dedicated_account.transfer_received",
    "dedicated_account.transfer_returned",
    "dedicated_account.closed",
)
# Si la cuenta todavía no las tiene: API_NOT_ENABLED, solo entre los errores de la sección y con
# estas palabras, como en Node.js y PHP. Nunca que «se habilitan por cuenta» ni «piloto».
DEDICATED_ACCOUNTS_ENABLEMENT = (
    "Si tu cuenta todavía no tiene las cuentas dedicadas habilitadas, `create`, `retrieve` y "
    '`close` dan `PermissionDeniedError` con `code == "API_NOT_ENABLED"`: escribinos a '
    "soporte@raya.cash."
)
# Lo que sus docs nunca dicen: ni que se habilitan cuenta por cuenta ni que son un piloto.
DEDICATED_ACCOUNTS_NEVER_SAY = (
    "se habilitan",
    "habilitan por cuenta",
    "cuenta por cuenta",
    "piloto",
)
# Ni la nota de datos sensibles de description, external_reference y metadata (salió el
# 2026-12-05): solo queda la de payer.
DEDICATED_ACCOUNTS_NO_SENSITIVE_DATA_NOTE = (
    "datos personales sensibles",
    "no pongas datos personales",
)


def test_the_readme_covers_dedicated_accounts() -> None:
    # Va justo después de «Merchants» y antes de «Conciliación» (y de «Raya Connect»), con su
    # entrada en el índice y el último ítem de «Antes de empezar».
    contents = README[README.index("## Contenido\n") : README.index("## Antes de empezar\n")]
    assert (
        "- [Merchants](#merchants)\n- [Cuentas dedicadas](#cuentas-dedicadas)\n"
        "- [Conciliación](#conciliación)\n- [Raya Connect](#raya-connect)\n"
    ) in contents
    assert (
        README.index("\n## Merchants\n")
        < README.index("\n## Cuentas dedicadas\n")
        < README.index("\n## Conciliación\n")
        < README.index("\n## Raya Connect\n")
    )
    before = README[README.index("## Antes de empezar\n") : README.index("## Instalación\n")]
    items = [line for line in before.split("\n") if re.match(r"\d+\. ", line)]
    assert items[-1].startswith(
        f"{len(items)}. **Para darle un CVU fijo a cada cliente que te paga:**"
    )
    # Lo que hace falta es el negocio configurado: API_NOT_ENABLED va solo entre los errores de la
    # sección, nunca en este ítem ni en la presentación.
    assert items[-1].endswith(
        "(si no, crear una cuenta dedicada da `MERCHANT_NOT_CONFIGURED`). "
        "Ver [Cuentas dedicadas](#cuentas-dedicadas)."
    )
    assert "API_NOT_ENABLED" not in items[-1]
    section = README[README.index("## Cuentas dedicadas\n") : README.index("## Conciliación\n")]
    assert "https://raya.cash/api/dedicated-accounts" in section
    assert "Va con tu clave secreta. `client.dedicated_accounts` existe desde la 1.6.0." in section
    (own_errors,) = [
        line for line in section.split("\n") if line.startswith("- Los errores propios: ")
    ]
    assert DEDICATED_ACCOUNTS_ENABLEMENT in own_errors
    assert section.count("API_NOT_ENABLED") == 1
    # El flujo, en orden: crear → mostrar el CVU → el webhook → consultar → cerrar.
    steps = section[section.index("El flujo:") :]
    flow = [
        "dedicated_accounts.create(",
        "account.holder_name",
        '"dedicated_account.transfer_received"',
        "dedicated_accounts.retrieve(",
        "dedicated_accounts.close(",
    ]
    positions = [steps.index(step) for step in flow]
    assert positions == sorted(positions)
    for step in ("dedicated_accounts.create(", "dedicated_accounts.retrieve(", "close("):
        assert any(step in block for block in BLOCKS), step
    # La tabla con los 3 métodos y sus firmas.
    for row in (
        "| `client.dedicated_accounts.create(*, alias=None, amount=None, single_use=None, "
        "description=None, external_reference=None, metadata=None, idempotency_key=None, "
        "options=None)` | `POST /v1/dedicated_accounts` |",
        "| `client.dedicated_accounts.retrieve(cvu, *, options=None)` | "
        "`GET /v1/dedicated_accounts/:cvu` |",
        "| `client.dedicated_accounts.close(cvu, *, idempotency_key=None, options=None)` | "
        "`POST /v1/dedicated_accounts/:cvu/close` |",
    ):
        assert row in section, row
    # Lo que tiene que saber quien integra: tarda, el monto fijo, el alias, qué hacer después de un
    # error (tras un 500, un corte o la clave en uso, la cuenta pudo crearse: la misma clave, nunca
    # otra), los webhooks como registro de lo que aceptamos y devolvemos (cada transferencia por su
    # id, los demás eventos por el del evento y lo que no llegó, por soporte), los motivos de las
    # devoluciones, que no son pagos ni transferencias, el CVU como texto, el cierre definitivo, el
    # estilo global, el tope por día (también lo que no se creó) y que por la API no se le paga.
    for text in (
        "hasta ~45 s",
        "hasta 99999999.99 por transferencia",
        "`account.alias` es `None`",
        'code == "ALIAS_UNAVAILABLE"',
        'code == "BANK_UNAVAILABLE"',
        "la cuenta puede haberse creado: reintentá más tarde con la misma `idempotency_key` "
        "(está en `error.idempotency_key`), nunca con otra",
        "`account.holder_name`",
        "(si no se puede devolver, la resolvemos por soporte)",
        "No hay un listado: los webhooks son el registro de lo que aceptamos y devolvemos.",
        "Deduplicá cada transferencia por `event.data.object.id` (`dat_…`) y los demás eventos "
        "por `event.id`",
        "Si alguien te dice que transfirió a una cuenta dedicada y no tenés su evento, escribinos "
        "a soporte@raya.cash con el CVU, la fecha y el monto.",
        "(hasta 30 días)",
        "no aparece en `payments` ni en `transfers.list()`",
        "no se puede reembolsar por la API",
        "strings abiertos",
        "como número perdería los ceros del principio",
        'code == "DEDICATED_ACCOUNT_NOT_FOUND"',
        "Cerrar es definitivo",
        '`closed_by` es `"raya"`',
        "`client.close()` cierra las conexiones del cliente",
        "`rayacash.DedicatedAccount.create/retrieve/close(...)`",
        "Cada alta que intentás, también las que no se crearon, suma a un tope por día",
        '`error.data["limit"] == "daily"`',
        'code == "TEMPORARILY_UNAVAILABLE"',
        'code == "DESTINATION_NOT_SUPPORTED"',
        'code == "MERCHANT_NOT_CONFIGURED"',
        'code == "SANDBOX_NOT_SUPPORTED"',
        "[`examples/cuentas_dedicadas.py`](examples/cuentas_dedicadas.py)",
    ):
        assert text in section, text
    # Sin nota de datos personales (la de `payer` está en «Seguridad»): la lista termina en los
    # errores propios y la sección cierra con el ejemplo completo, en un párrafo aparte.
    assert not re.search(r"datos? personal", section, flags=re.IGNORECASE)
    assert section.endswith(
        '`code == "SANDBOX_NOT_SUPPORTED"`.\n\nHay un ejemplo completo en '
        "[`examples/cuentas_dedicadas.py`](examples/cuentas_dedicadas.py).\n\n"
    )
    assert own_errors.endswith('`code == "SANDBOX_NOT_SUPPORTED"`.')
    for reason in (
        "amount_mismatch",
        "account_closed",
        "account_unavailable",
        "amount_not_supported",
    ):
        assert f"| `{reason}` |" in section, reason
    # El ejemplo de crear es el de la API: con amount, description, external_reference y metadata,
    # sin alias, y con su idempotency_key.
    create = next(block for block in BLOCKS if "dedicated_accounts.create(\n" in block)
    for text in (
        "amount=45000",
        'description="Cuenta del cliente 8812"',
        'external_reference="cliente-8812"',
        'metadata={"cliente_id": "8812"}',
        "idempotency_key=",
    ):
        assert text in create, text
    assert "alias=" not in create
    # El de elegir el alias va con una variable, nunca con un alias literal: el primero que copiara
    # uno válido se lo quedaría (y uno con «cliente» siempre da ALIAS_UNAVAILABLE).
    (alias_example,) = [block for block in BLOCKS if "alias=alias," in block]
    assert "dedicated_accounts.create(" in alias_example
    assert "alias=alias,  # el alias que eligió tu sistema" in alias_example
    assert not re.search(r"\balias\s*=\s*[\"']", section)
    # Los códigos, en la sección y en la tabla de errores; los eventos, en «Webhooks», con su grupo.
    errors = README[README.index("## Errores\n") : README.index("## Webhooks\n")]
    for code in DEDICATED_ACCOUNT_ERROR_CODES:
        assert f"`{code}`" in section, code
        assert f"`{code}`" in errors, code
    assert 'en las altas de merchants y de cuentas dedicadas, `"daily"`' in errors
    webhooks = README[README.index("## Webhooks\n") : README.index("## Sandbox\n")]
    for event_type in DEDICATED_ACCOUNT_EVENT_TYPES:
        assert f"`{event_type}`" in webhooks, event_type
    assert "en el grupo «Cuentas dedicadas»" in webhooks
    assert (
        "Son el registro de lo que aceptamos y devolvemos en tus [cuentas dedicadas]"
        "(#cuentas-dedicadas) (no hay un listado): deduplicá cada transferencia por "
        "`event.data.object.id` (`dat_…`) y los demás eventos por `event.id`."
    ) in webhooks
    assert "| `DedicatedAccountTransfer` (" in webhooks
    # Idempotencia, el timeout, el estilo global, el sandbox («todavía no») y «Seguridad».
    idempotency = README[
        README.index("## Idempotencia\n") : README.index("## Reintentos y timeouts\n")
    ]
    assert "(`dedicated_accounts.create` y `close`)" in idempotency
    retries = README[README.index("## Reintentos y timeouts\n") : README.index("## Paginación\n")]
    assert "como crear una cuenta dedicada" in retries
    global_style = README[README.index("## Estilo global\n") : README.index("## Async\n")]
    assert "`rayacash.DedicatedAccount.create/retrieve/close(...)`" in global_style
    sandbox = README[
        README.index("\n## Sandbox\n") : README.index("\n## Tests de tu integración\n")
    ]
    assert "las cuentas dedicadas (`client.dedicated_accounts`)" in sandbox
    security = README[
        README.index("\n## Seguridad\n") : README.index("\n## Versionado y compatibilidad\n")
    ]
    # La nota de `payer`, entera: nada sobre description, external_reference ni metadata.
    assert (
        "\n- **Los datos de quien le transfiere a una de tus cuentas dedicadas también son datos "
        "personales:** el `payer` de los eventos `dedicated_account.transfer_*` (su nombre, su "
        "CUIL o CUIT y su cuenta). No los loguees (`print(transfer)` los muestra).\n"
    ) in security
    # Nunca «piloto» (API_NOT_ENABLED va solo entre los errores, con las palabras de arriba) ni lo
    # interno, sin nombrar al banco y sin precios.
    internal = ("piloto", "philidor", "coinag", "coelsa", "30718257073", "pool", "interruptor")
    for text in (section, items[-1]):
        lowered = text.lower()
        for word in internal:
            assert word not in lowered, word
        assert "banco" not in lowered.replace("su banco o billetera", "")
    assert not re.search(r"\$\s?\d|\bARS\s?\d|\bUSD\s?\d", section)


# Lo que lee quien integra las cuentas dedicadas, además de su sección del README y de su bloque
# del CHANGELOG.
DEDICATED_ACCOUNT_SOURCES = (
    "src/rayacash/_dedicated_account.py",
    "src/rayacash/_dedicated_account_service.py",
    "src/rayacash/_dedicated_account_transfer.py",
    "examples/cuentas_dedicadas.py",
)


def _changelog_dedicated_accounts() -> str:
    """El bloque de las cuentas dedicadas en la entrada de la 1.6.0: su párrafo y sus bullets."""
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    entry = changelog[changelog.index("## 1.6.0\n") : changelog.index("\n## 1.5.1\n")]
    block = entry[entry.index("\nCuentas dedicadas: ") + 1 :]
    end = re.search(r"\n\n(?!- )", block)  # el párrafo siguiente, si hay otro
    return block[: end.start()] if end else block


def _changelog_1_6_1() -> str:
    """La entrada de la 1.6.1 (toda de las cuentas dedicadas: la que sacó el alias elegido)."""
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    return changelog[changelog.index("\n## 1.6.1\n") + 1 : changelog.index("\n## 1.6.0\n")]


def _changelog_1_6_2() -> str:
    """La entrada de la 1.6.2 (toda de las cuentas dedicadas: la que devuelve el alias elegido)."""
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    return changelog[changelog.index("\n## 1.6.2\n") + 1 : changelog.index("\n## 1.6.1\n")]


def test_the_dedicated_accounts_docs_never_name_who_pays() -> None:
    # Las cuentas dedicadas son para cualquier cliente que te paga: su sección del README, su
    # bloque del CHANGELOG (y las entradas de la 1.6.1 y la 1.6.2), su ejemplo y sus módulos no
    # nombran un rubro ni a quién le cobrás. Las palabras van armadas, así el grep del repo sigue
    # limpio. Vale solo para lo de las cuentas dedicadas: otras secciones (como «Monto abierto»)
    # tienen sus propios ejemplos.
    fragments = ["cole" + "gio", "escue" + "la", "fami" + "lia", "alum" + "no", "cuo" + "ta"]
    banned = re.compile("|".join([*fragments, "matr[ií]" + "cula"]), flags=re.IGNORECASE)
    texts = {
        "README.md#cuentas-dedicadas": README[
            README.index("## Cuentas dedicadas\n") : README.index("## Conciliación\n")
        ],
        "CHANGELOG.md (cuentas dedicadas)": _changelog_dedicated_accounts(),
        "CHANGELOG.md (1.6.1)": _changelog_1_6_1(),
        "CHANGELOG.md (1.6.2)": _changelog_1_6_2(),
    }
    texts.update(
        {path: (ROOT / path).read_text(encoding="utf-8") for path in DEDICATED_ACCOUNT_SOURCES}
    )
    for name, text in texts.items():
        assert "dedicada" in text.lower(), name  # el recorte es el correcto
        assert banned.search(text) is None, name
    # El guard funciona: lo encontraría en el medio de una palabra y con mayúsculas.
    assert banned.search("Las " + "Cuo" + "tas")
    assert banned.search("matr" + "ícula")


def test_the_dedicated_accounts_docs_never_say_they_are_enabled_account_by_account() -> None:
    # Ni su sección del README, ni su ítem de «Antes de empezar», ni su bloque del CHANGELOG (ni
    # las entradas de la 1.6.1 y la 1.6.2), ni su ejemplo, ni sus módulos dicen que se habilitan
    # por cuenta o que son un piloto: si la cuenta todavía no las tiene, API_NOT_ENABLED va solo
    # entre los errores de la sección.
    before = README[README.index("## Antes de empezar\n") : README.index("## Instalación\n")]
    (item,) = [line for line in before.split("\n") if "**Para darle un CVU fijo" in line]
    texts = {
        "README.md#cuentas-dedicadas": README[
            README.index("## Cuentas dedicadas\n") : README.index("## Conciliación\n")
        ],
        "README.md#antes-de-empezar (cuentas dedicadas)": item,
        "CHANGELOG.md (cuentas dedicadas)": _changelog_dedicated_accounts(),
        "CHANGELOG.md (1.6.1)": _changelog_1_6_1(),
        "CHANGELOG.md (1.6.2)": _changelog_1_6_2(),
    }
    texts.update(
        {path: (ROOT / path).read_text(encoding="utf-8") for path in DEDICATED_ACCOUNT_SOURCES}
    )
    for name, text in texts.items():
        flat = " ".join(text.lower().split())  # sin cortes de línea
        assert "dedicada" in flat, name  # el recorte es el correcto
        for phrase in DEDICATED_ACCOUNTS_NEVER_SAY + DEDICATED_ACCOUNTS_NO_SENSITIVE_DATA_NOTE:
            assert phrase not in flat, (name, phrase)


def test_the_dedicated_accounts_example_warns_that_it_creates_a_real_cvu() -> None:
    example = (ROOT / "examples" / "cuentas_dedicadas.py").read_text(encoding="utf-8")
    docstring = example[: example.index('"""', 3)]
    assert "ATENCIÓN: crea un CVU real." in docstring
    assert "SANDBOX_NOT_SUPPORTED" in docstring
    assert "API_NOT_ENABLED" in docstring
    assert "piloto" not in example.lower()


def test_the_dedicated_accounts_docs_scope_the_daily_cap_and_the_record() -> None:
    # Cada alta que intentás suma al tope por día, también las que no se crearon (nunca «cuentas
    # nuevas»), y los eventos son el registro de lo que aceptamos y devolvemos, nunca «el registro»
    # a secas: lo que no se puede devolver lo resolvemos por soporte. Después de un 500, un corte o
    # la clave en uso, la cuenta pudo crearse: se reintenta con la misma clave.
    texts = {
        "README.md#cuentas-dedicadas": README[
            README.index("## Cuentas dedicadas\n") : README.index("## Conciliación\n")
        ],
        "README.md#webhooks": README[README.index("## Webhooks\n") : README.index("## Sandbox\n")],
        "CHANGELOG.md (cuentas dedicadas)": _changelog_dedicated_accounts(),
    }
    texts.update(
        {path: (ROOT / path).read_text(encoding="utf-8") for path in DEDICATED_ACCOUNT_SOURCES}
    )
    flat = {name: " ".join(text.split()) for name, text in texts.items()}  # sin cortes de línea
    record = re.compile(r"son el registro(?! de lo que aceptamos y devolvemos)", re.IGNORECASE)
    for name, text in flat.items():
        assert "cuentas nuevas" not in text.lower(), name
        assert record.search(text) is None, name
    cap = "Cada alta que intentás, también las que no se crearon, suma a un tope por día"
    service = "src/rayacash/_dedicated_account_service.py"
    for name in ("README.md#cuentas-dedicadas", "CHANGELOG.md (cuentas dedicadas)", service):
        assert cap in flat[name], name
    for text in (
        "(``APIConnectionError``)",
        '``APIError`` con ``code == "INTERNAL_ERROR"``',
        '``IdempotencyError`` con ``code == "IDEMPOTENCY_KEY_IN_USE"``',
        "la cuenta puede haberse creado: reintentá más tarde con la misma ``idempotency_key``",
        "nunca con otra",
    ):
        assert text in flat[service], text
    support = "no tenés su evento, escribinos a soporte@raya.cash con el CVU, la fecha y el monto"
    assert support in flat["src/rayacash/_dedicated_account_transfer.py"]
    # El guard funciona: «el registro» a secas no pasa.
    assert record.search("los webhooks son el registro.")


def test_the_dedicated_accounts_example_dedupes_each_transfer_and_each_event(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Cada transferencia, por su id (dat_…); los demás eventos, por event.id, porque una
    # DedicatedAccount no tiene id. Cada evento llega dos veces y se procesa una.
    spec = importlib.util.spec_from_file_location(
        "cuentas_dedicadas", ROOT / "examples" / "cuentas_dedicadas.py"
    )
    assert spec is not None
    assert spec.loader is not None
    example = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(example)  # sin la API: main() solo corre como script
    events = [
        rayacash.Event.construct_from(data)
        for data in (
            dedicated.EVENT_ACCOUNT_CREATED,
            dedicated.EVENT_TRANSFER_RECEIVED,
            dedicated.EVENT_TRANSFER_RETURNED,
            dedicated.EVENT_ACCOUNT_CLOSED,
        )
    ]
    assert "id" not in events[0].data.object
    processed: set[str] = set()
    for event in events + events:
        example.handle_event(event, processed)
    assert len(capsys.readouterr().out.splitlines()) == len(events)
    assert processed == {
        dedicated.EVENT_ACCOUNT_CREATED["id"],
        dedicated.RECEIVED_ID,
        dedicated.RETURNED_ID,
        dedicated.EVENT_ACCOUNT_CLOSED["id"],
    }


def test_the_readme_covers_single_use_dedicated_accounts() -> None:
    # single_use, en el paso 1 (crearla) con su ejemplo, y qué pasa con cada transferencia: la
    # primera que aceptamos la cierra sola (closed_by en single_use, closed_at cuando la
    # aceptamos), los dos eventos llegan en cualquier orden, las que no aceptamos no la usan, las
    # de después y la segunda de dos a la vez se devuelven, y se puede cerrar antes. closed_by es
    # un string abierto, como status.
    section = README[README.index("## Cuentas dedicadas\n") : README.index("## Conciliación\n")]
    step_1 = section[section.index("**1. Creala.**") : section.index("**2. Mostrale el CVU")]
    (example,) = [block for block in BLOCKS if "single_use=True" in block]
    assert example in step_1
    assert "dedicated_accounts.create(\n" in example
    assert "alias=" not in example
    for text in (
        "Para una cuenta de un solo uso, pasá `single_use=True`: acepta una sola transferencia.",
        "Con la primera transferencia que aceptamos (si tiene `amount`, solo una por exactamente "
        "ese monto), la cerramos sola, en ese mismo momento",
        '`closed_by` a `"single_use"` y `closed_at` es cuándo la aceptamos',
        "Te llegan `dedicated_account.transfer_received` y `dedicated_account.closed`, en "
        "cualquier orden.",
        "no la usan: se las devolvemos a quien las hizo y la cuenta sigue `active`",
        "Las que lleguen después de usada se devuelven (`account_closed`)",
        "ya no se le puede transferir (se rechaza antes de salir)",
        "Si llegan dos a la vez, aceptamos una sola: la otra se devuelve.",
        'Podés cerrarla antes de que se use (`closed_by` es `"account"`)',
        "cerrar una ya usada la devuelve como está",
        "Sin `single_use` (o con `single_use=False`), la cuenta recibe hasta que la cerrás.",
    ):
        assert text in step_1, text
    # Donde se cierra, el tercer closed_by, en el texto y en la tabla de estados; y lo que valida
    # la API.
    for text in (
        'una de un solo uso se cierra sola al usarse (`closed_by` es `"single_use"`)',
        '`"single_use"` si era de un solo uso y ya se usó',
        "`status` (de una cuenta y de una transferencia), `closed_by` y `return_reason` son "
        "strings abiertos",
        "también un `single_use` que no es `True` ni `False`",
    ):
        assert text in section, text
    # El CHANGELOG y el docstring de create dicen lo mismo, sin un Literal cerrado para closed_by.
    changelog = " ".join(_changelog_dedicated_accounts().split())
    for text in (
        "create(alias=, amount=, single_use=, description=,",
        "(`alias`, `amount`, `single_use`, `description`, `external_reference` y `metadata`)",
        "Cuentas de un solo uso: con `single_use=True`",
        "`False` viaja tal cual",
        "en cualquier orden",
        "14 claves",
        "`closed_by` (`account`, `raya` o `single_use`)",
    ):
        assert text in changelog, text
    assert "DedicatedAccountClosedBy" not in changelog
    service = (ROOT / "src/rayacash/_dedicated_account_service.py").read_text(encoding="utf-8")
    flat = " ".join(service.split())
    assert ":param single_use: ``True`` para una cuenta de un solo uso" in flat
    assert "(``alias``, ``amount``, ``single_use``, ``description``," in flat


def test_the_changelog_brings_the_alias_back() -> None:
    # La 1.6.1 sacó el alias elegido de crear una cuenta dedicada y la 1.6.2 lo devuelve, porque
    # la API lo vuelve a aceptar: todo queda como en la 1.6.0. La entrada de la 1.6.2 cuenta el
    # cambio: los cuatro métodos con alias= otra vez, sus reglas, el orden del body con el alias
    # primero, ALIAS_UNAVAILABLE de vuelta (con su clase y su data), el catálogo de 70 y que el
    # código sin alias no cambia. Sin nombrar al banco.
    entry = " ".join(_changelog_1_6_2().split())
    for text in (
        "Cuentas dedicadas: vuelve el alias elegido.",
        "La 1.6.1 sacó `alias` de crear una cuenta dedicada, pero la API lo vuelve a aceptar",
        "todo queda como en la 1.6.0.",
        "`client.dedicated_accounts.create(...)`, `create_async(...)`, "
        "`rayacash.DedicatedAccount.create(...)` y `rayacash.DedicatedAccount.create_async(...)` "
        "vuelven a recibir `alias=` (`str | None`)",
        "de 6 a 20 caracteres (letras sin tildes ni ñ, números, punto o guion), que empieza y "
        "termina con una letra o un número.",
        "Sin él (o con `None`), lo generamos nosotros.",
        "El body viaja en el orden de la API: `alias`, `amount`, `single_use`, `description`, "
        "`external_reference` y `metadata`.",
        "vuelve `ALIAS_UNAVAILABLE` (`UnprocessableEntityError`, con "
        '`error.data["field"] == "alias"`)',
        "El catálogo vuelve a 70 códigos.",
        "README: «Cuentas dedicadas» y «Errores» como en la 1.6.0, y lo mismo en "
        "`examples/cuentas_dedicadas.py`.",
        "El código que no pasa `alias` sigue igual que con la 1.6.1.",
    ):
        assert text in entry, text
    assert "banco" not in entry.lower()
    # La de la 1.6.1 es lo publicado y no se toca: sigue contando que lo sacó (los cuatro métodos
    # sin alias=, el orden del body sin él, la respuesta de la API de entonces, el objeto que no
    # cambiaba y el catálogo de 69).
    previous = " ".join(_changelog_1_6_1().split())
    for text in (
        "Cuentas dedicadas: el alias ya no se elige.",
        'si viene responde `InvalidRequestError` con `code == "PARAMETER_UNKNOWN"`',
        "`client.dedicated_accounts.create(...)`, `create_async(...)`, "
        "`rayacash.DedicatedAccount.create(...)` y `rayacash.DedicatedAccount.create_async(...)` "
        "ya no reciben `alias=`: pasarlo levanta `TypeError`, sin mandar nada.",
        "El body viaja en el orden de la API: `amount`, `single_use`, `description`, "
        "`external_reference` y `metadata`.",
        "`account.alias` no cambia",
        "sale `ALIAS_UNAVAILABLE`, y el catálogo queda en 69 códigos",
        "no espera a la 2.0.0",
    ):
        assert text in previous, text
    for text in ("6 a 20", "Para elegirlo", "`alias`, `amount`"):
        assert text not in previous, text


# --- Conciliación: la sección del README, el ejemplo y el CHANGELOG -------------------------------

RECONCILIATION_STATUSES = (
    "listed",
    "received",
    "returned",
    "not_credited",
    "support",
    "not_found",
)
# Lo que lee quien integra la conciliación, además de su sección del README y de su entrada del
# CHANGELOG.
RECONCILIATION_SOURCES = (
    "src/rayacash/_reconciliation.py",
    "src/rayacash/_reconciliation_service.py",
    "examples/conciliar_una_transferencia.py",
)


def _reconciliation_section() -> str:
    return README[README.index("## Conciliación\n") : README.index("## Raya Connect\n")]


def _changelog_1_7_0() -> str:
    """La entrada de la 1.7.0 (toda de la conciliación)."""
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    return changelog[changelog.index("## 1.7.0\n") : changelog.index("\n## 1.6.2\n")]


def test_the_readme_covers_reconciliations() -> None:
    # Va justo después de «Cuentas dedicadas» (cubre las transferencias a tu CVU, a tus pagos y a
    # tus cuentas dedicadas) y antes de «Raya Connect», con su entrada en el índice. No suma un
    # ítem a «Antes de empezar»: alcanza con la clave secreta.
    contents = README[README.index("## Contenido\n") : README.index("## Antes de empezar\n")]
    assert (
        "- [Cuentas dedicadas](#cuentas-dedicadas)\n- [Conciliación](#conciliación)\n"
        "- [Raya Connect](#raya-connect)\n"
    ) in contents
    assert (
        README.index("\n## Cuentas dedicadas\n")
        < README.index("\n## Conciliación\n")
        < README.index("\n## Raya Connect\n")
    )
    before = README[README.index("## Antes de empezar\n") : README.index("## Instalación\n")]
    assert "reconciliations" not in before
    assert "[Conciliación](#conciliación)" in README[: README.index("## Contenido\n")]
    section = _reconciliation_section()
    for text in (
        "https://raya.cash/api/reconciliations",
        "Va con tu clave secreta. `client.reconciliations` existe desde la 1.7.0.",
        "**Es solo una consulta: no acredita ni devuelve nada.**",
        # Dónde está el COELSA ID y que es la reference de una Transfer o de una
        # DedicatedAccountTransfer.
        "El COELSA ID está en el comprobante de la transferencia; en algunos bancos figura como "
        "«Código de identificación». Tiene 22 letras y números",
        "la `reference` de una `Transfer` o de una `DedicatedAccountTransfer`",
        "los espacios y las minúsculas los sacamos nosotros",
        # A qué transferencias sirve (un pago tuyo, también de Raya Connect a tu nombre) y a cuáles
        # no: las de los CVUs de tus clientes de Raya PSP y los pagos que tu app de Raya Connect
        # cobra para otros. Justo después, la excepción: una a un cliente de Raya PSP que ya
        # registramos es listed, en account y sin objeto.
        "a tus pagos (de la API, de un link de pago, de Raya.js o de Raya Connect a tu nombre)",
        "No sirve para las transferencias a los CVUs de tus clientes de Raya PSP ni para los "
        "pagos que tu app de Raya Connect cobra para tus cuentas conectadas: esas responden "
        "`not_found`. La excepción es una transferencia a un cliente de Raya PSP que ya "
        "registramos: responde `listed`, con `destination` en `account` y `listed` en `None`. "
        "**Es solo una consulta",
        # destination: a dónde fue, con la excepción de Raya PSP en account.
        "\n- **`destination`** dice a dónde fue. `account` es tu CVU: un depósito en tu cuenta "
        "(o, ya registrada, una transferencia al CVU de un cliente tuyo de Raya PSP). `payment` "
        "es el CVU de un pago tuyo: de la API, de un link de pago, de Raya.js o de Raya Connect a "
        "tu nombre. `dedicated_account` es una de tus cuentas dedicadas, con su CVU en "
        "`dedicated_account`. Es `None` solo en `not_found`.\n",
        # La tabla de los estados abre con lo que pasó (como en Node).
        "La respuesta es siempre una `Reconciliation`, también si no la encontramos. Lo que pasó "
        "está en `status`:\n\n| `status` | Qué quiere decir | Qué hacer |\n",
        # listed: registrada no quiere decir cobrada. Se entrega según el status de su objeto (que
        # tiene su clase por object), y puede ser None.
        "| `listed` | Ya la registramos: está en tus movimientos, en el objeto de `listed`. | "
        "Mirá el `status` de ese objeto: entregá solo con un pago `succeeded`, una transferencia "
        "`completed` o una transferencia de cuenta dedicada `received` (un pago `failed` o "
        "`refunded`, o una transferencia `returned`, no suman a tu saldo). Si `listed` es `None`, "
        "no la des por cobrada: mirala en Transacciones, en el dashboard. |",
        "un `Payment` (como el de `payments.retrieve`)",
        "una `Transfer` (un depósito a tu CVU, como el de `transfers.retrieve`)",
        "una `DedicatedAccountTransfer` (como la de sus eventos)",
        "Antes de entregar, mirá su `status`",
        "Puede ser `None` aunque esté registrada: lo que no tiene un objeto en esta API (por "
        "ejemplo, un pago de la integración anterior, o una transferencia a una cuenta dedicada "
        "que no aceptamos y todavía estamos devolviendo).",
        # returned: normalmente se la devolvemos, pero no siempre. Qué hacer según en qué está.
        "| `returned` | Llegó, pero ningún pago la tomó y no suma a tu saldo. Normalmente se la "
        "devolvemos automáticamente a quien la hizo: `returned` dice en qué está. | No entregues "
        "nada. Con `returning` o `returned`, si quien te pagó todavía te debe, pedile que vuelva "
        "a pagar; con `review` o `closed`, escribinos a soporte@raya.cash con el comprobante. |",
        "`status` es `returning` (se la estamos devolviendo), `returned` (se la devolvimos: "
        "`returned_at` dice cuándo), `review` (la estamos revisando antes de devolverla) o "
        "`closed` (no la devolvemos automáticamente: si tenés dudas, escribinos a "
        "soporte@raya.cash)",
        # El webhook que llega después de un received, por destino, y la regla de las 24 h.
        "`transfer.received` en tu CVU",
        "`payment.succeeded` (o `payment.failed`, si transfirieron de menos) en un pago",
        "`dedicated_account.transfer_received` (o `dedicated_account.transfer_returned`, si no "
        "la aceptamos) en una cuenta dedicada",
        "Si el pago ya no la toma (por ejemplo, porque venció), no hay evento: la conciliación "
        "pasa a decir `returned`.",
        "Si pasaron más de 24 h desde la transferencia y el aviso no llegó, ya no sale `received` "
        "sino `support`.",
        # not_found: un 200, sin distinguir lo ajeno de lo que no existe.
        "**`not_found` no es un error:** responde `200`",
        "No distinguimos una transferencia que no existe de una que no es tuya",
        "Una que salió de tu cuenta también da `not_found`",
        "son strings abiertos",
        # Sin idempotency_key, lo que mira el SDK y lo que responde la API.
        "No lleva `idempotency_key`: solo consulta",
        "(pasarla, también en `options`, es `TypeError`, sin mandar nada)",
        "el SDK solo mira que `coelsa_id` sea un `str`",
        '`code == "PARAMETER_INVALID"` y `error.param == "coelsa_id"`',
        '`code == "BANK_UNAVAILABLE"`',
        "`TEMPORARILY_UNAVAILABLE`",
        "`RateLimitError`",
        '`code == "SANDBOX_NOT_SUPPORTED"`',
        "Como solo consulta, probala con la clave secreta de tu cuenta (`raya_sk_live_…`).",
        "`rayacash.Reconciliation.create(...)`",
    ):
        assert text in section, text
    # Los mensajes de la API para coelsa_id, literales.
    for message in (
        reconciliations.COELSA_ID_INVALID_MESSAGE,
        reconciliations.COELSA_ID_DIGITS_MESSAGE,
        reconciliations.COELSA_ID_SANDBOX_MESSAGE,
    ):
        assert f"«{message}»" in section, message
    # Los seis estados, con qué quiere decir cada uno y qué hacer.
    for status in RECONCILIATION_STATUSES:
        assert f"| `{status}` | " in section, status
    for reason in ("no_payment", "expired_unpaid", "canceled", "paid", "failed", "refunded"):
        assert f"`{reason}`" in section, reason
    for returned_status in ("returning", "returned", "review", "closed"):
        assert f"`{returned_status}`" in section, returned_status
    # La tabla con el método y su firma.
    assert (
        "| `client.reconciliations.create(*, coelsa_id, options=None)` | "
        "`POST /v1/reconciliations` |"
    ) in section
    # El ejemplo: con el COELSA ID de la referencia y el listed con su clase.
    (example,) = [block for block in BLOCKS if "reconciliations.create(" in block]
    assert 'client.reconciliations.create(coelsa_id="M8R2T5W1Z4C7F0H3K6N9PQ")' in example
    assert "isinstance(reconciliation.listed, rayacash.Payment)" in example
    assert example in section
    # La sección cierra con el ejemplo completo, en un párrafo aparte.
    assert section.endswith(
        "probala con la clave secreta de tu cuenta (`raya_sk_live_…`).\n\nHay un ejemplo completo "
        "en [`examples/conciliar_una_transferencia.py`](examples/conciliar_una_transferencia.py)."
        "\n\n"
    )
    # Estilo global, Idempotencia (el tercer POST sin clave), Sandbox (todavía no) y Seguridad.
    global_style = README[README.index("## Estilo global\n") : README.index("## Async\n")]
    assert "`rayacash.Reconciliation.create(...)` ([Conciliación](#conciliación))" in global_style
    idempotency = README[
        README.index("## Idempotencia\n") : README.index("## Reintentos y timeouts\n")
    ]
    assert "`reconciliations.create` ([Conciliación](#conciliación)) no lleva" in idempotency
    assert (
        "Con `oauth.token` y `test_helpers.payments.simulate_transfer`, son los tres POST sin "
        "`Idempotency-Key`."
    ) in idempotency
    sandbox = README[
        README.index("\n## Sandbox\n") : README.index("\n## Tests de tu integración\n")
    ]
    assert "y la conciliación (`client.reconciliations`) responden" in sandbox
    security = README[
        README.index("\n## Seguridad\n") : README.index("\n## Versionado y compatibilidad\n")
    ]
    assert (
        "\n- **El nombre de quien te transfirió también es un dato personal:** el "
        "`transfer.payer_name` de una [conciliación](#conciliación), y los datos de quien pagó o "
        "transfirió en su `listed`. No los loguees (`print(reconciliation)` los muestra).\n"
    ) in security


def test_the_reconciliation_docs_never_name_the_network_or_internals() -> None:
    # Fuera del rótulo «COELSA ID» (y del parámetro coelsa_id), ni la red ni la entidad que emite
    # los CVUs, cómo los guardamos, los interruptores o los pilotos; nunca que el banco verifica,
    # acepta o rechaza (el banco aparece solo en «su banco o billetera» y en «en algunos bancos»,
    # del comprobante); sin precios ni los números de los límites.
    texts = {
        "README.md#conciliación": _reconciliation_section(),
        "CHANGELOG.md (1.7.0)": _changelog_1_7_0(),
    }
    texts.update(
        {path: (ROOT / path).read_text(encoding="utf-8") for path in RECONCILIATION_SOURCES}
    )
    for name, text in texts.items():
        assert "COELSA ID" in text, name  # el recorte es el correcto
        for match in re.findall(r"coelsa\w*(?: ID)?", text, flags=re.IGNORECASE):
            assert match in ("COELSA ID", "coelsa_id"), (name, match)
        lowered = " ".join(text.lower().split())  # sin cortes de línea
        for word in ("pool", "interruptor", "philidor", "coinag", "piloto", "30718257073"):
            assert word not in lowered, (name, word)
        allowed = lowered.replace("su banco o billetera", "").replace("en algunos bancos", "")
        assert "banco" not in allowed, name
        assert not re.search(r"\$\s?\d|\bARS\s?\d|\bUSD\s?\d", text), name
        assert not re.search(r"\d+\s*(?:por|/)\s*(?:minuto|hora|min\b)", lowered), name
    # El guard funciona: «Coelsa» suelto no pasa.
    assert re.findall(r"coelsa\w*(?: ID)?", "la red Coelsa", flags=re.IGNORECASE) == ["Coelsa"]


def test_the_reconciliation_docs_never_take_the_money_for_granted() -> None:
    # Registrada no quiere decir cobrada: un pago failed o refunded, o una transferencia returned,
    # también son listed, y listed puede ser None. Y una devolución es normalmente automática, pero
    # no siempre (review, closed). Nada de lo que lee quien integra la conciliación lo da por hecho,
    # ni le pide probarla con «tu clave real» en vez de la clave secreta de su cuenta.
    texts = {
        "README.md#conciliación": _reconciliation_section(),
        "CHANGELOG.md (1.7.0)": _changelog_1_7_0(),
    }
    for path in (*RECONCILIATION_SOURCES, "src/rayacash/_dedicated_account_transfer.py"):
        texts[path] = (ROOT / path).read_text(encoding="utf-8")
    init = (ROOT / "src" / "rayacash" / "__init__.py").read_text(encoding="utf-8")
    texts["src/rayacash/__init__.py (conciliación)"] = init[
        init.index("Conciliación (") : init.index("Raya Connect (")
    ]
    never = (
        "ya está en tu cuenta",
        "esté en tu cuenta",
        "ya la tenés",
        "no con `listed`",
        "no con ``listed``",
        "devuelve sola",
        "devolvemos sola",
        "la plata vuelve",
        "si se está devolviendo",
        "clave real",
        # Lo que pasó está en status (como en Node), nunca «Decidí con su status».
        "decidí con su `status`",
        "decidí con su ``status``",
        "decidí con `status`",
        "decidí con ``status``",
    )
    for name, text in texts.items():
        assert "reconciliation" in text, name  # el recorte es el correcto
        flat = " ".join(text.lower().split())  # sin cortes de línea
        for phrase in never:
            assert phrase not in flat, (name, phrase)
    # Lo que dice el servicio, el que muestran mypy y el IDE: con qué status del objeto se entrega.
    service = " ".join(texts["src/rayacash/_reconciliation_service.py"].split())
    # En el modelo, los campos se documentan con «#:», línea por línea.
    model = " ".join(re.sub(r"\n\s*#:", " ", texts["src/rayacash/_reconciliation.py"]).split())
    rule = (
        "Nunca entregues con ``received``. En ``listed``, mirá el ``status`` del objeto: entregá "
        "solo con un ``Payment`` ``succeeded``, una ``Transfer`` ``completed`` o una "
        "``DedicatedAccountTransfer`` ``received``."
    )
    assert rule in service
    assert rule in model
    for text in (
        "``payment.succeeded`` (o ``payment.failed``, si transfirieron de menos) en un pago",
        "``dedicated_account.transfer_received`` (o ``dedicated_account.transfer_returned``, si "
        "no la aceptamos) en una cuenta dedicada",
        "Normalmente se la devolvemos automáticamente a quien la hizo",
        "con ``review`` o ``closed``, escribinos a soporte@raya.cash con el comprobante",
        "No sirve para las transferencias a los CVUs de tus clientes de Raya PSP ni para los "
        "pagos que tu app de Raya Connect cobra para tus cuentas conectadas: esas responden "
        "``not_found``. La excepción es una transferencia a un cliente de Raya PSP que ya "
        "registramos: responde ``listed``, con ``destination`` en ``account`` y ``listed`` en "
        "``None``. Es solo una consulta",
        "probala con la clave secreta de tu cuenta (``raya_sk_live_…``)",
        "Lo que pasó está en ``status``:",
    ):
        assert text in service, text
    for text in (
        "Lo que pasó está en ``status``:",
        "``account`` es tu CVU: un depósito en tu cuenta (o, ya registrada, una transferencia al "
        "CVU de un cliente tuyo de Raya PSP).",
        "``payment`` es el CVU de un pago tuyo: de la API, de un link de pago, de Raya.js o de "
        "Raya Connect a tu nombre.",
        "``dedicated_account`` es una de tus cuentas dedicadas.",
        "``closed`` (no la devolvemos automáticamente: si tenés dudas, escribinos a "
        "soporte@raya.cash)",
    ):
        assert text in model, text
    # El guard funciona: lo encontraría con mayúsculas y partido en dos líneas.
    assert "ya está en tu cuenta" in " ".join("Ya está en\n    tu cuenta.".lower().split())


def test_the_reconciliation_example_describes_each_status() -> None:
    # Una línea por resultado, distinta para cada status, sin quién transfirió (payer_name es un
    # dato personal y la línea puede terminar en tus logs). Un status nuevo no rompe nada.
    # Registrada no quiere decir cobrada: en listed, dice qué quiere decir el status de su objeto.
    # En returned, nunca promete devolver una en review o closed.
    spec = importlib.util.spec_from_file_location(
        "conciliar_una_transferencia", ROOT / "examples" / "conciliar_una_transferencia.py"
    )
    assert spec is not None
    assert spec.loader is not None
    example = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(example)  # sin la API: main() solo corre como script
    docstring = example.__doc__ or ""
    for text in ("Solo consulta (POST /v1/reconciliations)", "SANDBOX_NOT_SUPPORTED"):
        assert text in docstring, text

    def describe(fixture: dict[str, Any]) -> str:
        line: str = example.describe(rayacash.Reconciliation.construct_from(fixture))
        return line

    refunded_payment = {
        **reconciliations.LISTED_PAYMENT,
        "listed": {**reconciliations.LISTED_PAYMENT["listed"], "status": "refunded"},
    }
    fixtures = [
        *reconciliations.EXAMPLES.values(),
        reconciliations.RECEIVED_ACCOUNT,
        reconciliations.NOT_CREDITED_PAYMENT,
        reconciliations.SUPPORT_DEDICATED_ACCOUNT,
        reconciliations.LISTED_DEDICATED_ACCOUNT_WITHOUT_OBJECT,
        reconciliations.LISTED_PAYMENT_FAILED,
        reconciliations.LISTED_DEDICATED_ACCOUNT_RETURNED,
        refunded_payment,
        reconciliations.RETURNED_DEDICATED_ACCOUNT,
        reconciliations.RETURNED_PAYMENT_REVIEW,
        reconciliations.RETURNED_PAYMENT_CLOSED,
    ]
    lines: dict[str, set[str]] = {}
    for fixture in fixtures:
        line = describe(fixture)
        assert "Ejemplo" not in line, line
        assert "ya está en tu cuenta" not in line.lower(), line
        lines.setdefault(fixture["status"], set()).add(line)
    assert set(lines) == set(RECONCILIATION_STATUSES)
    every = [line for status_lines in lines.values() for line in status_lines]
    assert len(every) == len(set(every))  # ningún status repite la línea de otro
    # En listed y en returned, cada resultado tiene la suya: el objeto y su status, o en qué está
    # la devolución.
    for status in ("listed", "returned"):
        same = [fixture for fixture in fixtures if fixture["status"] == status]
        assert len(lines[status]) == len(same), status
    # listed: suma a tu saldo solo con un pago succeeded, un depósito completed o una
    # transferencia a una cuenta dedicada received.
    for fixture in (
        reconciliations.LISTED_PAYMENT,
        reconciliations.LISTED_ACCOUNT,
        reconciliations.LISTED_DEDICATED_ACCOUNT,
    ):
        line = describe(fixture)
        assert fixture["listed"]["id"] in line, line
        assert f" {fixture['listed']['status']} " in line, line
        assert line.endswith(": suma a tu saldo, podés entregar."), line
    for fixture in (
        reconciliations.LISTED_PAYMENT_FAILED,
        refunded_payment,
        reconciliations.LISTED_DEDICATED_ACCOUNT_RETURNED,
    ):
        line = describe(fixture)
        assert fixture["listed"]["id"] in line, line
        assert f" {fixture['listed']['status']} " in line, line
        assert line.endswith(": no suma a tu saldo, no entregues nada."), line
    assert describe(reconciliations.LISTED_PAYMENT_FAILED).startswith(
        "Está registrada como un pago failed ("
    )
    without_object = describe(reconciliations.LISTED_DEDICATED_ACCOUNT_WITHOUT_OBJECT)
    assert "no la des por cobrada" in without_object
    assert "Transacciones, en el dashboard" in without_object
    # returned: con returning o returned, que te vuelva a pagar; con review o closed, soporte, sin
    # prometer que se la devolvemos.
    for fixture, said in (
        (reconciliations.RETURNED_DEDICATED_ACCOUNT, "se la estamos devolviendo a quien la hizo"),
        (reconciliations.RETURNED_PAYMENT, "se la devolvimos a quien la hizo"),
    ):
        line = describe(fixture)
        assert said in line, line
        assert line.endswith("Si todavía te debe, pedile que vuelva a pagar."), line
    assert "(returned, expired_unpaid)" in describe(reconciliations.RETURNED_PAYMENT)
    assert "(returning)" in describe(reconciliations.RETURNED_DEDICATED_ACCOUNT)  # sin motivo
    for fixture, said in (
        (reconciliations.RETURNED_PAYMENT_REVIEW, "la estamos revisando antes de devolverla"),
        (reconciliations.RETURNED_PAYMENT_CLOSED, "no la devolvemos automáticamente"),
    ):
        line = describe(fixture)
        assert said in line, line
        assert line.endswith("Escribinos a soporte@raya.cash con el comprobante."), line
        for promise in ("se la devolvemos", "se la devolvimos", "se la estamos devolviendo"):
            assert promise not in line, (line, promise)
    for line in lines["returned"]:
        assert line.startswith("Llegó, pero ningún pago la tomó y no suma a tu saldo"), line
    assert any("soporte@raya.cash" in line for line in lines["support"])
    # Un status nuevo, o un returned.status nuevo, no rompe nada.
    new = {**reconciliations.RECEIVED_PAYMENT, "status": "un_estado_nuevo"}
    assert "un_estado_nuevo" in describe(new)
    new_return = {
        **reconciliations.RETURNED_PAYMENT,
        "returned": {**reconciliations.RETURNED_PAYMENT["returned"], "status": "otro_nuevo"},
    }
    assert "(otro_nuevo, expired_unpaid): no entregues nada." in describe(new_return)


def test_the_changelog_covers_reconciliations() -> None:
    entry = " ".join(_changelog_1_7_0().split())
    for text in (
        "Conciliación: consultá por su COELSA ID dónde está una transferencia que te hicieron",
        "a tus pagos (de la API, de un link de pago, de Raya.js o de Raya Connect a tu nombre)",
        "No sirve para las transferencias a los CVUs de tus clientes de Raya PSP ni para los "
        "pagos que tu app de Raya Connect cobra para tus cuentas conectadas: esas responden "
        "`not_found`. La excepción es una transferencia a un cliente de Raya PSP que ya "
        "registramos: responde `listed`, con `destination` en `account` y `listed` en `None`. Es "
        "solo una consulta",
        "Es solo una consulta: no acredita ni devuelve nada.",
        "Todavía no está disponible en el sandbox.",
        "Registrada no quiere decir cobrada: entregá solo con un `Payment` `succeeded`, una "
        "`Transfer` `completed` o una `DedicatedAccountTransfer` `received`.",
        "`client.reconciliations.create(coelsa_id=)` (`POST /v1/reconciliations`)",
        '`status == "not_found"` no es un error',
        "El COELSA ID viaja solo en el body, así que el SDK nunca lo loguea.",
        "No lleva `idempotency_key`",
        "levanta `TypeError` sin mandar nada",
        "son los tres POST sin `Idempotency-Key`",
        "`rayacash.Reconciliation.create(...)` y `rayacash.Reconciliation.create_async(...)`",
        '`Reconciliation` (`"reconciliation"`, 8 claves: `object`, `coelsa_id`, `status`, '
        "`destination`, `dedicated_account`, `transfer`, `listed` y `returned`",
        "`Reconciliation.Transfer` (`amount`, `created_at` y `payer_name`",
        "`Reconciliation.Returned` (`status`, `reason` y `returned_at`)",
        "están anotados como `str`",
        "`coelsa_id` tiene que ser un `str`",
        '`error.param == "coelsa_id"`',
        "Sin códigos de error nuevos: el catálogo sigue en 70.",
        "`examples/conciliar_una_transferencia.py`",
        "Nada de lo que ya existía cambia",
    ):
        assert text in entry, text
    for status in RECONCILIATION_STATUSES:
        assert f"`{status}`" in entry, status

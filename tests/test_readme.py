"""Los ejemplos del README y de examples/ tienen que compilar (y algunos, correr)."""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

from tests import fixtures_facturador as facturador
from tests import fixtures_merchants as merchants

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
    assert "`PAYOUT_ORIGIN_UNAVAILABLE`" in README
    assert "`PAYOUT_NOT_FOUND`" in README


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


MERCHANT_ERROR_CODES = ("MERCHANT_NOT_FOUND", "MERCHANT_STATUS_CONFLICT", "DESCRIPTOR_REJECTED")


def test_the_readme_covers_merchants() -> None:
    # Va entre «Paginación» y «Raya Connect» (son pagos: client.payments.merchants), con su entrada
    # en el índice y en «Antes de empezar».
    contents = README[README.index("## Contenido\n") : README.index("## Antes de empezar\n")]
    assert (
        "- [Paginación](#paginación)\n- [Merchants](#merchants)\n- [Raya Connect](#raya-connect)\n"
    ) in contents
    assert (
        README.index("\n## Paginación\n")
        < README.index("\n## Merchants\n")
        < README.index("\n## Raya Connect\n")
    )
    before = README[README.index("## Antes de empezar\n") : README.index("## Instalación\n")]
    assert "Ver [Merchants](#merchants)." in before
    section = README[README.index("## Merchants\n") : README.index("## Raya Connect\n")]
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
    section = README[README.index("## Merchants\n") : README.index("## Raya Connect\n")]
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


@pytest.mark.parametrize(
    "path",
    sorted((ROOT / "examples").glob("*.py")) + sorted((ROOT / "scripts").glob("*.py")),
    ids=lambda path: path.name,
)
def test_examples_compile(path: Path) -> None:
    compile(path.read_text(encoding="utf-8"), str(path), "exec")

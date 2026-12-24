# rayacash

El SDK oficial de Python para la [API de Raya Cash](https://raya.cash/api). Te deja cobrar por transferencia con un CVU exclusivo por pago (también a nombre de las empresas que son tus clientes: [Merchants](#merchants)), con un link que compartís ([Links de pago](#links-de-pago)) o con un CVU fijo para cada cliente que te paga ([Cuentas dedicadas](#cuentas-dedicadas)), mandar plata a cualquier CBU, CVU o alias, consultar tu saldo, conciliar tus depósitos (y saber dónde está una transferencia que te hicieron, por su COELSA ID: [Conciliación](#conciliación)) y verificar los webhooks, con reintentos seguros e idempotencia incluidos. Y si construís una plataforma, cobrar a nombre de otras cuentas de Raya con tu comisión y enviarles dinero a tus vendedores ([Raya Connect](#raya-connect)). También, verificar la identidad de tus clientes con su DNI y una prueba de vida ([Identidad](#identidad)), darles cuentas con CVU a su nombre ([Raya PSP](#raya-psp)) y emitirles facturas electrónicas de ARCA ([Facturador](#facturador)).

```python
import rayacash

client = rayacash.RayaClient()  # lee tu clave secreta de RAYA_SECRET_KEY

payment = client.payments.create(amount=15000, description="Pedido #1042")
print(payment.bank_transfer.cvu, payment.checkout_url)
```

Versión 1.8.0. Requiere Python 3.9 o más nuevo. Los cambios de cada versión están en [CHANGELOG.md](https://github.com/rayacash/rayacash-python/blob/master/CHANGELOG.md).

## Contenido

- [Antes de empezar](#antes-de-empezar)
- [Instalación](#instalación)
- [Inicio rápido](#inicio-rápido)
- [Estilo global](#estilo-global)
- [Async](#async)
- [Montos](#montos)
- [Monto abierto](#monto-abierto)
- [Idempotencia](#idempotencia)
- [Reintentos y timeouts](#reintentos-y-timeouts)
- [Paginación](#paginación)
- [Merchants](#merchants)
- [Links de pago](#links-de-pago)
- [Cuentas dedicadas](#cuentas-dedicadas)
- [Conciliación](#conciliación)
- [Raya Connect](#raya-connect)
- [Identidad](#identidad)
- [Raya PSP](#raya-psp)
- [Facturador](#facturador)
- [Errores](#errores)
- [Webhooks](#webhooks)
- [Sandbox](#sandbox)
- [Tests de tu integración](#tests-de-tu-integración)
- [Configuración avanzada](#configuración-avanzada)
- [Seguridad](#seguridad)
- [Versionado y compatibilidad](#versionado-y-compatibilidad)
- [Desarrollo](#desarrollo)

## Antes de empezar

1. **Tu cuenta de Raya con la identidad verificada** (si no, `API_KEY_ACCOUNT_LOCKED`) y la API habilitada (si no, `API_NOT_ENABLED`: escribinos a soporte@raya.cash).
2. **Tu clave secreta** (`raya_sk_live_…`), de [Developers › API Keys](https://raya.cash/dashboard/developers/api-keys). La vas a ver completa una sola vez: guardala en una variable de entorno de tu servidor.
3. **Para cobrar:** tu negocio configurado en [Configuración › Negocio](https://raya.cash/dashboard/settings/business), con su nombre comercial aprobado. Sin eso, crear un pago o un [link de pago](#links-de-pago) da `MERCHANT_NOT_CONFIGURED` o, si solo falta el nombre comercial, `BUSINESS_NAME_REQUIRED`.
4. **Para cobrar a nombre de las empresas que son tus clientes:** además, los merchants habilitados en tu cuenta (si todavía no los tiene, responden `API_NOT_ENABLED`: escribinos a soporte@raya.cash). Ver [Merchants](#merchants).
5. **Para los webhooks:** un destino en [Developers › Webhooks](https://raya.cash/dashboard/developers/webhooks) y su secreto (`whsec_…`).
6. **Para cobrar a nombre de otras cuentas:** una app en [Developers › Integraciones › Apps](https://raya.cash/dashboard/developers/apps), con su `client_id` y su `client_secret` (`raya_cs_live_…`). Ver [Raya Connect](#raya-connect).
7. **Para enviar payouts a tus vendedores:** los payouts activados en tu cuenta (los pedís desde [Transferencias](https://raya.cash/dashboard/connect/payouts), en Negocios › Connect del dashboard: nos contás para qué los vas a usar y revisamos tu solicitud; hasta que la aprobemos, crear un payout da `PAYOUTS_NOT_ACTIVATED`) y el descriptor del comercio configurado en [Configuración › Negocio](https://raya.cash/dashboard/settings/business) (sin eso, da `PAYOUT_ORIGIN_UNAVAILABLE`).
8. **Para verificar identidades:** Identidad activada en tu cuenta (la pedís desde [Identidad](https://raya.cash/dashboard/identity), en el dashboard: nos contás para qué la vas a usar y revisamos tu solicitud; hasta que la aprobemos, crear una verificación da `IDENTITY_NOT_ACTIVATED`) y, para los resultados, un destino de webhooks con los eventos de «Identidad». Ver [Identidad](#identidad).
9. **Para darles cuentas con CVU a tus clientes:** una cuenta de empresa con Raya PSP activado (lo pedís desde [Raya PSP](https://raya.cash/dashboard/psp/customers), en el dashboard; hasta que lo aprobemos, crear clientes da `PSP_NOT_ACTIVATED`). Ver [Raya PSP](#raya-psp).
10. **Para emitir facturas electrónicas de ARCA:** el Facturador configurado en [Negocios › Facturador](https://raya.cash/dashboard/invoicing), con tu punto de venta y tu certificado de ARCA (si no aparece en el dashboard, tu cuenta todavía no lo tiene; hasta que esté listo para emitir, crear una factura da `FACTURADOR_NOT_READY`). Ver [Facturador](#facturador).
11. **Para enviar transferencias desde tu saldo:** las transferencias por API habilitadas en tu cuenta (vienen deshabilitadas: escribinos a soporte@raya.cash para habilitarlas; hasta entonces, `transfers.create` da `TRANSFERS_NOT_ENABLED`). Consultar y listar tus transferencias funciona igual.
12. **Para probar sin mover plata:** un sandbox, si en el menú de tu perfil del dashboard aparece «Crear sandbox» o «Sandboxes». Ver [Sandbox](#sandbox).
13. **Para darle un CVU fijo a cada cliente que te paga:** tu negocio configurado y con su nombre comercial aprobado, como para cobrar (si no, crear una cuenta dedicada da `MERCHANT_NOT_CONFIGURED` o, si solo falta el nombre comercial, `BUSINESS_NAME_REQUIRED`). Ver [Cuentas dedicadas](#cuentas-dedicadas).

## Instalación

```bash
pip install rayacash
# o
uv add rayacash
```

La única dependencia es [httpx](https://www.python-httpx.org/) (más `typing_extensions`).

## Inicio rápido

```python
import os
from decimal import Decimal
import rayacash

client = rayacash.RayaClient(os.environ["RAYA_SECRET_KEY"])

# Tu saldo disponible, en pesos.
balance = client.balance.retrieve()
print(balance.available)

# Cobrar: un pago con un CVU y un alias exclusivos.
payment = client.payments.create(
    amount=15000,
    description="Pedido #1042",
    external_reference="pedido-1042",
    return_url="https://tienda.example.com/pedidos/1042",
    metadata={"cliente_id": "8812"},
    idempotency_key=order.payment_idempotency_key,  # un UUID v4 guardado con el pedido
)
# Mostrá payment.bank_transfer.cvu y payment.bank_transfer.alias, o mandá a quien paga a:
print(payment.checkout_url)

# Consultar un pago (por ejemplo, cuando quien paga vuelve a return_url).
payment = client.payments.retrieve(payment.id)
if payment.status == "succeeded":
    ...  # entregá el pedido

# Reembolsar un pago (total, hasta 30 días después de pagado).
payment = client.payments.refund(payment.id, idempotency_key=refund.idempotency_key)

# Enviar una transferencia a un CBU, CVU o alias. La idempotency_key es obligatoria.
transfer = client.transfers.create(
    amount=Decimal("25000.50"),
    destination="0000123380736153041182",
    idempotency_key=payout.idempotency_key,  # guardala ANTES de llamar
)
print(transfer.status, transfer.counterparty.name)  # "pending" (otro banco) o "completed" (Raya)

# Tus depósitos de un día, página por página.
for deposit in client.transfers.list(
    direction="inbound",
    created_gte="2026-10-23T00:00:00-03:00",
    created_lt="2026-10-24T00:00:00-03:00",
    limit=100,
).auto_paging_iter():
    print(deposit.id, deposit.net_amount)
```

Cada respuesta es un objeto del SDK (`Balance`, `Transfer`, `Payment`, `ConnectOrder`, `ConnectPayout`, `User`, `OAuthToken`, `IdentityVerification`, `IdentityVerificationFiles`, `Event` o `ListObject`) que también es un `dict`: `payment.status` y `payment["status"]` dan lo mismo, y `json.dumps(payment)` anda. Los valores vienen tal como los manda la API: montos `int` o `float` y fechas en string ISO 8601 (`"2026-10-24T14:00:00Z"`). Si la API suma un campo nuevo, lo ves igual (`payment["campo_nuevo"]`).

Cada objeto trae `last_response`, con el `request_id` (`req_…`) que nos tenés que mandar si escribís a soporte:

```python
print(payment.last_response.request_id)
```

## Estilo global

También podés configurar una clave para todo el proceso y llamar a las clases:

```python
import os
import rayacash

rayacash.api_key = os.environ["RAYA_SECRET_KEY"]  # si no la asignás, se lee de RAYA_SECRET_KEY

balance = rayacash.Balance.retrieve()
payment = rayacash.Payment.create(amount=15000, description="Pedido #1042")
payment = rayacash.Payment.retrieve(payment.id)
refunded = payment.refund()  # o rayacash.Payment.refund(payment.id)
transfer = rayacash.Transfer.create(
    amount=25000, destination="proveedor.ejemplo", idempotency_key=payout.idempotency_key
)
page = rayacash.Transfer.list(direction="inbound")
```

Para las apps, también `rayacash.OAuth.token(...)`, `rayacash.User.retrieve(...)` y `rayacash.ConnectOrder.create/retrieve/refund(...)`, con `rayacash.api_key` igual al `access_token` de la cuenta conectada. `rayacash.ConnectPayout.create/retrieve/list(...)` va con tu clave secreta, igual que `rayacash.Merchant.create/retrieve/list/modify/deactivate/reactivate(...)` ([Merchants](#merchants)), `rayacash.Product.create/retrieve/list/modify(...)` y `rayacash.PaymentLink.create/retrieve/list/modify/delete/list_payments(...)` ([Links de pago](#links-de-pago)), `rayacash.DedicatedAccount.create/retrieve/close(...)` ([Cuentas dedicadas](#cuentas-dedicadas)), `rayacash.Reconciliation.create(...)` ([Conciliación](#conciliación)), `rayacash.IdentityVerification.create/retrieve/list/cancel/files(...)` (Identidad), `rayacash.PspCustomer`, `rayacash.PspTransfer` y `rayacash.PspBalance` ([Raya PSP](#raya-psp)) y `rayacash.Invoice.create/retrieve/list(...)` ([Facturador](#facturador)).

Los dos estilos usan el mismo núcleo y se comportan igual. Preferí `RayaClient` si tu proceso usa más de una clave (por ejemplo, un `access_token` por cuenta conectada) o si querés configurar cada cliente por separado. `payment.refund()` usa el cliente del que vino el pago: si lo trajiste con un `RayaClient`, usa ese cliente; si no, la configuración global.

## Async

Cada método tiene su versión `*_async`, para asyncio (FastAPI, Starlette, aiohttp…):

```python
import rayacash

client = rayacash.RayaClient()


async def conciliar() -> None:
    balance = await client.balance.retrieve_async()
    payment = await client.payments.create_async(amount=15000)
    page = await client.transfers.list_async(direction="inbound")
    async for transfer in page.auto_paging_iter():
        print(transfer.id)
    await client.aclose()  # o usá `async with rayacash.RayaClient() as client:`
```

## Montos

- La API trabaja en **pesos** (no en centavos), con hasta 2 decimales. `currency` es siempre `"ARS"`.
- **Para mandar** un monto podés pasar `int`, `Decimal`, `float` o un `str` decimal: `15000`, `Decimal("15000.50")`, `15000.5` o `"15000.50"`. Viaja como número JSON (nunca como string).
- **El SDK nunca redondea.** Si mandás más de 2 decimales (por ejemplo, un float con ruido como `0.1 + 0.2`), la API responde `PARAMETER_INVALID` y no se hace nada. Si tus montos salen de cuentas, usá `Decimal` y redondeá vos con `quantize(Decimal("0.01"))`.
- **Los montos que recibís** (`amount`, `fee`, `net_amount`, `available`…) llegan como los manda la API: `int` si son redondos y `float` si tienen centavos (salvo el `amount` de un pago de [monto abierto](#monto-abierto), que es `None` hasta que llega la transferencia). Para sumar o comparar con exactitud (por ejemplo, contra un `DecimalField` de Django), convertilos así:

```python
from decimal import Decimal

total = sum(Decimal(str(t.net_amount)) for t in page)  # exacto: Decimal("48169.59")
```

## Monto abierto

Si no sabés de antemano cuánto te van a pagar (una donación, una seña, una cuota que elige quien paga), creá el pago **sin `amount`**: quien paga transfiere el monto que quiera desde su banco o billetera, y ese es el monto del pago. Pasar `amount=None` es lo mismo. Los pagos sin `amount` existen desde la 1.6.0.

```python
import rayacash

client = rayacash.RayaClient()

payment = client.payments.create(
    description="Donación",
    external_reference="donacion-731",
    idempotency_key=donation.payment_idempotency_key,  # un UUID v4 guardado con la donación
)
print(payment.amount)  # None: el monto lo decide quien paga
print(payment.checkout_url)  # https://raya.cash/pago/…: el CVU y el alias, sin un monto
```

La primera transferencia que llega deja el pago `succeeded`, **sea del monto que sea**, y lo que llegó es el monto del pago. Por eso, antes de entregar, decidí con `amount_received` y no solo con el `status`:

```python
if event.type == "payment.succeeded":
    payment = event.data.object
    # Lo que transfirieron: en un pago de monto abierto, payment.amount es lo mismo.
    register_donation(payment.external_reference, payment.amount_received)
```

- **`payment.amount` es `None`** mientras no llega la transferencia (`pending` o `expired`); cuando llega, es lo recibido, igual a `amount_received`. Está anotado como `float | None`, así que mypy y pyright te piden contemplar el `None`: en un pago con monto, siempre es un número.
- **Cuenta solo la primera transferencia.** Un pago de monto abierto nunca falla por el monto (`failure_code` nunca es `"amount_mismatch"`), y si quien paga transfiere otra vez al mismo CVU, esa transferencia se la devolvemos sola.
- **Si esperás un mínimo** (por ejemplo, una seña), comparalo con `amount_received` antes de entregar: una transferencia de $ 1 también deja el pago `succeeded`.
- **Nunca mandes `amount=0`** para pedir un monto abierto: da `InvalidRequestError` con `code == "PARAMETER_INVALID"`. Sin `amount` y con `amount=None` es el mismo request, también para la idempotencia: reusar la `idempotency_key` de un pago con monto para uno sin monto (o al revés) da `IdempotencyError` con `code == "IDEMPOTENCY_KEY_REUSED"`.
- **Los links de pago de monto abierto** (los del dashboard y los que creás con `client.payment_links`: ver [Links de pago](#links-de-pago)) también crean pagos así: aunque tu integración nunca cree uno sin `amount`, te pueden llegar `payment.*` con `amount` en `None`.
- En el [sandbox](#sandbox), `client.test_helpers.payments.simulate_transfer` necesita el `amount` de un pago de monto abierto: sin él da `InvalidRequestError` con `code == "PARAMETER_MISSING"` (y `error.param == "amount"`).
- Como todos los métodos, tiene su `*_async` (`client.payments.create_async()`) y su forma global (`rayacash.Payment.create()`).

## Idempotencia

Con una `Idempotency-Key` podés reintentar un POST sin miedo a que se haga dos veces: si ya lo procesamos, te devolvemos el mismo resultado.

- **`transfers.create`, `connect.payouts.create`, `psp.transfers.create` e `invoices.create` exigen `idempotency_key`.** Generá un UUID v4 (`str(uuid.uuid4())`) para cada transferencia, payout o factura, **guardalo con la operación en tu base antes de llamar** y reusalo en cada reintento. Así, si tu proceso se corta después de mandar la request, el reintento no transfiere ni factura dos veces.
- En `payments.create`, `payments.refund`, las cuatro escrituras de los merchants (`payments.merchants.create`, `update`, `deactivate` y `reactivate`), las de los productos y los links de pago (`products.create` y `update`, `payment_links.create` y `update`), las dos escrituras de las cuentas dedicadas (`dedicated_accounts.create` y `close`), `identity.verifications.create`, `identity.verifications.cancel`, `psp.customers.create` y las acciones de un cliente de Raya PSP (`block`, `unblock`, `close` y `recreate`) es opcional pero recomendada. Si no la pasás, el SDK genera una que protege solo los reintentos de esa llamada.
- `reconciliations.create` ([Conciliación](#conciliación)) no lleva `idempotency_key`: solo consulta, así que reintentarla no cambia nada (pasarla, también en `options`, es `TypeError`). Con `oauth.token` y `test_helpers.payments.simulate_transfer`, son los tres POST sin `Idempotency-Key`.
- `payment_links.delete` ([Links de pago](#links-de-pago)) tampoco lleva: es un DELETE, y repetirlo deja todo igual.
- El SDK reintenta siempre con la misma clave. La que usó queda en `obj.last_response.idempotency_key` y en `error.idempotency_key`, para que puedas reintentar más tarde.
- Guardamos cada clave 24 horas, para toda tu cuenta. Usar la misma clave con otros parámetros da `IdempotencyError` con `code == "IDEMPOTENCY_KEY_REUSED"`.
- Si una transferencia, un payout o una factura terminó `failed` (o una factura, `rejected`), para intentarlo de nuevo usá una clave **nueva**: con la misma te devolvemos la respuesta original.

```python
import uuid

key = str(uuid.uuid4())
payout.save_idempotency_key(key)  # primero guardala

try:
    transfer = client.transfers.create(
        amount=25000, destination="proveedor.ejemplo", idempotency_key=key
    )
except rayacash.APIConnectionError:
    ...  # no sabemos si salió: reintentá más tarde con la MISMA key (nunca se hace dos veces)
```

## Reintentos y timeouts

El SDK reintenta solo lo que es seguro reintentar: los GET y los DELETE, que podés repetir sin riesgo, y los POST, siempre con la misma `Idempotency-Key`:

| Respuesta | ¿Reintenta? | Espera |
|---|---|---|
| Sin respuesta (corte de conexión, timeout) | Sí | Exponencial con jitter (0,5 s, 1 s, 2 s… hasta 8 s) |
| `409 IDEMPOTENCY_KEY_IN_USE` | Sí | Lo que pide `Retry-After` |
| `429 RATE_LIMITED` | Sí | `Retry-After` |
| `408`, `500`, `502`, `503`, `504` | Sí | `Retry-After` o exponencial |
| `503 API_UNAVAILABLE` (mantenimiento) | No | — |
| Cualquier otro `4xx` | No: no se hizo nada | — |

- Por defecto, **2 reintentos** (3 intentos en total). Cambialo con `RayaClient(max_network_retries=…)` o por llamada con `options={"max_network_retries": 0}`.
- Si el servidor pide esperar más de 60 s (`Retry-After`), el SDK no se queda esperando: levanta el error con `error.retry_after` para que lo reprogrames.
- **Timeout:** 65 s por intento (10 s para conectar). Crear un pago puede tardar hasta 40 s si damos de alta un CVU nuevo (y crear un merchant o cambiar su descriptor, hasta 45 s, como crear una cuenta dedicada) y el servidor corta a los 60 s, así que no lo bajes de 60. Cambialo con `RayaClient(timeout=…)` o por llamada con `options={"timeout": 90}`.

```python
client = rayacash.RayaClient(max_network_retries=4, timeout=90)
balance = client.balance.retrieve(options={"timeout": 10, "max_network_retries": 0})
```

## Paginación

`transfers.list()` devuelve una página (`ListObject`) de la más nueva a la más vieja. Iterarla recorre esa página; `auto_paging_iter()` recorre todas, pidiendo las siguientes con los mismos filtros:

```python
from datetime import datetime, timedelta, timezone

argentina = timezone(timedelta(hours=-3))
page = client.transfers.list(
    direction="inbound",  # o "outbound"
    status="completed",  # pending, completed, failed o reversed
    created_gte=datetime(2026, 10, 1, tzinfo=argentina),  # datetime con zona o string ISO 8601
    created_lt=datetime(2026, 11, 1, tzinfo=argentina),  # rango semiabierto: los meses no se pisan
    limit=100,  # de 1 a 100 (por defecto, 20)
)
for transfer in page.auto_paging_iter():
    print(transfer.id, transfer.amount)

# A mano: page.has_more, page.next_cursor y page.next_page().
```

Los cobros de tus pagos no aparecen en Transferencias: se siguen en cada `Payment` y con los webhooks `payment.*`. Los payouts sí aparecen, con el mismo `id`, y `connect.payouts.list()` pagina igual, con los mismos filtros salvo `direction`.

## Merchants

Si cobrás en nombre de las empresas que son tus clientes (por ejemplo, desde una plataforma de turnos, reservas o delivery), dalas de alta como **merchants**. Cada merchant tiene su **descriptor**: el nombre que ve quien paga en su banco o billetera y en la página de pago. Un pago que creás con `merchant` sale con un CVU a nombre de ese descriptor; el CUIT del CVU no es el del merchant ni el tuyo. La plata se acredita en tu cuenta, como la de cualquier pago: tus merchants no tienen una cuenta en Raya ni un saldo propio (para cobrar a nombre de otra cuenta de Raya está [Raya Connect](#raya-connect), y para darles a tus clientes un CVU con su propio saldo, [Raya PSP](#raya-psp)). Va con tu clave secreta y también funciona en el [sandbox](#sandbox). Si tu cuenta todavía no tiene los merchants habilitados, responde `PermissionDeniedError` con `code == "API_NOT_ENABLED"` (escribinos a soporte@raya.cash). `client.payments.merchants` existe desde la 1.5.0. La referencia completa de la API está en https://raya.cash/api/payments/merchants.

El flujo:

**1. Dalo de alta.** Antes de crearlo verificamos el descriptor, así que puede tardar hasta ~45 s: no bajes el timeout de 60 s (el del SDK es de 65 s) y usá una `idempotency_key`.

```python
import rayacash

client = rayacash.RayaClient()  # con tu clave secreta, de RAYA_SECRET_KEY

merchant = client.payments.merchants.create(
    name="Panadería Ejemplo",  # para vos: quien paga ve el descriptor
    descriptor="PANADERIA EJEMPLO",  # lo que ve quien paga
    tax_id="30715986423",  # su CUIL o CUIT, 11 dígitos sin guiones
    idempotency_key=comercio.merchant_idempotency_key,  # un UUID v4 guardado con tu comercio
)
print(merchant.id, merchant.status)  # mch_…, active
```

El descriptor tiene de 3 a 40 caracteres (letras, números, espacios y `.` `&` `-`), al menos una letra y ningún número de 6 cifras o más, y no puede incluir un nombre reservado; lo guardamos en mayúsculas y sin tildes: las letras con tilde o diéresis y la ñ quedan sin la marca (`"Panadería Ejemplo"` queda `"PANADERIA EJEMPLO"`, y `"Peñón"`, `"PENON"`), y cualquier otro carácter fuera de la lista (como `,`, `’` o `°`) da error. Si no cumple, `InvalidRequestError` con `PARAMETER_INVALID` y `error.param == "descriptor"`. Si no lo aceptamos, el merchant no se crea: `UnprocessableEntityError` con `code == "DESCRIPTOR_REJECTED"`. Si no pudimos verificar el descriptor, tampoco: `APIError` con `code == "BANK_UNAVAILABLE"` y `error.retry_after`, que el SDK no espera (es de más de 60 s); reintentar más tarde, también con la misma `idempotency_key`, es un intento nuevo.

```python
try:
    merchant = client.payments.merchants.create(
        name="Panadería Ejemplo", descriptor="PANADERIA EJEMPLO", tax_id=cuit, idempotency_key=key
    )
except rayacash.UnprocessableEntityError as error:
    if error.code == "DESCRIPTOR_REJECTED":
        print("No aceptamos ese descriptor. Probá con otro.")
except rayacash.APIError as error:
    if error.code == "BANK_UNAVAILABLE":
        print(f"No se creó: probá de nuevo en {error.retry_after} s.")
```

**2. Cobrale a su nombre.** Pasá su `id` en `merchant` al crear el pago:

```python
payment = client.payments.create(
    amount=15000,
    description="Pedido #1042",
    merchant=merchant.id,  # mch_…: el CVU sale a nombre de su descriptor
    idempotency_key=order.payment_idempotency_key,
)
print(payment.bank_transfer.cvu, payment.get("merchant"))  # el CVU y mch_…
```

Es un pago como cualquier otro (los mismos estados y los mismos webhooks `payment.*`), con el `id` del merchant en `payment.get("merchant")`. Si damos de alta un CVU a su nombre, crear el pago puede tardar hasta ~40 s. Si en ese momento no tenemos un CVU a su nombre, sale con uno a nombre de tu nombre comercial y lleva igual el `id` del merchant. El merchant tiene que estar `active` (si no, `ConflictError` con `code == "MERCHANT_STATUS_CONFLICT"`); un `id` que no es de tu cuenta da `NotFoundError` con `code == "MERCHANT_NOT_FOUND"` y `error.param == "merchant"`.

**3. Consultalo y listá los tuyos**, del más nuevo al más viejo:

```python
merchant = client.payments.merchants.retrieve("mch_8fK2nQ4xLz7Rb1Tv9Wc3Yd5H")
print(merchant.descriptor, merchant.status)  # PANADERIA EJEMPLO active

for merchant in client.payments.merchants.list(
    status="active",  # active o inactive
    limit=100,  # de 1 a 100 (por defecto, 20)
).auto_paging_iter():
    print(merchant.id, merchant.name)
```

La lista no se filtra por CUIL ni por CUIT (sería un dato personal en la URL): guardá el `id` de cada merchant con tu comercio.

**4. Cambiale el nombre o el descriptor** con `update`, mandando solo lo que cambia:

```python
merchant = client.payments.merchants.update(merchant.id, descriptor="PANADERIA EJEMPLO CENTRO")
```

Un descriptor nuevo lo verificamos, como al crearlo: si no lo aceptamos o no pudimos verificarlo, no cambia nada (tampoco `name`). Los pagos nuevos salen con el descriptor nuevo y los que ya creaste conservan su CVU. En el estilo global es `rayacash.Merchant.modify(merchant_id, ...)` o `merchant.modify(...)`, nunca `update`: un `Merchant` es un `dict` y `merchant.update(...)` es `dict.update`.

**5. Desactivalo** cuando dejás de cobrar a su nombre:

```python
merchant = client.payments.merchants.deactivate(merchant.id)  # o merchant.deactivate()
print(merchant.status, merchant.deactivated_by)  # inactive account
```

Los pagos que ya creaste a su nombre siguen igual; uno nuevo da `ConflictError` con `code == "MERCHANT_STATUS_CONFLICT"`. `reactivate` lo vuelve a activar, pero no si lo desactivamos nosotros (`deactivated_by` es `"raya"`: tampoco lo podés actualizar) o si su descriptor ya no se puede usar: también da `MERCHANT_STATUS_CONFLICT`; escribinos a soporte@raya.cash. Repetir una acción no cambia nada: un merchant que ya está como pediste vuelve igual.

```python
try:
    merchant = client.payments.merchants.reactivate(merchant.id)  # o merchant.reactivate()
except rayacash.ConflictError as error:
    if error.code == "MERCHANT_STATUS_CONFLICT" and error.data:
        print(f"No se puede: está {error.data['status']} ({error.data['deactivated_by']}).")
```

| Estado | Qué quiere decir |
|---|---|
| `active` | Le podés cobrar: los pagos con `merchant` salen a nombre de su descriptor. |
| `inactive` | Desactivado (`deactivated_by` es `"account"` si lo desactivaste vos y `"raya"` si fuimos nosotros): un pago nuevo a su nombre da `MERCHANT_STATUS_CONFLICT`. |

| Método | Endpoint |
|---|---|
| `client.payments.merchants.create(*, name, descriptor, tax_id, idempotency_key=None, options=None)` | `POST /v1/payments/merchants` |
| `client.payments.merchants.retrieve(merchant_id, *, options=None)` | `GET /v1/payments/merchants/:id` |
| `client.payments.merchants.list(*, status=None, limit=None, cursor=None, options=None)` | `GET /v1/payments/merchants` |
| `client.payments.merchants.update(merchant_id, *, name=None, descriptor=None, idempotency_key=None, options=None)` | `POST /v1/payments/merchants/:id` |
| `client.payments.merchants.deactivate(merchant_id, *, idempotency_key=None, options=None)` | `POST /v1/payments/merchants/:id/deactivate` |
| `client.payments.merchants.reactivate(merchant_id, *, idempotency_key=None, options=None)` | `POST /v1/payments/merchants/:id/reactivate` |

- Cada método tiene su `*_async`. En el estilo global, `rayacash.Merchant.create/retrieve/list/modify/deactivate/reactivate(...)`; `merchant.modify()`, `deactivate()` y `reactivate()` usan el `RayaClient` del que vino el merchant.
- Sin `idempotency_key`, las cuatro escrituras generan un UUID v4 por llamada, que protege los reintentos de esa llamada. Si llegaste al tope diario de altas, `RateLimitError` con `error.data["limit"] == "daily"` y `error.retry_after`. Como con cualquier 429, si `error.retry_after` es de 60 s o menos el SDK espera y reintenta solo, con la misma `idempotency_key`; si pasa de 60 s, levanta el `RateLimitError` enseguida.
- Antes de mandar, el SDK solo mira lo que nunca puede andar: `name`, `descriptor` y `tax_id` tienen que ser `str`, y `merchant` (en `payments.create`), el `id` como `str`, no el `Merchant`; si no, `TypeError` sin mandar nada. Lo demás lo responde la API con `PARAMETER_INVALID` y el campo en `error.param`, también un `tax_id` que es el CUIL o CUIT de tu propia cuenta.
- Los errores propios: `MERCHANT_NOT_FOUND` (404, `NotFoundError`; en `payments.create`, con `error.param == "merchant"`), `MERCHANT_STATUS_CONFLICT` (409, `ConflictError`, con `error.data["status"]` y `error.data["deactivated_by"]`) y `DESCRIPTOR_REJECTED` (422, `UnprocessableEntityError`, con `error.data["field"] == "descriptor"`). Si mandás `merchant` y tu cuenta todavía no tiene merchants, `payments.create` responde `PermissionDeniedError` con `code == "API_NOT_ENABLED"`.
- **El CUIL o CUIT de un merchant puede ser el de una persona: es un dato personal.** Mandalo solo para darlo de alta y no lo loguees (`print(merchant)` lo muestra). Las respuestas de la API, con su `tax_id`, quedan 30 días en [Developers › Logs](https://raya.cash/dashboard/developers/logs).

## Links de pago

Un **link de pago** es una página nuestra que le mandás a quien te paga: por WhatsApp, por email o en un botón de tu sitio. Quien la abre elige qué lleva y ve a qué CVU transferir, y te avisamos con un webhook cuando se acredita. Cada pago es un `Payment` común: lo consultás y lo reembolsás como a cualquier otro. Son los mismos links de [Negocios › Links de pago](https://raya.cash/dashboard/checkout), en el dashboard: los que creás con el SDK aparecen ahí, y los de ahí los podés listar, cambiar y eliminar con el SDK. Van con tu clave secreta. `client.products` y `client.payment_links` existen desde la 1.8.0. La referencia completa de la API está en https://raya.cash/api/payment-links.

El flujo:

**1. Creá el producto** que vendés. Se hace una sola vez: después lo ponés en todos los links que quieras.

```python
import rayacash

client = rayacash.RayaClient()  # con tu clave secreta, de RAYA_SECRET_KEY

product = client.products.create(
    name="Remera negra",
    unit_price=15000,  # el precio de cada unidad, en pesos
    description="Algodón peinado, talle único.",  # opcional
    image_url="https://tienda.example.com/remera-negra.jpg",  # opcional: una imagen JPG o PNG
    idempotency_key=articulo.product_idempotency_key,  # un UUID v4 guardado con tu artículo
)
print(product.id)  # prod_…: guardalo con tu artículo
```

La imagen (`image_url`: la URL `https://` pública de un JPG o un PNG de hasta 5 MB, que la responda sin redirecciones) la bajamos y la guardamos en nuestro CDN: `product.image_url` es `None` hasta que la procesamos (volvé a pedir el producto un rato después). Si no la pudimos usar no te avisamos: el producto queda sin imagen (o con la anterior).

**2. Creá el link y compartí su `checkout_url`:**

```python
link = client.payment_links.create(items=[{"product": product.id}])
print(link.id)  # plink_…: guardalo, viene en cada uno de sus pagos
print(link.checkout_url)  # https://checkout.raya.cash/…: lo que le mandás a quien te paga
```

La `checkout_url` no vence y es la misma para todos los que te paguen. En `items` van de 1 a 20: si hay varios, quien paga elige uno, con su cantidad. Lo demás es opcional:

- **`title`:** cómo se llama el link en tu dashboard. Sin él, el nombre del ítem (con varios, «Remera negra y 2 más»). No pongas nada interno: puede verse en la vista previa al compartirlo.
- **`max_quantity`:** cuántas unidades se pueden llevar en un pago, hasta 10 (el valor por defecto).
- **`max_payments`:** cuántas veces se puede pagar el link. Sin él, no tiene tope. En una suscripción, las cuotas no cuentan.
- **`promotion`:** `{"buy": 3, "pay": 2}` es un 3x2.
- **`recurring=True`:** una suscripción mensual. Todos los meses le mandamos a quien pagó un email para pagar la cuota, y cada cuota es otro `Payment`. Las suscripciones las das de baja en el dashboard.
- **`open_amount=True`:** quien paga elige el monto, como en una donación. Va con `title` y sin `items`, y sus pagos son de [monto abierto](#monto-abierto).
- **`collect`:** qué datos le pide a quien paga: `email`, `dni`, `dni_each` (el de cada persona, junto con `dni`), `phone` y `address`, en `True` o `False`. **Los ves en Negocios › Links de pago: no llegan por la API ni por los webhooks.**
- **`after_payment`:** qué ve quien paga cuando se acredita: `{"type": "message", "message": "…"}` o, con un botón para volver a tu sitio, `{"type": "redirect", "url": "https://…"}`.

**Un link por pedido.** Si tu sistema arma un link para cada pedido, no hace falta un producto: mandá un ítem suelto (`name` y `unit_price`) con el total, `max_quantity=1` (una unidad) y `max_payments=1` (se agota con el primer pago).

```python
link = client.payment_links.create(
    items=[{"name": "Pedido 1042", "unit_price": 48500.5, "description": "3 remeras y envío"}],
    max_quantity=1,
    max_payments=1,
    collect={"email": True, "phone": True, "address": True},
    after_payment={"type": "redirect", "url": "https://tienda.example.com/pedidos/1042"},
    idempotency_key=order.link_idempotency_key,  # un UUID v4 guardado con el pedido
)
order.save_payment_link(link.id)  # así sabés qué pedido te pagaron
```

Un ítem suelto queda solo en ese link: no crea un producto ni lleva imagen. Con el pedido pago, o mientras alguien lo está pagando, `link.sold_out` es `True` y nadie más puede empezar a pagarlo. El link sigue `active`: eliminalo cuando ya no lo uses.

- **Te pueden pagar dos veces el mismo link,** también con `max_payments=1`: por ejemplo, si alguien transfiere, cancela en la página y vuelve a pagar. Entregá cada pedido una sola vez: si llega otro `payment.succeeded` del mismo link con otro `id` de pago, reembolsá ese pago. Y `sold_out` no quiere decir pagado (también está en `True` mientras alguien está pagando): esperá `payment.succeeded` o mirá `paid_count`.
- **La página del link es pública:** cualquiera que tenga la URL ve el nombre, la descripción y el precio, y los buscadores la pueden mostrar. No pongas datos personales de tu cliente.

**3. Enterate de cada pago** con el webhook `payment.succeeded` ([Webhooks](#webhooks)): `metadata["payment_link"]` es el `id` del link.

```python
# En tu endpoint de webhooks, después de verificar la firma (ver Webhooks).
if event.type == "payment.succeeded":
    payment = event.data.object
    link_id = payment.metadata.get("payment_link")  # None si el pago no es de un link
    if link_id is not None:
        # Si el pedido ya tiene otro pago, no lo entregues: reembolsá este.
        fulfill_order_of_link(link_id, payment.id, payment.amount_received)
```

En `metadata` vienen también `item` (el `id` del ítem que eligió quien pagó; no viene en un link de monto abierto) y `quantity` (cuántas unidades: es un número, no un texto); su `external_reference` es `None`. Que alguien vuelva a tu sitio con el botón de `after_payment` no confirma que pagó: esperá el webhook.

**4. Eliminalo** cuando ya no lo usás, y volvé a activarlo cuando quieras:

```python
link = client.payment_links.delete(link.id)  # o link.delete()
print(link.status)  # inactive: su página ya no acepta pagos

link = client.payment_links.update(link.id, status="active")  # o link.modify(status="active")
print(link.status, link.checkout_url)  # active, con la misma checkout_url
```

Eliminar un link lo apaga, no borra nada: sus pagos quedan, los que ya estaban empezados se acreditan igual y las suscripciones que ya tenía siguen. Eliminar uno que ya está `inactive` lo devuelve como está.

**5. Listá sus pagos**, del más nuevo al más viejo:

```python
for payment in client.payment_links.list_payments(
    link.id,
    status="succeeded",  # sin status, todos
    limit=100,  # de 1 a 100 (por defecto, 20)
).auto_paging_iter():
    print(payment.id, payment.amount, payment.metadata["quantity"])
```

Son los `Payment` de siempre (`payment.refund()` reembolsa uno), también las cuotas de las suscripciones. Sin `status` vienen también los que esperan la transferencia (`pending`) y los que no se pagaron a tiempo o canceló quien iba a pagar (`expired`; si lo canceló y su transferencia llega igual antes de `expires_at`, pasa a `succeeded`). Si solo querés los totales, están en el link: `paid_count` y `paid_amount`, sin los reembolsados.

**Para cambiar un producto o un link**, mandá solo lo que cambia. El nombre, el precio, la descripción y la imagen de un producto cambian en todos los links que lo tienen, también en los que ya compartiste; lo que ya te pagaron no cambia. En un link, de `collect` cambian solo las claves que mandás y `after_payment` se reemplaza entero. Los ítems, la promoción, `recurring` y `open_amount` no se cambian: creá uno nuevo.

```python
product = client.products.update(product.id, unit_price=16500, description="")  # "" la borra
product = client.products.update(product.id, status="archived")  # no va más en links nuevos

link = client.payment_links.update(link.id, max_payments=100, collect={"email": True})
link = client.payment_links.update(link.id, max_payments="")  # sin tope otra vez
```

| Estado | Qué quiere decir |
|---|---|
| Link `active` | Se puede pagar, salvo que esté `sold_out` o que tu negocio se quede sin nombre comercial aprobado. |
| Link `inactive` | Eliminado (`deactivated_at` dice cuándo): su página no acepta pagos. Lo podés volver a activar. |
| Producto `active` | Lo podés poner en links nuevos. |
| Producto `archived` | Archivado (`archived_at` dice cuándo): no se puede poner en links nuevos; los que ya lo tienen siguen cobrando. |

| Método | Endpoint |
|---|---|
| `client.products.create(*, name, unit_price, description=None, image_url=None, idempotency_key=None, options=None)` | `POST /v1/products` |
| `client.products.retrieve(product_id, *, options=None)` | `GET /v1/products/:id` |
| `client.products.list(*, status=None, limit=None, cursor=None, options=None)` | `GET /v1/products` |
| `client.products.update(product_id, *, name=None, unit_price=None, description=None, image_url=None, status=None, idempotency_key=None, options=None)` | `POST /v1/products/:id` |
| `client.payment_links.create(*, items=None, title=None, open_amount=None, promotion=None, recurring=None, max_quantity=None, max_payments=None, collect=None, after_payment=None, idempotency_key=None, options=None)` | `POST /v1/payment_links` |
| `client.payment_links.retrieve(payment_link_id, *, options=None)` | `GET /v1/payment_links/:id` |
| `client.payment_links.list(*, status=None, limit=None, cursor=None, options=None)` | `GET /v1/payment_links` |
| `client.payment_links.update(payment_link_id, *, title=None, max_quantity=None, max_payments=None, collect=None, after_payment=None, status=None, idempotency_key=None, options=None)` | `POST /v1/payment_links/:id` |
| `client.payment_links.delete(payment_link_id, *, options=None)` | `DELETE /v1/payment_links/:id` |
| `client.payment_links.list_payments(payment_link_id, *, status=None, limit=None, cursor=None, options=None)` | `GET /v1/payment_links/:id/payments` |

- Cada método tiene su `*_async`. En el estilo global, `rayacash.Product.create/retrieve/list/modify(...)` y `rayacash.PaymentLink.create/retrieve/list/modify/delete/list_payments(...)`; `product.modify()`, `link.modify()`, `link.delete()` y `link.list_payments()` usan el `RayaClient` del que vino el objeto. En las clases es `modify`, nunca `update`: un `Product` y un `PaymentLink` son un `dict`, y `link.update(...)` es `dict.update`.
- **Los ítems se leen con `link["items"]`**, por lo mismo: `link.items` es el método `items()` de `dict`. Cada uno trae su `id` (`lit_…`), `product` (`None` en un ítem suelto), `name`, `description`, `unit_price` e `image_url`.
- **`""` borra un valor y `None` no viaja:** al actualizar, `description=""` e `image_url=""` se los sacan a un producto y `max_payments=""` deja un link sin tope. Lo que no pasás (o pasás en `None`) queda como está.
- Sin `idempotency_key`, crear y actualizar generan un UUID v4 por llamada, que protege los reintentos de esa llamada. `delete` no lleva: repetirlo deja todo igual, así que el SDK lo reintenta solo, como un GET.
- Antes de mandar, el SDK solo mira lo que nunca puede andar: `items` tiene que ser una lista de dicts (`product` es el `id`, no el `Product`, y `unit_price` acepta lo mismo que cualquier [monto](#montos)), y `promotion`, `collect` y `after_payment`, dicts; si no, `TypeError` (o `ValueError`, con un monto que no es un número) sin mandar nada. Lo demás lo responde la API con `PARAMETER_INVALID` y el campo en `error.param`, con su camino completo: `items[0].unit_price`.
- Los errores propios: `PRODUCT_NOT_FOUND` y `PAYMENT_LINK_NOT_FOUND` (404, `NotFoundError`) y `PRODUCT_ARCHIVED` (409, `ConflictError`): al crear un link, `error.data["field"]` dice cuál de los ítems, como `"items[0].product"`. Para crear un link, o volver a activarlo, tu negocio tiene que estar configurado y con su nombre comercial aprobado: si no, `PermissionDeniedError` con `code == "MERCHANT_NOT_CONFIGURED"` (qué falta, en `error.data["missing"]`) o, si solo falta el nombre comercial, `code == "BUSINESS_NAME_REQUIRED"`, y no cambia nada. Si llegaste a un máximo (también si volvés a activar un link o le cambiás la imagen a un producto), `UnprocessableEntityError` con `code == "LIMIT_EXCEEDED"` y `error.data["limit"]` en `"payment_links"` (los links activos: eliminá los que ya no uses), `"products"` (los archivados también cuentan) o `"product_images"` (las imágenes de un día); cuánto es, en `error.data["max"]`.
- Todavía no está disponible en el [sandbox](#sandbox): una clave de prueba da `PermissionDeniedError` con `code == "SANDBOX_NOT_SUPPORTED"`.

Hay un ejemplo completo en [`examples/links_de_pago.py`](https://github.com/rayacash/rayacash-python/blob/master/examples/links_de_pago.py).

## Cuentas dedicadas

Para que un cliente te pague siempre al mismo CVU, dale una **cuenta dedicada**: un CVU solo para esa cuenta, con su alias. Toda transferencia que llega a ese CVU o a su alias la aceptamos (si la cuenta tiene `amount`, solo por exactamente ese monto): se suma a tu saldo como un cobro, con el plazo de liquidación de tu cuenta, y te avisamos con el webhook `dedicated_account.transfer_received`. La que no aceptamos se la devolvemos a quien la hizo y te avisamos con `dedicated_account.transfer_returned` (si no se puede devolver, la resolvemos por soporte). Va con tu clave secreta. `client.dedicated_accounts` existe desde la 1.6.0. La referencia completa de la API está en https://raya.cash/api/dedicated-accounts.

El flujo:

**1. Creala.** Damos de alta el CVU, así que puede tardar hasta ~45 s: no bajes el timeout de 60 s (el del SDK es de 65 s) y usá una `idempotency_key`.

```python
import rayacash

client = rayacash.RayaClient()  # con tu clave secreta, de RAYA_SECRET_KEY

account = client.dedicated_accounts.create(
    amount=45000,  # opcional: sin amount, acepta cualquier monto
    description="Cuenta del cliente 8812",
    external_reference="cliente-8812",
    metadata={"cliente_id": "8812"},
    idempotency_key=cliente.account_idempotency_key,  # un UUID v4 guardado con tu cliente
)
print(account.cvu, account.alias)  # lo que le mostrás a tu cliente para que te transfiera
```

Todo es opcional. `amount` es el único monto que acepta la cuenta: una transferencia por otro monto (más o menos) se la devolvemos a quien la hizo, normalmente en unos minutos (a veces la revisamos antes de devolverla y puede demorar). Sin `amount`, acepta cualquier monto hasta 99999999.99 por transferencia. Si no pasás `alias`, le generamos uno; si no lo pudimos registrar, `account.alias` es `None` y le mostrás solo el CVU. Para elegirlo, pasalo en `alias`: de 6 a 20 caracteres (letras sin tildes ni ñ, números, punto o guion), que empiece y termine con una letra o un número; lo guardamos en minúsculas. Si no cumple, `InvalidRequestError` con `PARAMETER_INVALID` y `error.param == "alias"`. Si no está disponible, la cuenta no se crea: `UnprocessableEntityError` con `code == "ALIAS_UNAVAILABLE"`, también si te lo respondemos al reintentar con la misma `idempotency_key`: probá con otro. Si no pudimos dar de alta el CVU, tampoco se crea: `APIError` con `code == "BANK_UNAVAILABLE"` y `error.retry_after`, que el SDK no espera (es de más de 60 s); reintentar más tarde, también con la misma `idempotency_key`, es un intento nuevo. En cambio, si no te llegó la respuesta (`APIConnectionError`) o el SDK levanta un `APIError` con `code == "INTERNAL_ERROR"` o un `IdempotencyError` con `code == "IDEMPOTENCY_KEY_IN_USE"`, la cuenta puede haberse creado: reintentá más tarde con la misma `idempotency_key` (está en `error.idempotency_key`), nunca con otra; si se creó, te la devolvemos.

```python
try:
    account = client.dedicated_accounts.create(
        alias=alias,  # el alias que eligió tu sistema
        idempotency_key=key,
    )
except rayacash.UnprocessableEntityError as error:
    if error.code == "ALIAS_UNAVAILABLE":
        print("Ese alias no está disponible. Probá con otro.")
except rayacash.APIError as error:
    if error.code == "BANK_UNAVAILABLE":
        print(f"No se creó: probá de nuevo en {error.retry_after} s.")
```

Para una cuenta de un solo uso, pasá `single_use=True`: acepta una sola transferencia.

```python
account = client.dedicated_accounts.create(
    amount=45000,
    single_use=True,  # con la primera transferencia que aceptamos, la cerramos sola
    external_reference="cliente-9031",
    idempotency_key=key,
)
```

Con la primera transferencia que aceptamos (si tiene `amount`, solo una por exactamente ese monto), la cerramos sola, en ese mismo momento: `status` pasa a `"closed"`, `closed_by` a `"single_use"` y `closed_at` es cuándo la aceptamos. Te llegan `dedicated_account.transfer_received` y `dedicated_account.closed`, en cualquier orden. Las transferencias que no aceptamos (por ejemplo, por otro monto o de más de 99999999.99) no la usan: se las devolvemos a quien las hizo y la cuenta sigue `active`. Las que lleguen después de usada se devuelven (`account_closed`), y desde la app o la web de Raya ya no se le puede transferir (se rechaza antes de salir). Si llegan dos a la vez, aceptamos una sola: la otra se devuelve. Podés cerrarla antes de que se use (`closed_by` es `"account"`); cerrar una ya usada la devuelve como está. Sin `single_use` (o con `single_use=False`), la cuenta recibe hasta que la cerrás.

**2. Mostrale el CVU a tu cliente.** `account.cvu` y `account.alias` son los datos para transferir, y `account.holder_name` es el titular que ve quien transfiere: tu nombre comercial cuando creaste la cuenta. No cambia después. Desde la app o la web de Raya también se puede pagar a una cuenta dedicada (si tiene `amount`, solo por ese monto).

**3. Recibí las transferencias por webhook.** Cada una llega en un evento con una `DedicatedAccountTransfer`:

```python
if event.type == "dedicated_account.transfer_received":
    transfer = event.data.object
    if not already_processed(transfer.id):  # dat_…: el mismo evento puede llegar más de una vez
        register_payment(transfer.external_reference, transfer.amount)
elif event.type == "dedicated_account.transfer_returned":
    transfer = event.data.object
    print(transfer.return_reason)  # amount_mismatch, account_closed…
```

No hay un listado: los webhooks son el registro de lo que aceptamos y devolvemos. Deduplicá cada transferencia por `event.data.object.id` (`dat_…`) y los demás eventos por `event.id`; si tu endpoint estuvo caído, reenviá los eventos desde [Developers › Webhooks](https://raya.cash/dashboard/developers/webhooks) (hasta 30 días). Si alguien te dice que transfirió a una cuenta dedicada y no tenés su evento, escribinos a soporte@raya.cash con el CVU, la fecha y el monto. Una transferencia a una cuenta dedicada no es un pago ni una transferencia de tu cuenta: no aparece en `payments` ni en `transfers.list()`, no emite `payment.*` ni `transfer.*` y no se puede reembolsar por la API. Su `external_reference` y su `metadata` son los de la cuenta, y `amount` es `None` solo si no pudimos leer el importe.

| `return_reason` | Por qué la devolvimos |
|---|---|
| `amount_mismatch` | La cuenta tiene `amount` y la transferencia fue por otro monto (más o menos). |
| `account_closed` | La cuenta estaba cerrada. |
| `account_unavailable` | Tu cuenta de Raya no podía recibir en ese momento. |
| `amount_not_supported` | Más de 99999999.99, o un importe que no pudimos leer. |

`status` (de una cuenta y de una transferencia), `closed_by` y `return_reason` son strings abiertos, anotados como `str`: pueden sumarse valores, así que tu código tiene que tolerar uno que no conoce.

**4. Consultala** por su CVU:

```python
account = client.dedicated_accounts.retrieve("0000123360268641645335")  # el CVU, como texto
print(account.status, account.amount)  # active 45000
```

El CVU va como texto (un `str`): como número perdería los ceros del principio. Una cuenta que no existe o no es tuya da `NotFoundError` con `code == "DEDICATED_ACCOUNT_NOT_FOUND"`.

**5. Cerrala** cuando ya no la usás:

```python
account = client.dedicated_accounts.close(account.cvu)  # o account.close()
print(account.status, account.closed_by)  # closed account
```

Cerrar es definitivo: deja de aceptar, y las transferencias que lleguen después se las devolvemos a quien las hizo (`account_closed`). El CVU y su alias no se reusan, salvo que tu negocio tenga vencimiento: después de `expires_at` pueden pasar a otra cuenta tuya. Con vencimiento, una cuenta la identifican su `cvu` y su `created_at`; si ya venció, no la cierres por su CVU: cerrarías la que hoy lo tiene. Cerrar una cuenta que ya está cerrada la devuelve igual. También la podemos cerrar nosotros (`closed_by` es `"raya"`), una de un solo uso se cierra sola al usarse (`closed_by` es `"single_use"`) y una con vencimiento, a su `expires_at` (`closed_by` es `"expired"`); en todos los casos te llega `dedicated_account.closed`. `client.dedicated_accounts.close(cvu)` cierra la cuenta dedicada; `client.close()` cierra las conexiones del cliente.

| Estado | Qué quiere decir |
|---|---|
| `active` | Recibe: lo que llega (si tiene `amount`, por ese monto) se suma a tu saldo. |
| `closed` | Cerrada (`closed_by` es `"account"` si la cerraste vos, `"raya"` si fuimos nosotros, `"single_use"` si era de un solo uso y ya se usó y `"expired"` si venció: seguía `active` a su `expires_at` y la cerramos): lo que llega se devuelve. |

| Método | Endpoint |
|---|---|
| `client.dedicated_accounts.create(*, alias=None, amount=None, single_use=None, description=None, external_reference=None, metadata=None, idempotency_key=None, options=None)` | `POST /v1/dedicated_accounts` |
| `client.dedicated_accounts.retrieve(cvu, *, options=None)` | `GET /v1/dedicated_accounts/:cvu` |
| `client.dedicated_accounts.close(cvu, *, idempotency_key=None, options=None)` | `POST /v1/dedicated_accounts/:cvu/close` |

- Cada método tiene su `*_async`. En el estilo global, `rayacash.DedicatedAccount.create/retrieve/close(...)` (`close` con el CVU); `account.close()` (y `close_async()`) usa el `RayaClient` del que vino la cuenta.
- Sin `idempotency_key`, `create` y `close` generan un UUID v4 por llamada, que protege los reintentos de esa llamada. Cada alta que intentás, también las que no se crearon, suma a un tope por día: pasado, `RateLimitError` con `error.data["limit"] == "daily"` y `error.retry_after`. Creá de a una: varias a la vez pueden dar `APIError` con `code == "TEMPORARILY_UNAVAILABLE"` (con un `error.retry_after` de 60 s o menos, el SDK reintenta solo, con la misma clave).
- Antes de mandar, el SDK solo mira lo que nunca puede andar: `metadata` tiene que ser un dict, `amount` acepta lo mismo que en los pagos y el CVU tiene que ser un `str`; si no, `TypeError` (o `ValueError`, con un monto que no es un número) sin mandar nada. Lo demás lo responde la API con `PARAMETER_INVALID` y el campo en `error.param`, también un `single_use` que no es `True` ni `False`.
- Por la API no se puede pagar a una cuenta dedicada: `transfers.create`, `connect.payouts.create` y `psp.transfers.create` a su CVU o a su alias dan `UnprocessableEntityError` con `code == "DESTINATION_NOT_SUPPORTED"`.
- Los errores propios: `DEDICATED_ACCOUNT_NOT_FOUND` (404, `NotFoundError`) y `ALIAS_UNAVAILABLE` (422, `UnprocessableEntityError`, con `error.data["field"] == "alias"`). Crear una necesita tu negocio configurado y con su nombre comercial aprobado: si no, `PermissionDeniedError` con `code == "MERCHANT_NOT_CONFIGURED"` o, si solo falta el nombre comercial, `code == "BUSINESS_NAME_REQUIRED"`. Si tu cuenta todavía no tiene las cuentas dedicadas habilitadas, `create`, `retrieve` y `close` dan `PermissionDeniedError` con `code == "API_NOT_ENABLED"`: escribinos a soporte@raya.cash. Todavía no está disponible en el [sandbox](#sandbox): una clave de prueba da `PermissionDeniedError` con `code == "SANDBOX_NOT_SUPPORTED"`.

Hay un ejemplo completo en [`examples/cuentas_dedicadas.py`](https://github.com/rayacash/rayacash-python/blob/master/examples/cuentas_dedicadas.py).

## Conciliación

Si alguien te dice que te transfirió y no tenés el webhook, consultá la transferencia por su **COELSA ID**: te decimos si ya la registramos, si la recibimos y el aviso está por llegar, si llegó pero no suma a tu saldo o qué hacer. Sirve para las transferencias a tu CVU, a tus pagos (de la API, de un link de pago, de Raya.js o de Raya Connect a tu nombre) y a tus [cuentas dedicadas](#cuentas-dedicadas). No sirve para las transferencias a los CVUs de tus clientes de Raya PSP ni para los pagos que tu app de Raya Connect cobra para tus cuentas conectadas: esas responden `not_found`. La excepción es una transferencia a un cliente de Raya PSP que ya registramos: responde `listed`, con `destination` en `account` y `listed` en `None`. **Es solo una consulta: no acredita ni devuelve nada.** Va con tu clave secreta. `client.reconciliations` existe desde la 1.7.0. La referencia completa de la API está en https://raya.cash/api/reconciliations.

El COELSA ID está en el comprobante de la transferencia; en algunos bancos figura como «Código de identificación». Tiene 22 letras y números, y es el mismo identificador que la `reference` de una `Transfer` o de una `DedicatedAccountTransfer`. Mandalo tal como te lo pasaron: los espacios y las minúsculas los sacamos nosotros.

```python
import rayacash

client = rayacash.RayaClient()  # con tu clave secreta, de RAYA_SECRET_KEY

reconciliation = client.reconciliations.create(coelsa_id="M8R2T5W1Z4C7F0H3K6N9PQ")
print(reconciliation.status, reconciliation.destination)  # listed payment
if isinstance(reconciliation.listed, rayacash.Payment):
    payment = reconciliation.listed  # el mismo Payment que te da payments.retrieve
    print(payment.id, payment.status)  # c2a7e5d1-… succeeded
```

La respuesta es siempre una `Reconciliation`, también si no la encontramos. Lo que pasó está en `status`:

| `status` | Qué quiere decir | Qué hacer |
|---|---|---|
| `listed` | Ya la registramos: está en tus movimientos, en el objeto de `listed`. | Mirá el `status` de ese objeto: entregá solo con un pago `succeeded`, una transferencia `completed` o una transferencia de cuenta dedicada `received` (un pago `failed` o `refunded`, o una transferencia `returned`, no suman a tu saldo). Si `listed` es `None`, no la des por cobrada: mirala en Transacciones, en el dashboard. |
| `received` | La recibimos y el aviso de la red de transferencias está por llegar. | No entregues nada todavía: esperá el webhook (abajo) o consultá de nuevo en un rato. |
| `returned` | Llegó, pero ningún pago la tomó y no suma a tu saldo. Normalmente se la devolvemos automáticamente a quien la hizo: `returned` dice en qué está. | No entregues nada. Con `returning` o `returned`, si quien te pagó todavía te debe, pedile que vuelva a pagar; con `review` o `closed`, escribinos a soporte@raya.cash con el comprobante. |
| `not_credited` | Es para tu cuenta, pero no figura como acreditada: por eso no llegó. | Si a quien la envió le figura como hecha, que lo consulte con su banco o billetera. |
| `support` | Es para tu cuenta, pero no la podemos resolver sola. | Escribinos a soporte@raya.cash con el comprobante. |
| `not_found` | No hay una transferencia a tu cuenta con ese COELSA ID. | Revisá que esté bien escrito. Si la hicieron hace unos minutos, probá de nuevo en un rato. |

- **`destination`** dice a dónde fue. `account` es tu CVU: un depósito en tu cuenta (o, ya registrada, una transferencia al CVU de un cliente tuyo de Raya PSP). `payment` es el CVU de un pago tuyo: de la API, de un link de pago, de Raya.js o de Raya Connect a tu nombre. `dedicated_account` es una de tus cuentas dedicadas, con su CVU en `dedicated_account`. Es `None` solo en `not_found`.
- **`listed`** (solo en `listed`) es el objeto de la API donde ya está registrada, con la clase que le toca por su `object`: un `Payment` (como el de `payments.retrieve`), una `Transfer` (un depósito a tu CVU, como el de `transfers.retrieve`) o una `DedicatedAccountTransfer` (como la de sus eventos). Antes de entregar, mirá su `status` (la tabla de arriba dice con cuál). Puede ser `None` aunque esté registrada: lo que no tiene un objeto en esta API (por ejemplo, un pago de la integración anterior, o una transferencia a una cuenta dedicada que no aceptamos y todavía estamos devolviendo).
- **`transfer`** (en `received`, `returned`, `not_credited` y `support`) es lo que informa la red de transferencias: `amount` (en pesos), `created_at` (ISO 8601 en UTC) y `payer_name` (el titular de la cuenta de origen). Cada uno es `None` si no lo pudimos leer.
- **`returned`** (solo en `returned`) dice en qué está la devolución: `status` es `returning` (se la estamos devolviendo), `returned` (se la devolvimos: `returned_at` dice cuándo), `review` (la estamos revisando antes de devolverla) o `closed` (no la devolvemos automáticamente: si tenés dudas, escribinos a soporte@raya.cash); `reason`, por qué no se acreditó: `no_payment` (el CVU no esperaba ningún pago), `expired_unpaid` (llegó después del vencimiento del pago), `canceled`, `paid`, `failed` o `refunded` (llegó cuando el pago ya estaba cancelado, pagado, fallido o reembolsado), o `None` (siempre en una cuenta dedicada).
- **Después de un `received`**, cuando llega el aviso te avisamos con el webhook de siempre: `transfer.received` en tu CVU, `payment.succeeded` (o `payment.failed`, si transfirieron de menos) en un pago y `dedicated_account.transfer_received` (o `dedicated_account.transfer_returned`, si no la aceptamos) en una cuenta dedicada. Si el pago ya no la toma (por ejemplo, porque venció), no hay evento: la conciliación pasa a decir `returned`. Si pasaron más de 24 h desde la transferencia y el aviso no llegó, ya no sale `received` sino `support`.
- **`not_found` no es un error:** responde `200`, como los demás. No distinguimos una transferencia que no existe de una que no es tuya, así que nunca te dice nada de las ajenas. Una que salió de tu cuenta también da `not_found`: la conciliación es para las que te hicieron.
- `status`, `destination`, `returned.status` y `returned.reason` son strings abiertos, anotados como `str`: pueden sumarse valores, así que tu código tiene que tolerar uno que no conoce.

| Método | Endpoint |
|---|---|
| `client.reconciliations.create(*, coelsa_id, options=None)` | `POST /v1/reconciliations` |

- Tiene su `*_async`. En el estilo global, `rayacash.Reconciliation.create(...)`.
- No lleva `idempotency_key`: solo consulta, así que reintentarla no cambia nada (pasarla, también en `options`, es `TypeError`, sin mandar nada).
- Antes de mandar, el SDK solo mira que `coelsa_id` sea un `str`; si no, `TypeError` sin mandar nada. El formato lo responde la API: `InvalidRequestError` con `code == "PARAMETER_INVALID"` y `error.param == "coelsa_id"`, con uno de estos mensajes: «coelsa_id tiene que tener 22 letras y números.», «coelsa_id tiene que tener 22 letras y números: eso parece un CBU, un CVU o un número de operación.» o «coelsa_id es de una transferencia simulada en un sandbox, no de una transferencia real.».
- Si no pudimos consultar la transferencia, `APIError` con `code == "BANK_UNAVAILABLE"` (o `TEMPORARILY_UNAVAILABLE`) y un `error.retry_after` corto: el SDK reintenta solo y, si sigue, levanta el error; probá de nuevo en unos minutos. Muchas consultas seguidas dan `RateLimitError` con `error.retry_after`.
- No está disponible en el [sandbox](#sandbox): una clave de prueba da `PermissionDeniedError` con `code == "SANDBOX_NOT_SUPPORTED"`. Como solo consulta, probala con la clave secreta de tu cuenta (`raya_sk_live_…`).

Hay un ejemplo completo en [`examples/conciliar_una_transferencia.py`](https://github.com/rayacash/rayacash-python/blob/master/examples/conciliar_una_transferencia.py).

## Raya Connect

Si construís una plataforma que cobra **a nombre de otras cuentas de Raya** (un marketplace, un sistema de gestión, una pasarela), usá **Raya Connect**: creá una **app** en [Developers › Integraciones › Apps](https://raya.cash/dashboard/developers/apps). Cada cuenta que la conecte te da un `access_token` para cobrar a su nombre con tu **comisión fija** (`fee`) y para leer sus datos. Es el equivalente de las aplicaciones y el `marketplace_fee` de Mercado Pago. El flujo tiene cuatro pasos.

**1. El link de autorización.** Ponelo en tu web, por ejemplo en un botón «Conectar con Raya». Al tocarlo, la cuenta entra a Raya, ve tu app y sus permisos, y autoriza. Raya la redirige a tu `redirect_uri` (una de las registradas en la app, idéntica) con un `code` en la query, que dura 10 minutos y se canjea una sola vez.

```text
https://raya.cash/authorization?client_id=7650337728110670&response_type=code&redirect_uri=https%3A%2F%2Ftienda.example.com%2Fraya%2Fcallback
```

`state` es opcional, pero recomendado: evita que alguien le haga conectar a tu usuario una cuenta que no es la suya (CSRF). No es un valor fijo ni se escribe a mano, y no sirve para pasar datos: viaja en la URL y cualquiera lo puede cambiar. Tu botón apunta a una ruta de tu servidor que, en cada clic, genera uno aleatorio nuevo, lo guarda en la sesión y redirige al link con `&state=<ese valor>`. Raya te lo devuelve tal cual en la `redirect_uri` y ahí comprobás que sea el mismo (paso 2). Con Flask:

```python
import secrets
from urllib.parse import urlencode
from flask import redirect, session


@app.get("/raya/conectar")  # tu botón «Conectar con Raya» apunta acá
def raya_conectar():
    state = secrets.token_urlsafe(32)  # aleatorio y nuevo en cada clic
    session["raya_state"] = state
    params = {
        "client_id": "7650337728110670",
        "response_type": "code",
        "redirect_uri": "https://tienda.example.com/raya/callback",
        "state": state,
    }
    return redirect(f"https://raya.cash/authorization?{urlencode(params)}")
```

**2. Canjeá el `code` por el `access_token`.** Antes, si mandaste `state`, sacalo de la sesión (se usa una sola vez) y comparalo con el que volvió: si no había uno o no coincide, no canjees el `code`. El canje es la única request sin `Authorization`: tu app se identifica con `client_id` y `client_secret`, así que el `RayaClient` puede no tener clave. `grant_type` lo pone el SDK. Guardá `access_token` y `user_id` como guardás tu clave secreta, junto a la cuenta de tu plataforma (la de tu login, nunca la del `state`). El token **no vence**: deja de valer cuando la cuenta desconecta tu app (desde ahí, `ACCESS_TOKEN_REVOKED`) o cuando vuelve a autorizarla (se emite uno nuevo). `expires_in` y `refresh_token` vienen en `None`.

```python
import os
from flask import redirect, request, session
import rayacash

client = rayacash.RayaClient()  # sin clave: oauth.token no la necesita


@app.get("/raya/callback")  # tu redirect_uri
def raya_callback():
    # El state se usa una sola vez: sacalo de la sesión y comparalo con el que volvió.
    expected = session.pop("raya_state", None)
    if not expected or request.args.get("state") != expected:
        return "state inválido", 400  # no salió de tu botón: no canjees el code
    if request.args.get("error") == "access_denied":
        return redirect("/conectar?cancelado=1")  # la cuenta no autorizó
    token = client.oauth.token(
        client_id="7650337728110670",
        client_secret=os.environ["RAYA_CLIENT_SECRET"],  # raya_cs_live_…, solo en tu servidor
        code=request.args["code"],  # el code que llegó a tu redirect_uri
        redirect_uri="https://tienda.example.com/raya/callback",  # la misma del link
    )
    connection.save(user_id=token.user_id, access_token=token.access_token)
    return redirect("/conectar?ok=1")
```

**3. Leé los datos de la cuenta** con un `RayaClient` que use su `access_token` en lugar de tu clave secreta. Solo podés leer las cuentas conectadas a tu app (cualquier otro id da `USER_NOT_FOUND`), y nunca viene la foto del documento ni el número de trámite:

```python
connected = rayacash.RayaClient(connection.access_token)  # raya_at_live_…

user = connected.users.retrieve(connection.user_id)  # o "me"
print(user.full_name, user.identification.type, user.identification.number)  # DNI o CUIT
print(user.email, user.tax_id, user.identity_verified)
```

**4. Creá pagos a su nombre** con `connect.orders` (desde la 1.2.0). `fee` es tu comisión fija en pesos (no un porcentaje), menor que el total. Quien paga transfiere en `checkout_url` (la página de pago, con el nombre y la imagen del comercio conectado) o al CVU de `bank_transfer`. Al acreditarse, `net_amount` (el total menos `fee`) se liquida a la cuenta conectada y `fee` a la tuya, cada una con su plazo de liquidación (y las dos se pueden adelantar). Un reembolso devuelve todo lo recibido y revierte tu comisión.

```python
order = connected.connect.orders.create(
    items=[{"title": "Pedido 1042", "quantity": 1, "unit_price": 45000}],
    fee=500,  # tu comisión: se liquida a tu cuenta
    external_reference="pedido-1042",
    back_urls={
        "success": "https://tienda.example.com/pedidos/1042",
        "failure": "https://tienda.example.com/pedidos/1042/error",
    },
    auto_return="approved",  # al acreditarse, quien paga vuelve solo a back_urls.success
    notification_url="we_3fN8kQ2vX7mB1pR5tZ9cW4yD",  # tu destino de Developers › Webhooks
    metadata={"pedido_id": "1042"},
    idempotency_key=pedido.idempotency_key,  # un UUID v4 guardado con el pedido
)
print(order.checkout_url, order.net_amount)  # 44500 para la cuenta conectada
for item in order["items"]:  # order.items es el método items() de dict
    print(item.title, item.quantity, item.unit_price)

# Consultar el pago (por ejemplo, cuando quien paga vuelve a back_urls.success).
order = connected.connect.orders.retrieve(order.id)
if order.status == "succeeded":
    ...  # entregá el pedido

# Reembolsar (total, hasta 30 días después de pagado): también order.refund().
order = connected.connect.orders.refund(order.id, idempotency_key=refund.idempotency_key)
```

- Te avisamos con los webhooks `connect.order.created`, `connect.order.succeeded`, `connect.order.failed` y `connect.order.refunded` (con el `ConnectOrder` en `event.data.object`): en el destino de `notification_url` si lo mandaste, o en los suscriptos a `connect.order.*`. La cuenta conectada recibe sus `payment.*` de siempre.
- `order.id` es también el id de su `Payment`: la cuenta conectada lo ve con su propia clave en `payments.retrieve()`.
- `expires_in` (de 300 a 864000 segundos) cambia cuánto dura el pago; por defecto, el plazo del comercio conectado. Mientras está `pending` reserva un CVU de ese comercio.
- La cuenta no necesita haber configurado su negocio en Raya: si no lo hizo (`user.merchant` es `None`), el primer pago le crea el comercio con sus datos legales. Lo que sí necesita es su nombre comercial aprobado, el titular del CVU que ve quien paga: sin él, crear un pago a su nombre da `PermissionDeniedError` con `code == "CONNECTED_ACCOUNT_NAME_REQUIRED"`; pedile que lo configure en su cuenta de Raya, en Configuración › Negocio. `CONNECTED_ACCOUNT_NOT_CONFIGURED` queda para el caso raro de una cuenta sin CUIT/CUIL válido (lo resuelve soporte). Si desconectó tu app, `ACCESS_TOKEN_REVOKED`: pedile que vuelva a conectarla.
- Un `RayaClient` por cuenta conectada. Con pocas cuentas, también podés pasar el token por llamada: `client.users.retrieve("me", options={"api_key": connection.access_token})`. Con el `access_token` solo podés usar `users` y `connect.orders`; el resto de la API, incluidos los payouts, va con tu clave secreta.

**Probar en un sandbox.** Si en el menú de tu perfil del dashboard aparece «Crear sandbox» o «Sandboxes», recorré el flujo entero sin una segunda cuenta de Raya y sin plata real: una app del sandbox, usuarios de prueba que la autorizan con su email y su contraseña, y pagos que simulás con `client.test_helpers`, con sus webhooks. Ver [Sandbox](#sandbox).

**Enviá dinero a tus vendedores con `connect.payouts`** (desde la 1.2.0). Si tu plataforma le cobra a sus compradores con `client.payments.create`, a nombre de tu negocio, después le podés transferir a cada vendedor desde tu saldo, por CBU, CVU o alias. Sale de la cuenta de tu negocio. Los payouts **van con tu clave secreta**, no con el `access_token` de una cuenta conectada: la plata es tuya.

```python
import uuid
import rayacash

client = rayacash.RayaClient()  # con tu clave secreta

key = str(uuid.uuid4())
liquidacion.save_idempotency_key(key)  # primero guardala

payout = client.connect.payouts.create(
    amount=60000,  # lo que sale de tu saldo: la comisión se descuenta de acá
    destination="0000123305838495183140",  # CBU, CVU o alias del vendedor
    idempotency_key=key,
)
print(payout.status, payout.processing_fee, payout.net_amount)  # pending 870.25 59129.75
print(payout.origin.name, payout.counterparty.name)  # la cuenta de tu negocio y el titular

# Consultarlo más tarde.
payout = client.connect.payouts.retrieve(payout.id)

# Recorrer los tuyos, del más nuevo al más viejo.
for payout in client.connect.payouts.list(status="completed", limit=100).auto_paging_iter():
    print(payout.id, payout.amount, payout.processing_fee, payout.net_amount)
```

- `amount` es lo que sale de tu saldo. La cuenta de destino recibe `net_amount`, que es `amount` menos `processing_fee` (la comisión de ese payout, que puede ser `0`).
- Solo mandás `amount` y `destination`: buscamos al titular y te lo devolvemos en `counterparty`. No hay paso de confirmación: revisá el destino antes de llamar, porque cada payout mueve plata real. Los payouts todavía no están disponibles en el [sandbox](#sandbox): con una clave de prueba (`raya_sk_test_…`) responden 403 `SANDBOX_NOT_SUPPORTED`.
- La `idempotency_key` es obligatoria, como en `transfers.create`: si reintentás con la misma, no se envía dos veces. Guardala antes de llamar.
- Si el destino es una cuenta de Raya, vuelve `completed`. Si no, queda `pending` hasta que se procesa (en general, en uno o dos minutos) y te avisamos con los webhooks `transfer.sent` o `transfer.failed`, con el mismo `id`, `amount` y `processing_fee` en `fee`. Si falla (`failed`) o se revierte (`reversed`), te devolvemos `amount` entero a tu saldo, incluida la comisión.
- Sale solo de tu saldo disponible: los cobros de tus pagos se suman cuando se liquidan, así que un pago `succeeded` no significa que ya puedas enviar ese dinero. Si no te alcanza, `INSUFFICIENT_BALANCE`.
- Si tu cuenta todavía no tiene los payouts activados (no los pediste, estamos revisando tu solicitud o no la aprobamos), `connect.payouts.create` da `PermissionDeniedError` con `code == "PAYOUTS_NOT_ACTIVATED"` y no se descuenta nada: pedilos desde [Transferencias](https://raya.cash/dashboard/connect/payouts), en el dashboard. `retrieve` y `list` funcionan igual. Si no la aprobamos, escribinos a soporte@raya.cash.
- Si tu negocio todavía no tiene una cuenta propia para enviar payouts, sale `PAYOUT_ORIGIN_UNAVAILABLE`: configurá su nombre en [Configuración › Negocio](https://raya.cash/dashboard/settings/business). Un id que no existe, o que no es de tu cuenta, da `PAYOUT_NOT_FOUND`.
- Los payouts también aparecen en `transfers.list()`, con el mismo `id`: no los cuentes dos veces.

`client.oauth` y `client.users` existen desde la 1.1.0, y `client.connect` y `rayacash.ConnectOrder`, desde la 1.2.0. Si venís de la 1.1.0: `client.checkout.orders` y `rayacash.Checkout` siguen andando como alias deprecados (con un `DeprecationWarning`) hasta la 2.0.0; en código nuevo usá los nombres de arriba.

## Identidad

Con **Identidad** verificás la identidad de tus clientes: la persona le saca una foto a su DNI, hace una prueba de vida y validamos sus datos y su cara contra el Registro Nacional de las Personas (RENAPER). Vos no manejás fotos ni datos biométricos: creás la verificación desde tu servidor, con tu clave secreta, la persona la completa en nuestra página y te avisamos el resultado por webhook. `client.identity` existe desde la 1.2.0. La referencia completa de la API está en https://raya.cash/api/identity.

**1. Creá la verificación** y mandale a la persona su `url`, o abrila adentro de tu sitio con Identity.js (paso 2).

```python
import rayacash

client = rayacash.RayaClient()  # con tu clave secreta, de RAYA_SECRET_KEY

verification = client.identity.verifications.create(
    type="document",  # DNI (frente y dorso), prueba de vida y validación contra el registro
    external_reference="cliente-8812",  # tu id del cliente, sin datos personales
    metadata={"plan": "pro"},
    return_url="https://tienda.example.com/cuenta",  # a dónde vuelve desde la pantalla final
    expires_in=86400,  # segundos, de 3600 a 2592000 (por defecto, 7 días)
    idempotency_key=cliente.verification_idempotency_key,  # un UUID v4 guardado con tu cliente
)
print(verification.id, verification.url)  # idv_…: mandale url a la persona
```

`type="document"` es la verificación completa. `type="biometric"` es solo una prueba de vida, comparada con la de una `document` anterior de la misma persona: sirve para volver a confirmar a alguien que ya verificaste (por ejemplo, antes de una operación sensible), no pide el documento y se resuelve en el momento. En `reference` va el `id` de una `document` de tu cuenta ya `verified`, con `checks.registry.face_match` en `"hit"`:

```python
biometric = client.identity.verifications.create(
    type="biometric", reference="idv_3kT9vQ2mXw7Lp0aBcD4eF6gH"
)
```

Crearla no tiene costo: se cobra cada verificación que termina `verified` (lo que se cobró queda en `amount`). Las tarifas de tu cuenta están en [Identidad › Tarifas](https://raya.cash/dashboard/identity/fees).

**2. Para que la persona no salga de tu sitio, abrila con Identity.js.** Es la librería del navegador y no usa ninguna clave, solo el `id` de la verificación. Se carga de dos formas, con el mismo código: `npm install rayacash-identity`, si tu sitio usa un bundler, o un `<script>` desde el CDN de Raya. Tu servidor crea la verificación y le devuelve a tu página solo el `id`: la clave secreta nunca va al navegador.

```python
@app.post("/verificaciones")  # tu página lo llama cuando la persona toca «Verificarme»
def crear_verificacion():
    verification = client.identity.verifications.create(
        type="document", external_reference=str(current_user.id)
    )
    return {"id": verification.id}  # solo el id
```

En tu página, con npm, cuando la persona toca tu botón (`<button id="verificar" type="button">Verificarme</button>`):

```js
import { RayaIdentity } from "rayacash-identity";

const identity = RayaIdentity();
document.querySelector("#verificar").addEventListener("click", async () => {
  const response = await fetch("/verificaciones", { method: "POST" });
  const { id } = await response.json();
  const result = await identity.open(id); // result.status: "completed" o "closed"
});
```

Sin bundler, con un `<script>` desde el CDN de Raya: `<script src="https://cdn.raya.cash/identity/v1/identity.js"></script>` deja `RayaIdentity` en `window`. Después va el mismo código, sin el `import`, en un `<script>` tuyo y después del botón. `v1` es siempre la última 1.x; para fijar una versión, `https://cdn.raya.cash/identity/v1.0.0/identity.js` con el `integrity` que publica el CHANGELOG de `rayacash-identity` y `crossorigin="anonymous"`. Nunca lo cargues desde un CDN de terceros.

Lo que pasa en el navegador es solo para tu pantalla: `closed` no quiere decir que no se verificó, porque pudo seguir en su teléfono. El resultado que cuenta lo confirmás en tu servidor (pasos 3 y 4). Si tu sitio manda `Content-Security-Policy`, sumá `frame-src https://raya.cash`; con el `<script>`, sumá también `https://cdn.raya.cash` a `script-src`, y el código de tu página va en un archivo tuyo (lo cubre `'self'`) o con tu nonce: un `<script>` inline sin nonce no corre. Con npm, `script-src` no cambia. Si manda `Permissions-Policy`, `camera=(self "https://raya.cash")`. Sin Identity.js también funciona: mandá a la persona a `verification.url` y usá `return_url` para que vuelva.

**3. Esperá el webhook.** Te avisamos cuando la verificación llega a un estado final: `identity.verification.verified`, `identity.verification.declined`, `identity.verification.expired` o `identity.verification.canceled` (ver [Webhooks](#webhooks)). `event.data.object` es la `IdentityVerification`, **siempre con `person` en `None`**: los datos de la persona se piden con la API.

```python
import os

event = rayacash.Webhook.construct_event(payload, sig_header, os.environ["RAYA_WEBHOOK_SECRET"])
verification = event.data.object  # una IdentityVerification, con person en None
if event.type == "identity.verification.verified" and isinstance(
    verification, rayacash.IdentityVerification
):
    actualizar_cliente(verification.id)  # los datos de la persona, con retrieve
```

**4. Leé el resultado con `retrieve`.** Dala por buena solo cuando `status` es `"verified"`: recién ahí `person` trae los datos de la persona según el registro.

```python
verification = client.identity.verifications.retrieve("idv_3kT9vQ2mXw7Lp0aBcD4eF6gH")
if verification.status == "verified" and verification.person is not None:
    person = verification.person  # datos personales: guardá solo lo que necesitás
    print(person.first_name, person.last_name, person.document_number, person.cuil)
    print(person.address.city, person.document["copy"])  # el ejemplar del DNI, como "A"
elif verification.status == "declined" and verification.decline_reason is not None:
    print(verification.decline_reason.code)  # decidí con code, no con message
```

| Estado | Qué quiere decir |
|---|---|
| `pending` | Nadie empezó todavía. |
| `in_progress` | La persona tocó «Empezar» y está sacando las fotos o haciendo la prueba de vida. |
| `processing` | Terminó la captura y estamos validando contra el registro. |
| `verified` | Verificamos su identidad: es la única que la da por buena. |
| `declined` | No pudimos verificarla: `decline_reason.code` es `face_mismatch`, `registry_not_found`, `registry_data_mismatch`, `registry_unavailable` o `attempts_exhausted`. |
| `expired` | Pasó `expires_at` sin que la persona la terminara. |
| `canceled` | La cancelaste antes de que terminara la captura. |

- `checks` trae cada control (`document`, `liveness`, `face_match` y `registry`) con su `status`: `passed`, `failed`, `pending`, `unavailable` o `not_applicable`.
- El ejemplar del DNI se lee con `person.document["copy"]`: como todo objeto del SDK es un `dict`, `person.document.copy` es el método `copy()` de `dict` (como `order["items"]` en Raya Connect).
- Los cuatro estados finales no cambian más: para volver a intentar, creá otra verificación.

**5. Las imágenes**, si te hacen falta: `files` devuelve el frente y el dorso del DNI y la selfie, cada una con una URL firmada que vence a los 5 minutos. Bajalas enseguida, desde tu servidor, y no guardes las URLs. La que esa verificación no tiene viene en `None` (una `biometric` solo tiene `selfie`).

```python
import httpx

files = client.identity.verifications.files(verification.id)
if files.selfie is not None:
    selfie = httpx.get(files.selfie.url).content  # JPEG
```

**6. Cancelá la que ya no hace falta:** su link deja de funcionar y no se cobra. Solo mientras está `pending` o `in_progress`; si no, `ConflictError` con `code == "VERIFICATION_NOT_CANCELABLE"` y el estado en `error.data["status"]`. Cancelar una que ya está `canceled` la devuelve igual.

```python
try:
    verification = client.identity.verifications.cancel(verification.id)  # o verification.cancel()
except rayacash.ConflictError as error:
    if error.code == "VERIFICATION_NOT_CANCELABLE" and error.data:
        print(f"Ya no se puede cancelar: está {error.data['status']}.")
```

**7. Listá las tuyas**, de la más nueva a la más vieja (las de la API y las del dashboard):

```python
for verification in client.identity.verifications.list(
    status="verified",  # pending, in_progress, processing, verified, declined, expired o canceled
    type="document",  # o "biometric"
    external_reference="cliente-8812",  # coincidencia exacta
    created_gte="2026-10-01T00:00:00-03:00",  # datetime con zona o string ISO 8601
    limit=100,  # de 1 a 100 (por defecto, 20)
).auto_paging_iter():
    print(verification.id, verification.created_at)
```

| Método | Endpoint |
|---|---|
| `client.identity.verifications.create(*, type, external_reference=None, metadata=None, return_url=None, expires_in=None, reference=None, idempotency_key=None, options=None)` | `POST /v1/identity/verifications` |
| `client.identity.verifications.retrieve(verification_id, *, options=None)` | `GET /v1/identity/verifications/:id` |
| `client.identity.verifications.list(*, status=None, type=None, external_reference=None, created_gte=None, created_lt=None, limit=None, cursor=None, options=None)` | `GET /v1/identity/verifications` |
| `client.identity.verifications.cancel(verification_id, *, idempotency_key=None, options=None)` | `POST /v1/identity/verifications/:id/cancel` |
| `client.identity.verifications.files(verification_id, *, options=None)` | `GET /v1/identity/verifications/:id/files` |

- Cada método tiene su `*_async`. En el estilo global, `rayacash.IdentityVerification.create/retrieve/list/cancel/files(...)`, y `verification.cancel()` usa el cliente del que vino la verificación.
- Van con tu clave secreta, nunca con el `access_token` de una cuenta conectada. Identidad todavía no está disponible en el [sandbox](#sandbox): con una clave de prueba (`raya_sk_test_…`) responde 403 `SANDBOX_NOT_SUPPORTED`.
- Los topes de tu cuenta (verificaciones abiertas y creadas por día) responden `RateLimitError` con `error.data["limit"]` en `"open"` o `"daily"` y `retry_after` de una hora: el SDK no se queda esperando.
- **`person` y las imágenes son datos personales** de quien se verifica: usalos solo para lo que esa persona aceptó, guardá lo mínimo y no los loguees (`print(verification)` muestra `person`).

## Raya PSP

Con **Raya PSP** creás cuentas con CVU y alias a nombre de los clientes de tu empresa: cada cliente (`PspCustomer`) recibe transferencias de cualquier banco o billetera y vos transferís en su nombre. Es para cuentas de empresa con Raya PSP activado: lo pedís desde [Raya PSP](https://raya.cash/dashboard/psp/customers), en el dashboard de tu cuenta de empresa (nos contás para qué lo vas a usar y lo revisamos). Hasta que lo aprobemos, crear clientes, cambiar su estado y transferir en su nombre responden `PermissionDeniedError` con `code == "PSP_NOT_ACTIVATED"`; si no lo aprobamos, escribinos a soporte@raya.cash. Va con tu clave secreta y todavía no está disponible en el [sandbox](#sandbox): con una clave de prueba responde 403 `SANDBOX_NOT_SUPPORTED`. `client.psp` existe desde la 1.3.0. La referencia completa de la API está en https://raya.cash/api/psp.

El flujo:

**1. Creá el cliente.** Si se verificó con [Identidad](#identidad), alcanza su verificación, ya `verified`: su CUIL, su nombre y su sexo salen de ahí. Si lo verificaste vos o es una persona jurídica, mirá «Qué mandar para crearlo», más abajo.

```python
import rayacash

client = rayacash.RayaClient()  # con tu clave secreta, de RAYA_SECRET_KEY

customer = client.psp.customers.create(
    identity_verification="idv_3kT9vQ2mXw7Lp0aBcD4eF6gH",  # una verificación document verified
    external_reference="cliente-8812",  # tu id del cliente, sin datos personales
    metadata={"plan": "pro"},
    idempotency_key=cliente.psp_idempotency_key,  # un UUID v4 guardado con tu cliente
)
print(customer.id, customer.status)  # pspc_…, active
print(customer.tax_id, customer.name)  # su CUIL y su nombre, de la verificación
if customer.cvu is not None:
    print(customer.cvu.account, customer.cvu.alias)  # su CVU y su alias
```

**2. Si respondimos `202`, esperá el webhook.** `psp.customer.activated` avisa que su CVU ya está activo y puede recibir transferencias (si no pudimos, `psp.customer.failed` o `psp.customer.rejected`). Ver [Webhooks](#webhooks).

```python
import os

event = rayacash.Webhook.construct_event(payload, sig_header, os.environ["RAYA_WEBHOOK_SECRET"])
customer = event.data.object  # un PspCustomer, como estaba en ese momento
if event.type == "psp.customer.activated" and isinstance(customer, rayacash.PspCustomer):
    activar_cuenta(customer.external_reference, customer.cvu)
```

**3. Leé su estado y su saldo** con `retrieve`:

```python
customer = client.psp.customers.retrieve("pspc_7Hq2Lm9Xw4Tz1Bv8Nc3Kd6Rf")
print(customer.status, customer.balance)  # active 23649.5

balance = client.psp.customers.retrieve_balance(customer.id)
print(balance.available, balance.transferable)  # su saldo y lo que podés transferir ahora
```

**4. Transferí en su nombre**, desde su CVU a un CBU, CVU o alias. `idempotency_key` es obligatoria, como en `transfers.create`: guardala con la transferencia antes de llamar y reusala en cada reintento.

```python
from decimal import Decimal

transfer = client.psp.transfers.create(
    customer=customer.id,
    amount=Decimal("18350.50"),  # lo que baja del saldo de tu cliente
    destination="0000123380736153041182",  # CBU, CVU o alias
    idempotency_key=pago.idempotency_key,  # un UUID v4 guardado con la transferencia
)
print(transfer.id, transfer.status)  # pspt_…, pending
```

Si el destino es una cuenta de Raya, vuelve `completed`; si no, `pending` hasta que te avisamos con `psp.transfer.sent` o `psp.transfer.failed`.

**5. Lo que recibe te llega como `psp.transfer.received`**, también si está bloqueado:

```python
transfer = event.data.object
if event.type == "psp.transfer.received" and isinstance(transfer, rayacash.PspTransfer):
    acreditar(transfer.customer, transfer.amount)  # su saldo sube por el monto entero
```

**6. Bloquealo** si hace falta: sigue recibiendo, pero no puede enviar.

```python
customer = client.psp.customers.block(customer.id)  # o customer.block()
print(customer.status, customer.blocked_by)  # blocked account
```

**7. Listá los tuyos**, del más nuevo al más viejo:

```python
for customer in client.psp.customers.list(
    status="active",  # verifying, pending, active, blocked, closed, failed o rejected
    external_reference="cliente-8812",  # coincidencia exacta
    limit=100,  # de 1 a 100 (por defecto, 20)
).auto_paging_iter():
    print(customer.id, customer.balance)
```

**Tu saldo manda.** Lo que reciben tus clientes se acredita en tu cuenta y suma a tu saldo; cada cliente lleva además el suyo (`balance`), que sube con lo que recibe y baja con lo que transferís en su nombre. Para transferir en nombre de un cliente tienen que alcanzar los dos: primero tu saldo disponible (si no, `UnprocessableEntityError` con `INSUFFICIENT_BALANCE`, aunque tu cliente tenga saldo) y después el de tu cliente (`CUSTOMER_INSUFFICIENT_BALANCE`). El saldo de un cliente nunca queda negativo y no podés usar el de un cliente para transferir en nombre de otro. `client.psp.balance.retrieve()` te da los dos números: tu saldo (`available`) y la suma de los de tus clientes (`customers_balance`). Cada acreditación a un CVU de un cliente y cada transferencia en su nombre tienen una comisión que se descuenta de tu saldo (el `fee` de la `PspTransfer`); el saldo del cliente se mueve por el monto entero (`amount`). Entre dos clientes de tu cuenta no hay comisión. Los movimientos de tus clientes no aparecen en `client.transfers.list()` ni emiten `transfer.*`.

**Qué mandar para crearlo.** Depende de cómo verificaste su identidad. Son tres formas y no se mezclan:

- **Con Identidad:** si tu cliente se verificó con Raya Identity (`client.identity.verifications.create(type="document")`), mandá solo su `id` en `identity_verification` (y, si querés, `external_reference` y `metadata`). Tomamos de la verificación su CUIL (`tax_id`), su nombre y apellido del RENAPER (`name`), su sexo y su nacionalidad, y `person_type` es `"F"`: con ella no mandes `tax_id`, `name`, `person_type` ni fotos (si no, `InvalidRequestError` con `PARAMETER_INVALID` y el campo en `error.param`). Tiene que ser una verificación `document` de tu cuenta en estado `verified`, con un CUIL válido (si no lo tiene, creá el cliente con las fotos), que no sea de la persona titular de tu cuenta y que no hayas usado para otro cliente (si no, `CUSTOMER_ALREADY_EXISTS`). Respondemos `201` con `status` en `"active"` (con su CVU y su alias) o `"failed"`, o `202` con `"pending"` mientras terminamos de crear el CVU (o con `"verifying"`, si lo tenemos que revisar).
- **Con las fotos:** si lo verificaste vos (con tu propio KYC o con otro proveedor), una persona humana lleva `tax_id`, `name`, `person_type="F"` y las URLs `https://` del frente y del dorso del DNI y de la selfie (`document_front_url`, `document_back_url` y `selfie_url`: JPEG o PNG derechas, de hasta 5 MB). Tu app toma el DNI y la selfie de tu cliente, con tu marca; nosotros las bajamos, leemos el DNI (el sexo sale del frente), lo validamos contra el Registro Nacional de las Personas (RENAPER) y comparamos la cara. Respondemos `202` con `status` en `"verifying"`; si el DNI o el nombre no coinciden con los del registro, queda `"rejected"` (`decline_reason.code` es `document_mismatch` o `name_mismatch`).
- **Una persona jurídica:** `tax_id` (su CUIT), `name` (su razón social) y `person_type="J"`, sin fotos. Validamos su CUIT y su razón social contra el Registro Nacional de Sociedades (si no figura, `TAX_ID_NOT_REGISTERED`; si la razón social no coincide, `CUSTOMER_DATA_MISMATCH` con `error.data["field"] == "name"`) y queda en revisión (`202` con `"verifying"`).

```python
customer = client.psp.customers.create(
    tax_id="27123456781",
    name="María Laura Ejemplo",
    person_type="F",
    document_front_url=fotos.frente,  # URLs https:// que vencen pronto
    document_back_url=fotos.dorso,
    selfie_url=fotos.selfie,
)
print(customer.status)  # verifying
```

Con un `202`, lo que sigue te lo avisamos con `psp.customer.activated`, `psp.customer.failed` o `psp.customer.rejected`, con el motivo en `decline_reason.code`. Decidí con `status`; `customer.last_response.http_status` dice si fue `201` o `202`. `create` tiene una firma por forma (`@overload`), así que mypy y pyright marcan una combinación que la API rechaza, como `identity_verification` con `tax_id`. Antes de mandar, el SDK solo mira lo que nunca puede andar: `identity_verification`, si viene, tiene que ser un `str` (su `id`, no la `IdentityVerification`), y sin ella `tax_id` y `name` son `str` obligatorios; si no, `TypeError` sin mandar nada. Lo demás lo responde la API, con el campo en `error.param`.

| Estado | Qué quiere decir |
|---|---|
| `verifying` | Validamos su identidad o lo estamos revisando. |
| `pending` | Estamos creando su CVU o asignando el alias. |
| `active` | CVU y alias activos: recibe y envía. |
| `blocked` | Bloqueado (`blocked_by` es `"account"` si lo bloqueaste vos y `"raya"` si fuimos nosotros): **sigue recibiendo**, pero no envía ni se recrea. |
| `closed` | CVU dado de baja: conserva su saldo y su historial, y se puede recrear. |
| `failed` | No pudimos crear su CVU (`decline_reason.code` es `bank_rejected` o `psp_disabled`): se puede recrear. |
| `rejected` | No pudimos validarlo o aprobarlo (`decline_reason.code` dice por qué). Es final y libera el CUIL: para volver a intentar, creá el cliente de nuevo. |

**Cambiar su estado.** `block` (desde `pending`, `active`, `closed` o `failed`; no exige Raya PSP aprobado), `unblock` (levanta tu bloqueo: uno de Raya solo lo levantamos nosotros), `close` (da de baja el CVU de un cliente `active`, también con saldo) y `recreate` (le crea un CVU nuevo desde `closed` o `failed`, con el mismo `id`, su saldo y su historial; puede responder `202` con `"pending"`). Van sin body y repetirlas no cambia nada: un cliente que ya está como pediste vuelve igual. Desde un estado que no lo permite, `ConflictError` con `code == "CUSTOMER_STATUS_CONFLICT"` y el estado en `error.data` (`status` y `blocked_by`).

```python
try:
    customer = client.psp.customers.unblock(customer.id)  # o customer.unblock()
except rayacash.ConflictError as error:
    if error.code == "CUSTOMER_STATUS_CONFLICT" and error.data:
        print(f"No se puede: está {error.data['status']} ({error.data['blocked_by']}).")
```

| Método | Endpoint |
|---|---|
| `client.psp.customers.create(*, identity_verification=None, tax_id=None, name=None, person_type=None, document_front_url=None, document_back_url=None, selfie_url=None, external_reference=None, metadata=None, idempotency_key=None, options=None)` | `POST /v1/psp/customers` |
| `client.psp.customers.retrieve(customer_id, *, options=None)` | `GET /v1/psp/customers/:id` |
| `client.psp.customers.list(*, status=None, external_reference=None, created_gte=None, created_lt=None, limit=None, cursor=None, options=None)` | `GET /v1/psp/customers` |
| `client.psp.customers.retrieve_balance(customer_id, *, options=None)` | `GET /v1/psp/customers/:id/balance` |
| `client.psp.customers.block(customer_id, *, idempotency_key=None, options=None)` | `POST /v1/psp/customers/:id/block` |
| `client.psp.customers.unblock(customer_id, *, idempotency_key=None, options=None)` | `POST /v1/psp/customers/:id/unblock` |
| `client.psp.customers.close(customer_id, *, idempotency_key=None, options=None)` | `POST /v1/psp/customers/:id/close` |
| `client.psp.customers.recreate(customer_id, *, idempotency_key=None, options=None)` | `POST /v1/psp/customers/:id/recreate` |
| `client.psp.transfers.create(*, customer, amount, destination, idempotency_key, options=None)` | `POST /v1/psp/transfers` |
| `client.psp.transfers.retrieve(transfer_id, *, options=None)` | `GET /v1/psp/transfers/:id` |
| `client.psp.transfers.list(*, customer=None, direction=None, status=None, created_gte=None, created_lt=None, limit=None, cursor=None, options=None)` | `GET /v1/psp/transfers` |
| `client.psp.balance.retrieve(*, options=None)` | `GET /v1/psp/balance` |

- Cada método tiene su `*_async`. En el estilo global, `rayacash.PspCustomer.create/retrieve/list/retrieve_balance/block/unblock/close/recreate(...)`, `rayacash.PspTransfer.create/retrieve/list(...)` y `rayacash.PspBalance.retrieve()`; `customer.block()`, `unblock()`, `close()` y `recreate()` usan el `RayaClient` del que vino el cliente.
- Sin `idempotency_key`, `create` y las cuatro acciones generan un UUID v4 por llamada, que protege los reintentos de esa llamada; en `psp.transfers.create` es obligatoria.
- Los errores propios: `PSP_NOT_ACTIVATED` (403, `PermissionDeniedError`), `CUSTOMER_NOT_FOUND` (404, `NotFoundError`; en `transfers.create`, con `error.param == "customer"`), `CUSTOMER_ALREADY_EXISTS` (409, `ConflictError`: ya tenés un cliente con ese CUIL o CUIT, o ya usaste esa verificación de Identidad para otro, y `error.data["customer"]` es su `id`), `CUSTOMER_STATUS_CONFLICT` (409, `ConflictError`) y, con `UnprocessableEntityError` (422), `CUSTOMER_INSUFFICIENT_BALANCE`, `CUSTOMER_DATA_MISMATCH` (solo una persona jurídica: su razón social no es la del Registro Nacional de Sociedades y `error.data["field"]` es `name`) y `TAX_ID_NOT_REGISTERED`. Además, `transferable` no tiene en cuenta el límite mensual del cliente: una transferencia a una cuenta fuera de Raya que lo supera responde `LIMIT_EXCEEDED` (422), sin descontar nada (si subís su límite desde el panel, podés reintentar con la misma `idempotency_key`).
- A veces nuestro equipo de cumplimiento necesita documentación sobre un cliente: te avisamos con `psp.document_request.created` (con un `PspDocumentRequest` en `event.data.object`) y un email, y la subís desde Raya PSP, en el dashboard. Cuando lo cerramos, te avisamos con `psp.document_request.closed`.
- **Son datos personales de tus clientes:** el CUIL, el nombre y las fotos del DNI. Mandalos solo con el consentimiento de tu cliente y no los loguees; si mandás fotos, que sus URLs venzan pronto. `PspCustomer` nunca trae las fotos, los demás datos del registro (como su sexo o su nacionalidad) ni el motivo de un bloqueo.

## Facturador

Con el **Facturador** emitís facturas electrónicas de ARCA desde tu sistema: le mandás a la API el DNI de quien te compra y el monto, y nosotros emitimos la factura en ARCA a tu nombre, con tu certificado, y te avisamos cuando tiene su CAE. Es una Factura B si sos Responsable Inscripto (con el IVA del 21 % incluido en el monto) o una Factura C si sos monotributista (sin IVA), siempre a un consumidor final identificado por su DNI. Si en el menú de Negocios del dashboard aparece «Facturador», tu cuenta ya lo tiene. Si no aparece, tu cuenta todavía no lo tiene. Va con tu clave secreta y solo en tu cuenta real: todavía no está disponible en el [sandbox](#sandbox) (con una clave de prueba responde 403 `SANDBOX_NOT_SUPPORTED`). `client.invoices` existe desde la 1.4.0. La referencia completa de la API está en https://raya.cash/api/invoices.

El flujo:

**1. Configuralo en el dashboard.** En [Negocios › Facturador](https://raya.cash/dashboard/invoicing) cargás tu punto de venta, el certificado y la clave privada de ARCA, tu condición frente al IVA (Responsable Inscripto o Monotributo) y el concepto de lo que facturás (productos, servicios o productos y servicios). En unos segundos verificamos con ARCA que todo funcione. El certificado tiene que ser del CUIT o CUIL de tu cuenta: creá uno solo para Raya, asociado al servicio de facturación electrónica (wsfe), y usá un punto de venta de web services que no use ningún otro sistema. El certificado y la clave privada se cargan solo ahí: nunca viajan por la API ni los necesita tu servidor.

**2. Creá la factura** desde tu servidor. Respondemos enseguida (`202`) con la factura en `"pending"` y la emitimos en ARCA en segundo plano. `idempotency_key` es obligatoria, como en `transfers.create`: guardala con la venta antes de llamar y reusala en cada reintento, así nunca se emiten dos facturas por la misma venta.

```python
import rayacash

client = rayacash.RayaClient()  # con tu clave secreta, de RAYA_SECRET_KEY

invoice = client.invoices.create(
    dni="12345678",  # el DNI de quien te compra, como texto
    amount=15000,  # el total, en pesos: en una Factura B, con el IVA incluido
    metadata={"pedido": "1042"},
    idempotency_key=venta.invoice_idempotency_key,  # un UUID v4 guardado con la venta
)
print(invoice.id, invoice.status)  # inv_…, pending
```

El tipo de factura, el punto de venta y el concepto salen de tu configuración: no se mandan. Si el Facturador todavía no puede emitir, `create` responde `PermissionDeniedError` con `code == "FACTURADOR_NOT_READY"` y el motivo en `error.data["reason"]`:

```python
try:
    invoice = client.invoices.create(dni="12345678", amount=15000, idempotency_key=key)
except rayacash.PermissionDeniedError as error:
    if error.code == "FACTURADOR_NOT_READY" and error.data:
        print(f"El Facturador no está listo: {error.data['reason']}")
```

| `error.data["reason"]` | Qué quiere decir |
|---|---|
| `not_configured` | Todavía no lo configuraste. |
| `checking` | Estamos verificando tu configuración con ARCA: suele tardar unos segundos. |
| `action_required` | Hay algo para revisar (por ejemplo, ARCA no autorizó tu certificado o tu punto de venta): mirá qué en Negocios › Facturador. |
| `certificate_expired` | Venció tu certificado: cargá uno nuevo. |
| `disabled` | Lo desactivaste: para volver a emitir, configuralo de nuevo en Negocios › Facturador. |

**3. Esperá el webhook.** `invoice.issued` avisa que ARCA autorizó la factura y le asignó su CAE; si no, llega `invoice.rejected` (ARCA la rechazó) o `invoice.failed` (no pudimos emitirla). `event.data.object` es la `Invoice`. Ver [Webhooks](#webhooks).

```python
import os

event = rayacash.Webhook.construct_event(payload, sig_header, os.environ["RAYA_WEBHOOK_SECRET"])
invoice = event.data.object  # una Invoice, como estaba en ese momento
if event.type == "invoice.issued" and isinstance(invoice, rayacash.Invoice):
    guardar_factura(invoice.metadata["pedido"], invoice.number, invoice.cae)
```

**4. Leé la factura con `retrieve`.** Dala por emitida solo cuando `status` es `"issued"`: recién ahí trae su número y su CAE.

```python
invoice = client.invoices.retrieve("inv_8Tq3Wm6Xz1Kb4Nr7Pd2Lf9Hc")
if invoice.status == "issued":
    print(invoice.point_of_sale, invoice.number)  # 5 1234: el comprobante 00005-00001234
    print(invoice.cae, invoice.cae_expires_on)  # el CAE de 14 dígitos y su vencimiento
    print(invoice.net_amount, invoice.vat_amount)  # 12396.69 2603.31 (en una Factura C, None)
elif invoice.failure_reason is not None:
    print(invoice.failure_reason.code)  # decidí con code, no con message
    for message in invoice.arca_messages:
        print(message.type, message.code, message.message)  # lo que dijo ARCA, tal cual
```

**5. Listá las tuyas**, de la más nueva a la más vieja:

```python
for invoice in client.invoices.list(
    status="issued",  # pending, issued, rejected o failed
    created_gte="2026-11-01T00:00:00-03:00",  # datetime con zona o string ISO 8601
    created_lt="2026-12-01T00:00:00-03:00",
    limit=100,  # de 1 a 100 (por defecto, 20)
).auto_paging_iter():
    print(invoice.id, invoice.number, invoice.amount)
```

La lista no se filtra por DNI (sería un dato personal en la URL): guardá el `id` de cada factura con tu venta.

| Estado | Qué quiere decir |
|---|---|
| `pending` | La estamos emitiendo en ARCA. Casi siempre se resuelve en segundos; si ARCA no responde, puede tardar más: esperá el webhook. |
| `issued` | ARCA la autorizó: tiene `number`, `cae`, `cae_expires_on` e `issued_on` (la fecha del comprobante). Es el único estado que la da por emitida. |
| `rejected` | ARCA la rechazó y no se emitió: `failure_reason.code` es `arca_rejected` y `arca_messages` dice por qué. |
| `failed` | No pudimos emitirla y no quedó registrada en ARCA: `failure_reason.code` dice por qué. |

| `failure_reason.code` | Qué pasó y qué hacer (`failure_reason.message`) |
|---|---|
| `arca_rejected` | ARCA rechazó la factura: arca_messages dice por qué. |
| `facturador_not_ready` | Tu Facturador no estaba listo para emitirla. Revisalo en Negocios › Facturador y creá la factura de nuevo. |
| `not_issued` | No pudimos emitirla y no quedó registrada en ARCA. Creala de nuevo. |
| `numbering_conflict` | Otro sistema emitió comprobantes con el mismo punto de venta. Usá un punto de venta solo para Raya y creá la factura de nuevo. |
| `account_unavailable` | Tu cuenta no puede emitir facturas en este momento. Escribinos a soporte@raya.cash. |

- `issued`, `rejected` y `failed` son finales. Para volver a intentar una factura `rejected` o `failed`, creala de nuevo con otra `idempotency_key`: con la misma te devolvemos la misma factura.
- `arca_messages` trae los errores y las observaciones de ARCA tal como los devolvió (`type` es `"error"` u `"observation"`), también en una factura `issued` que ARCA autorizó con observaciones. `[]` si no hay.
- En una Factura B, `net_amount` es `amount` sin el IVA, redondeado al centavo, y `vat_amount` es la diferencia: `net_amount + vat_amount == amount`. Para sumarlos con exactitud, convertilos a `Decimal` (ver [Montos](#montos)). En una Factura C, `net_amount` es igual a `amount` y `vat_amount` es `None`.

| Método | Endpoint |
|---|---|
| `client.invoices.create(*, dni, amount, metadata=None, idempotency_key, options=None)` | `POST /v1/invoices` |
| `client.invoices.retrieve(invoice_id, *, options=None)` | `GET /v1/invoices/:id` |
| `client.invoices.list(*, status=None, created_gte=None, created_lt=None, limit=None, cursor=None, options=None)` | `GET /v1/invoices` |

- Cada método tiene su `*_async`. En el estilo global, `rayacash.Invoice.create/retrieve/list(...)`.
- Sin `idempotency_key`, `create` da `TypeError` sin mandar nada. Antes de mandar, el SDK solo mira lo que nunca puede andar: `dni` tiene que ser un `str` (el DNI como texto, no un número) y `metadata`, un dict; `amount` acepta lo mismo que en los pagos. Los dígitos los valida la API: le saca al DNI los puntos, los espacios, los guiones y los ceros de adelante, y si no quedan de 6 a 8 dígitos responde `InvalidRequestError` con `PARAMETER_INVALID` y `error.param == "dni"`. En una Factura B, `amount` es de al menos `0.03` (con `0.01` o `0.02` el IVA da cero): con menos, `InvalidRequestError` con `PARAMETER_INVALID`, `error.param == "amount"` y el mensaje «amount tiene que ser de al menos 0.03 en una Factura B: con menos, el IVA del 21 % da cero y ARCA la rechaza.»
- Los errores propios: `FACTURADOR_NOT_READY` (403, `PermissionDeniedError`, con el motivo en `error.data["reason"]`) e `INVOICE_NOT_FOUND` (404, `NotFoundError`). Si tenés demasiadas facturas sin emitir todavía, `create` responde `RateLimitError` con `error.retry_after`: el SDK no se queda esperando; reintentá más tarde con la misma `idempotency_key`.
- **El DNI de quien te compra es un dato personal:** mandalo solo para facturarle y no lo loguees (`print(invoice)` lo muestra).

## Errores

Todos los errores heredan de `rayacash.RayaError`. **Decidí con `error.code`** (estable), nunca con `error.message` (texto en castellano para personas, puede cambiar). Si llega un código que el SDK no conoce, la clase sale del código HTTP.

| Clase | HTTP | Códigos | Qué hacer |
|---|---|---|---|
| `InvalidRequestError` | 400, 405, 413 y los demás `4xx` | `PARAMETER_MISSING`, `PARAMETER_INVALID`, `PARAMETER_UNKNOWN`, `INVALID_JSON`, `OAUTH_GRANT_INVALID`… | Corregí la request: `error.param` dice qué parámetro falló. `OAUTH_GRANT_INVALID`: el `code` ya se usó, venció o la `redirect_uri` no coincide. |
| `NotFoundError` (subclase de la anterior) | 404 | `PAYMENT_NOT_FOUND`, `TRANSFER_NOT_FOUND`, `ORDER_NOT_FOUND`, `USER_NOT_FOUND`, `NOT_FOUND`, `PAYOUT_NOT_FOUND`, `VERIFICATION_NOT_FOUND`, `CUSTOMER_NOT_FOUND`, `INVOICE_NOT_FOUND`, `MERCHANT_NOT_FOUND`, `DEDICATED_ACCOUNT_NOT_FOUND`, `PRODUCT_NOT_FOUND`, `PAYMENT_LINK_NOT_FOUND` | No existe, no es de tu cuenta o no es de una cuenta conectada a tu app. |
| `AuthenticationError` | 401 | `API_KEY_MISSING`, `API_KEY_INVALID`, `API_KEY_EXPIRED`, `ACCESS_TOKEN_INVALID`, `ACCESS_TOKEN_REVOKED`, `OAUTH_CLIENT_INVALID`… | Revisá la clave secreta o el `access_token`. `ACCESS_TOKEN_REVOKED`: la cuenta desconectó tu app. |
| `PermissionDeniedError` | 403 | `API_KEY_ACCOUNT_LOCKED`, `API_NOT_ENABLED`, `MERCHANT_NOT_CONFIGURED`, `TRANSFERS_BLOCKED`, `CONNECTED_ACCOUNT_LOCKED`, `CONNECTED_ACCOUNT_NOT_CONFIGURED`, `APP_DISABLED`, `PAYOUT_ORIGIN_UNAVAILABLE`, `SANDBOX_NOT_SUPPORTED`, `SANDBOX_ONLY`, `IDENTITY_NOT_ACTIVATED`, `PSP_NOT_ACTIVATED`, `FACTURADOR_NOT_READY`, `API_KEY_IP_NOT_ALLOWED`, `API_KEY_DESTINATION_NOT_ALLOWED`, `ACCOUNT_DESTINATION_NOT_ALLOWED`, `PAYOUTS_NOT_ACTIVATED`, `TRANSFERS_NOT_ENABLED`, `BUSINESS_NAME_REQUIRED`, `CONNECTED_ACCOUNT_NAME_REQUIRED` | La cuenta (o la cuenta conectada, o tu app) no puede hacer esto todavía. `PAYOUT_ORIGIN_UNAVAILABLE`: configurá el descriptor del comercio. `SANDBOX_NOT_SUPPORTED`: ese endpoint todavía no está disponible en el sandbox (usaste una clave de prueba, por ejemplo en Identidad). `SANDBOX_ONLY`: `client.test_helpers` solo funciona en un sandbox, con su clave de prueba. `IDENTITY_NOT_ACTIVATED`: activá Identidad desde el dashboard antes de crear verificaciones. `PSP_NOT_ACTIVATED`: activá Raya PSP desde el dashboard antes de crear clientes o transferir en su nombre. Si no lo aprobamos, escribinos a soporte@raya.cash. `FACTURADOR_NOT_READY`: el Facturador todavía no puede emitir facturas; `error.data["reason"]` dice por qué (revisalo en Negocios › Facturador). `API_KEY_IP_NOT_ALLOWED`: tu clave es [restringida](#seguridad) por IP y la request salió de una IP que no está permitida (la que vimos, en `error.data["ip"]`; `error.data` es `None` si no pudimos determinarla): sumala rotando la clave en Developers › API Keys. `API_KEY_DESTINATION_NOT_ALLOWED`: tu clave solo puede transferir a cuentas del mismo titular (no se descontó nada). `ACCOUNT_DESTINATION_NOT_ALLOWED`: tu cuenta solo puede transferir a cuentas del mismo titular, con cualquier clave (rotarla no lo cambia; no se descontó nada). Si necesitás cambiarlo, escribinos a soporte@raya.cash. `PAYOUTS_NOT_ACTIVATED`: activá los payouts desde Negocios › Connect › Transferencias antes de crearlos (no se descontó nada); si no aprobamos tu solicitud, escribinos a soporte@raya.cash. `TRANSFERS_NOT_ENABLED`: escribinos a soporte@raya.cash para habilitar las transferencias por API en tu cuenta, que vienen deshabilitadas (no se descontó nada). `BUSINESS_NAME_REQUIRED`: tu negocio todavía no tiene un nombre comercial aprobado; pedilo en Configuración › Negocio y, cuando lo aprobemos, reintentá con la misma `idempotency_key` (no se creó nada). `CONNECTED_ACCOUNT_NAME_REQUIRED`: lo mismo, pero de la cuenta conectada a la que le querés cobrar; lo pide ella, desde su cuenta de Raya. |
| `IdempotencyError` | 409 | `IDEMPOTENCY_KEY_REUSED`, `IDEMPOTENCY_KEY_IN_USE` | Una clave por operación; si está en uso, reintentá más tarde con la misma. |
| `ConflictError` | 409 | `PAYMENT_NOT_REFUNDABLE`, `PAYMENT_NOT_PENDING`, `VERIFICATION_NOT_CANCELABLE`, `CUSTOMER_ALREADY_EXISTS`, `CUSTOMER_STATUS_CONFLICT`, `MERCHANT_STATUS_CONFLICT`, `PRODUCT_ARCHIVED` | Mirá `error.data["status"]` (el estado actual) y, en un reembolso, `error.data.get("reason")`. `PAYMENT_NOT_PENDING`: el pago de prueba que querés simular ya no está pendiente. `CUSTOMER_ALREADY_EXISTS`: ya tenés ese cliente de Raya PSP, o ya usaste esa verificación de Identidad para otro (`error.data["customer"]`). `CUSTOMER_STATUS_CONFLICT`: su estado no permite la operación (también `error.data["blocked_by"]`). `MERCHANT_STATUS_CONFLICT`: el merchant está `inactive` (también `error.data["deactivated_by"]`: `"raya"` si lo desactivamos nosotros). `PRODUCT_ARCHIVED`: ese producto está archivado y no se puede poner en un link nuevo (`error.data["field"]` dice cuál, como `"items[0].product"`): volvé a activarlo o usá otro. |
| `UnprocessableEntityError` | 422 | `INSUFFICIENT_BALANCE`, `LIMIT_EXCEEDED`, `DESTINATION_NOT_FOUND`, `DESTINATION_INACTIVE`, `DESTINATION_NOT_SUPPORTED`, `REFUND_FAILED`, `CUSTOMER_INSUFFICIENT_BALANCE`, `CUSTOMER_DATA_MISMATCH`, `TAX_ID_NOT_REGISTERED`, `DESCRIPTOR_REJECTED`, `ALIAS_UNAVAILABLE` | No se arregla reintentando: mostráselo a la persona. `LIMIT_EXCEEDED`: en una transferencia, supera tu límite mensual; en los productos y los links de pago, llegaste a un máximo y `error.data["limit"]` dice a cuál (`"payment_links"`, `"products"` o `"product_images"`). `CUSTOMER_DATA_MISMATCH`: la razón social de una persona jurídica no coincide con la del Registro Nacional de Sociedades (`error.data["field"]` es `"name"`). `DESCRIPTOR_REJECTED`: no aceptamos el descriptor del merchant (`error.data["field"]` es `"descriptor"`): probá con otro. `ALIAS_UNAVAILABLE`: el alias que pediste para una cuenta dedicada no está disponible (`error.data["field"]` es `"alias"`): probá con otro. |
| `RateLimitError` | 429 | `RATE_LIMITED` | Esperá `error.retry_after` segundos. En Identidad, si llegaste a un tope de tu cuenta, `error.data["limit"]` es `"open"` o `"daily"`; en las altas de merchants y de cuentas dedicadas, `"daily"`. |
| `APIError` | 5xx y 408 | `INTERNAL_ERROR`, `BANK_UNAVAILABLE`, `CVU_UNAVAILABLE`, `API_UNAVAILABLE`, `TEMPORARILY_UNAVAILABLE` | Reintentá más tarde, en los POST con la misma `idempotency_key`. |
| `APIConnectionError` | — | `NETWORK_ERROR`, `TIMEOUT` | No llegó respuesta: reintentá con la misma `idempotency_key`. |

Cada error trae `code`, `message`, `data`, `http_status`, `request_id`, `idempotency_key`, `retry_after`, `headers` y el body crudo (`http_body`, `json_body`).

```python
try:
    transfer = client.transfers.create(
        amount=25000, destination="proveedor.ejemplo", idempotency_key=key
    )
except rayacash.UnprocessableEntityError as error:
    if error.code == "INSUFFICIENT_BALANCE":
        print("No te alcanza el saldo.")
    else:
        print(error.message)
except rayacash.APIError as error:
    if error.code == "BANK_UNAVAILABLE":
        ...  # no se descontó nada: reintentá más tarde con la misma key
except rayacash.RayaError as error:
    print(f"Falló ({error.code}). Request: {error.request_id}")
```

Un reembolso que la red todavía no confirmó sale como `APIError` con `code == "BANK_UNAVAILABLE"`: el pago sigue `succeeded` y la devolución nunca se manda dos veces. Esperá el webhook `payment.refunded` o reintentá más tarde con la misma clave.

## Webhooks

Te avisamos en tu servidor apenas pasa algo: `payment.succeeded` cuando llega la transferencia de un pago, `transfer.received` cuando te depositan, `connect.order.succeeded` cuando se acredita un pago de tu app, `identity.verification.verified` cuando verificamos la identidad de una persona, `invoice.issued` cuando ARCA emite una factura tuya, `psp.transfer.received` cuando un cliente de Raya PSP recibe una transferencia, etc. **Antes de procesar un evento, verificá la firma**:

```python
import os
from flask import Flask, request
import rayacash

app = Flask(__name__)


@app.post("/webhooks/raya")
def raya_webhook():
    try:
        event = rayacash.Webhook.construct_event(
            request.get_data(),  # el body crudo, sin parsear
            request.headers.get("Raya-Signature"),
            os.environ["RAYA_WEBHOOK_SECRET"],  # whsec_…
        )
    except rayacash.SignatureVerificationError:
        return "Firma inválida", 400

    if already_processed(event.id):  # el mismo evento puede llegar más de una vez
        return "", 200

    if event.type == "payment.succeeded":
        payment = event.data.object
        fulfill_order(payment.external_reference)
    elif event.type == "transfer.received":
        record_deposit(event.data.object)

    return "", 200
```

- **Usá el body crudo, tal como llegó.** Si tu framework ya parseó el JSON, volver a serializarlo cambia el body y la firma no coincide. En Flask, `request.get_data()`; en Django, `request.body`; en FastAPI, `await request.body()`. Hay ejemplos completos en [`examples/`](https://github.com/rayacash/rayacash-python/tree/master/examples).
- Respondé `2xx` en menos de 15 segundos. Si tenés que hacer algo lento, guardá el evento, respondé y procesalo después.
- El mismo evento puede llegar más de una vez y desordenado: guardá los `event.id` que procesaste y, si necesitás el estado actual, consultá el objeto con la API.
- `event.data.object` es el objeto tal como estaba cuando ocurrió el evento:

| Eventos | `event.data.object` |
|---|---|
| `transfer.received`, `transfer.sent`, `transfer.failed` | `Transfer` |
| `payment.created`, `payment.succeeded`, `payment.failed`, `payment.refunded` | `Payment` |
| `dedicated_account.created`, `dedicated_account.closed` | `DedicatedAccount` (una [cuenta dedicada](#cuentas-dedicadas), `active` o `closed`) |
| `dedicated_account.transfer_received`, `dedicated_account.transfer_returned` | `DedicatedAccountTransfer` (la transferencia que aceptamos o la que devolvimos, con `return_reason`) |
| `connect.order.created`, `connect.order.succeeded`, `connect.order.failed`, `connect.order.refunded` | `ConnectOrder` (le llegan al dueño de la app) |
| `identity.verification.verified`, `identity.verification.declined`, `identity.verification.expired`, `identity.verification.canceled` | `IdentityVerification`, siempre con `person` en `None` (pedila con `client.identity.verifications.retrieve`) |
| `invoice.issued`, `invoice.rejected`, `invoice.failed` | `Invoice` (la factura emitida con su CAE, rechazada por ARCA o fallida) |
| `psp.customer.activated`, `psp.customer.updated`, `psp.customer.failed`, `psp.customer.rejected`, `psp.customer.blocked`, `psp.customer.unblocked`, `psp.customer.closed` | `PspCustomer` |
| `psp.transfer.received`, `psp.transfer.sent`, `psp.transfer.failed` | `PspTransfer` (un cliente bloqueado sigue recibiendo: llega como `psp.transfer.received`) |
| `psp.document_request.created`, `psp.document_request.closed` | `PspDocumentRequest` |

- Los `dedicated_account.*` los elegís en Developers › Webhooks, en el grupo «Cuentas dedicadas». Son el registro de lo que aceptamos y devolvemos en tus [cuentas dedicadas](#cuentas-dedicadas) (no hay un listado): deduplicá cada transferencia por `event.data.object.id` (`dat_…`) y los demás eventos por `event.id`.
- Los `invoice.*` los elegís en Developers › Webhooks, en el grupo «Facturador», que aparece cuando tu cuenta tiene el Facturador.
- Los `psp.*` los elegís en Developers › Webhooks, en el grupo «Raya PSP», que aparece cuando tu cuenta tiene Raya PSP aprobado. Puede llegar un `psp.transfer.received` antes que el `psp.customer.activated` de ese cliente.
- «Enviar evento de prueba» (en Developers › Webhooks) manda un `webhook.test`: respondé `2xx` e ignoralo.
- `event.livemode` es `True` en los eventos de tu cuenta real y `False` en los de un [sandbox](#sandbox). Un evento creado antes de que la API sumara este campo (un reintento o un reenvío desde el dashboard) no lo trae, y de antemano no sabés cuál es así: leelo siempre con `event.get("livemode", True)`, porque `event.livemode` levanta `AttributeError` si falta.
- El `Payment` de un pago que creaste a nombre de uno de tus [merchants](#merchants) trae su `id` en `merchant` (si no, `None`). En un evento creado antes de que la API sumara ese campo, el pago no lo trae: leelo con `payment.get("merchant")`.
- El `Payment` de un pago de [monto abierto](#monto-abierto) trae `amount` en `None` hasta que llega la transferencia (por ejemplo, en `payment.created`): en `payment.succeeded`, decidí con `amount_received`.
- El `Payment` de un [link de pago](#links-de-pago) trae en su `metadata` de qué link es: `payment_link` (su `id`), `item` (el del ítem que eligió quien pagó; no viene en uno de monto abierto) y `quantity` (cuántas unidades: un número). Leelo con `payment.metadata.get("payment_link")`, que es `None` en los demás pagos.
- La firma tolera 5 minutos de diferencia con tu reloj (`tolerance=300`). Mientras rotás el secreto llegan dos firmas: alcanza con que coincida una.
- Con `client.construct_event(...)` el evento queda ligado a ese cliente: `event.data.object.refund()` (o `.cancel()`, en una verificación, o `.block()`, en un `PspCustomer`) usa su clave. Para un `ConnectOrder`, el cliente tiene que llevar el `access_token` de la cuenta conectada.

## Sandbox

Un sandbox es una cuenta aparte, solo para probar: con la misma API creás pagos de prueba, simulás que llegó la transferencia, recibís los webhooks y probás Raya Connect con usuarios de prueba, sin mover plata. Si en el menú de tu perfil del dashboard aparece «Crear sandbox» o «Sandboxes», tu cuenta ya lo tiene: creá uno desde ahí (hasta 5) y entrá. Si no aparece, tu cuenta todavía no lo tiene.

**Las claves de prueba.** Cada sandbox nace con las suyas, en Developers › API Keys adentro del sandbox: la secreta (`raya_sk_test_…`), para tu servidor, y la pública (`raya_pk_test_…`), que Raya.js todavía no acepta. La URL de la API es la misma y no hace falta ningún header: el entorno lo decide la clave. `RayaClient`, `rayacash.api_key`, `RAYA_SECRET_KEY` y `options={"api_key": …}` aceptan la clave secreta de prueba y el `access_token` de un usuario de prueba (`raya_at_test_…`) igual que `raya_sk_live_…` y `raya_at_live_…`, y los enmascaran igual (`raya_sk_test_…AbCd`).

```python
import rayacash

client = rayacash.RayaClient()  # RAYA_SECRET_KEY=raya_sk_test_…: la clave secreta del sandbox

payment = client.payments.create(amount=15000, description="Pedido #1042")
print(payment.bank_transfer.cvu, payment.bank_transfer.alias)  # 00000002…, sandbox.no.transferir
print(payment.checkout_url)  # https://raya.cash/sandbox/pay/…, con «Simular transferencia»

# Simulá que llegó la transferencia: sin amount, el monto exacto.
payment = client.test_helpers.payments.simulate_transfer(payment.id)
print(payment.status, payment.amount_received)  # succeeded 15000

# Con amount, lo que se simula recibir: de menos, el pago falla.
other = client.payments.create(amount=15000)
other = client.test_helpers.payments.simulate_transfer(other.id, amount=10000)
print(other.status, other.failure_code)  # failed amount_mismatch
```

- Un pago de prueba es como uno real: los mismos parámetros, la misma idempotencia y el mismo `Payment`. Su CVU empieza con `00000002` y su alias es `sandbox.no.transferir`: no existen y todos tus pagos de prueba muestran los mismos. **Nunca transfieras plata a esos datos.** Vence a los 60 minutos.
- Se simula con `client.test_helpers.payments.simulate_transfer` o con el botón «Simular transferencia» de su `checkout_url`, que cualquiera con el link puede tocar (simula el monto exacto; en un pago de monto abierto, te pide el monto). El pagador es siempre `Pagador de prueba`.
- `amount` simula otro monto: con menos que el del pago queda `failed`, con `failure_code` en `"amount_mismatch"` (en tu cuenta real, además, se devuelve solo); con lo mismo o más queda `succeeded`, con `amount_received` en lo simulado. En un pago de [monto abierto](#monto-abierto), `amount` es obligatorio (sin él, `InvalidRequestError` con `code == "PARAMETER_MISSING"`) y cualquier monto lo deja `succeeded`, con `amount` y `amount_received` en lo simulado.
- No lleva `idempotency_key`. Simular un pago que ya no está `pending` (ya simulado o vencido) da `ConflictError` con `code == "PAYMENT_NOT_PENDING"` y el estado en `error.data["status"]`: si te llega después de un corte de red, el SDK reintentó y la primera simulación ya se aplicó. Un id que no es de este sandbox da `NotFoundError` (`PAYMENT_NOT_FOUND`), y una clave real, `PermissionDeniedError` (`SANDBOX_ONLY`).
- **Saldo y reembolsos.** Lo que se acredita se suma en el momento al saldo de prueba (`client.balance.retrieve()` con la clave del sandbox). `payments.refund` devuelve al instante, sin chequeo de saldo, en los mismos 30 días que en tu cuenta real.
- **Merchants.** `client.payments.merchants` funciona con la clave de prueba igual que en tu cuenta real, pero sin verificar el descriptor: crear un merchant o cambiar su descriptor es al instante y queda `active` (en tu cuenta real puede tardar hasta ~45 s o responder `DESCRIPTOR_REJECTED` o `BANK_UNAVAILABLE`). Un pago de prueba con `merchant` lleva su `id` y usa el mismo CVU y alias de prueba que los demás. Nosotros nunca desactivamos un merchant de un sandbox.
- **Webhooks.** Los destinos se crean en Developers › Webhooks, adentro del sandbox: hasta 3, con 3 intentos por entrega. Llegan los `payment.*` y los `connect.order.*` (además de `webhook.test`), con `event.livemode` en `False`. Creá el destino antes de simular: cada destino recibe solo los eventos que ocurren después de crearlo, así que los de un pago que simulaste antes no le llegan ni se pueden reenviar. Para probar en tu máquina sin publicar una URL, usá rayacash-cli (necesita Node.js 22 o más nuevo): copiá a `RAYA_WEBHOOK_SECRET` el secreto de tu máquina que muestra `npx rayacash-cli listen --print-secret` y abrí la escucha con `npx rayacash-cli listen --forward-to localhost:8000/webhooks/raya` (toma la clave secreta de prueba de la variable `RAYA_SECRET_KEY` de esa terminal, no de tu `.env`, o de `npx rayacash-cli login`): le reenvía a tu servidor los eventos del sandbox que ocurren con la escucha abierta, firmados con ese secreto.
- El sandbox tiene sus propios límites de requests, que comparten todos tus sandboxes, un tope diario de pagos de prueba y otro de altas de merchants: pasados, `RateLimitError` (`RATE_LIMITED`) con `error.retry_after`.

**Raya Connect con usuarios de prueba.** Adentro del sandbox, creá una app en Developers › Apps (su `client_secret` es `raya_cs_test_…`) y, en «Usuarios de prueba», los usuarios que la van a conectar (hasta 20 por sandbox), cada uno con su email y su contraseña. El link de autorización es el de siempre, con el `client_id` de esa app: la pantalla le pide al usuario de prueba su email y su contraseña, y el canje (`client.oauth.token(...)`, con el `client_secret` de prueba) devuelve un `access_token` de prueba (`raya_at_test_…`). Con él, `users.retrieve` (una persona inventada) y `connect.orders` funcionan igual que en tu cuenta real. Para simular el pago de una orden, pasá su `id` con la clave secreta de prueba del sandbox (la dueña de la app), no con el `access_token`: vuelve el `ConnectOrder`, ligado al cliente de esa clave. Para consultarlo o reembolsarlo, usá el cliente del `access_token` (`connected.connect.orders.retrieve(...)` o `connected.connect.orders.refund(...)`): su `refund()` iría con la clave secreta y daría `AuthenticationError` con `code == "ACCESS_TOKEN_INVALID"`.

```python
connected = rayacash.RayaClient(token.access_token)  # raya_at_test_…, el del usuario de prueba
order = connected.connect.orders.create(
    items=[{"title": "Pedido 1042", "quantity": 1, "unit_price": 45000}], fee=500
)

client = rayacash.RayaClient()  # con la clave secreta de prueba del sandbox, dueña de la app
simulated = client.test_helpers.payments.simulate_transfer(order.id)  # vuelve el ConnectOrder
print(simulated.status)  # succeeded: 44500 al saldo de prueba del usuario y 500 al del sandbox
```

| Método | Endpoint |
|---|---|
| `client.test_helpers.payments.simulate_transfer(payment_id, *, amount=None, options=None)` | `POST /v1/test/payments/:id/simulate_transfer` |

- Tiene su `*_async`. En el estilo global, `rayacash.Payment.simulate_transfer(...)`, con `rayacash.api_key` igual a la clave secreta de prueba. `client.test_helpers` existe desde la 1.2.0.
- **Todavía no está disponible en el sandbox:** las transferencias (`client.transfers`), los payouts (`client.connect.payouts`), Identidad (`client.identity`), Raya PSP (`client.psp`), el Facturador (`client.invoices`), los links de pago (`client.products` y `client.payment_links`), las cuentas dedicadas (`client.dedicated_accounts`) y la conciliación (`client.reconciliations`) responden `PermissionDeniedError` con `code == "SANDBOX_NOT_SUPPORTED"`. Tampoco Raya.js con la clave pública de prueba ni la configuración del negocio.
- **Al pasar a producción:** usá tu clave real (`raya_sk_live_…`) con tu negocio configurado (ver [Antes de empezar](#antes-de-empezar)) y sacá las llamadas a `client.test_helpers`, que con una clave real responden `SANDBOX_ONLY`. Los destinos de webhooks y las apps del sandbox no pasan a tu cuenta real: creá los tuyos ahí (en `RAYA_WEBHOOK_SECRET`, el secreto del destino de tu cuenta real). Tus merchants tampoco: crealos de nuevo con la clave real, porque los `mch_…` del sandbox no existen en tu cuenta real (`NotFoundError` con `code == "MERCHANT_NOT_FOUND"`). En tu cuenta real, lo cobrado se suma al saldo cuando se liquida, un pago de menos se devuelve solo y un reembolso puede dar `INSUFFICIENT_BALANCE`.

## Tests de tu integración

Para probar tu código sin llamar a la API, usá un `http_client` falso de httpx: no sale nada a la red.

```python
import httpx
import rayacash


def handler(request: httpx.Request) -> httpx.Response:
    assert request.url.path == "/v1/balance"
    return httpx.Response(200, json={"object": "balance", "available": 1500, "currency": "ARS"})


client = rayacash.RayaClient(
    "raya_sk_live_test",
    http_client=httpx.Client(transport=httpx.MockTransport(handler)),
)
assert client.balance.retrieve().available == 1500
```

Para probar tu endpoint de webhooks, firmá el body con `rayacash.WebhookSignature.generate_header(body, secret)` y mandalo en el header `Raya-Signature`.

El `http_client` falso prueba tu código sin red. Para probar contra la API de verdad sin mover plata (crear pagos, simular la transferencia, recibir los webhooks o recorrer el flujo de una app de Raya Connect), usá un [sandbox](#sandbox), si tu cuenta ya lo tiene.

## Configuración avanzada

```python
import httpx
import rayacash

client = rayacash.RayaClient(
    api_key="raya_sk_live_…",
    api_base="https://api.raya.cash",  # https:// (o http://localhost para desarrollo)
    timeout=65,  # segundos por intento, o un httpx.Timeout
    max_network_retries=2,
    http_client=httpx.Client(proxy="http://proxy.interno:3128"),  # el tuyo: no lo cerramos
    async_http_client=httpx.AsyncClient(proxy="http://proxy.interno:3128"),
    app_info={"name": "mi-plugin", "version": "1.2.0", "url": "https://plugin.example"},
)
```

- **Proxies y certificados:** pasá tus propios `httpx.Client` / `httpx.AsyncClient`. httpx también respeta `HTTPS_PROXY`.
- **`app_info`:** identifica tu plugin en el `User-Agent` (`rayacash-python/1.8.0 … mi-plugin/1.2.0`), que ves en [Developers › Logs](https://raya.cash/dashboard/developers/logs). En el estilo global: `rayacash.set_app_info("mi-plugin", version="1.2.0")`.
- **Logging:** el SDK usa el logger `rayacash`. Con `RAYA_LOG=info` (o `rayacash.log = "info"`) ves cada request, su status, su `request_id` y los reintentos en stderr; con `debug`, también la query y la idempotency key. Vale para todo el proceso, también para cada `RayaClient`. Nunca logueamos la clave ni los bodies.
- **Cerrar:** `client.close()` / `await client.aclose()`, o usá `with` / `async with`.
- **Endpoints nuevos:** si la API suma un endpoint antes que el SDK, usá `client.raw_request("get", "/v1/…", params=…)`, `client.raw_request("post", "/v1/…", body=…)` o `client.raw_request("delete", "/v1/…")`: tiene la misma autenticación, reintentos y errores. La query va en `params`, nunca en la ruta, y `body` e `idempotency_key`, solo en un POST.
- **Estilo global:** `rayacash.api_base`, `rayacash.timeout`, `rayacash.max_network_retries`, `rayacash.http_client` y `rayacash.async_http_client`.

## Seguridad

- **La clave secreta va solo en tu servidor**, leída de una variable de entorno. Nunca en el navegador, en una app mobile ni en el repositorio. Lo mismo vale para el `client_secret` de tu app y para los `access_token` de las cuentas conectadas. Para cobrar desde el navegador está [Raya.js](https://raya.cash/raya-js), con la clave pública.
- El SDK rechaza la clave pública (`raya_pk_…`) sin mandar nada, nunca muestra completa la clave ni un `access_token` (`repr(client)` y `str(token)` los enmascaran) y nunca sigue redirects.
- **`person` y las imágenes de Identidad son datos personales.** No los loguees (`print(verification)` muestra `person`), guardá solo lo que necesitás y bajá las imágenes desde tu servidor. Los eventos nunca traen `person`, e Identity.js, en el navegador, no usa ninguna clave: solo el `id` de la verificación.
- **El CUIL, el nombre y las fotos del DNI de tus clientes de Raya PSP también son datos personales.** Mandalos solo con su consentimiento, no los loguees y, si mandás fotos, que sus URLs venzan pronto.
- **El DNI de quien te compra también es un dato personal:** mandalo solo para facturarle y no lo loguees. El certificado y la clave privada de ARCA del Facturador los cargás solo en Negocios › Facturador: nunca van en tu código, en tu repositorio ni en una request a la API.
- **El CUIL o CUIT de tus merchants también puede ser un dato personal** (el de una persona): mandalo solo para darlos de alta y no lo loguees (`print(merchant)` lo muestra).
- **Los datos de quien le transfiere a una de tus cuentas dedicadas también son datos personales:** el `payer` de los eventos `dedicated_account.transfer_*` (su nombre, su CUIL o CUIT y su cuenta). No los loguees (`print(transfer)` los muestra).
- **El nombre de quien te transfirió también es un dato personal:** el `transfer.payer_name` de una [conciliación](#conciliación), y los datos de quien pagó o transfirió en su `listed`. No los loguees (`print(reconciliation)` los muestra).
- Si la clave se filtró, rotala en Developers › API Keys con vencimiento «Ahora»: la anterior deja de funcionar al instante.
- Podés **restringir** la clave secreta, al crearla o al rotarla en Developers › API Keys: que solo funcione desde las IPs de tus servidores (IPv4 e IPv6, sueltas o en rangos; si tu servidor tiene IPv6, cargá también esa) y que solo transfiera a cuentas del mismo titular. Desde otra IP, cualquier llamada da `PermissionDeniedError` con `code == "API_KEY_IP_NOT_ALLOWED"` (la IP que vimos, en `error.data["ip"]`; `error.data` es `None` si no pudimos determinarla); una transferencia o un payout a otro titular, `PermissionDeniedError` con `code == "API_KEY_DESTINATION_NOT_ALLOWED"`. Aparte de la clave, Raya puede configurar tu cuenta para que solo transfiera a cuentas del mismo titular: ahí una transferencia o un payout a otro titular da `PermissionDeniedError` con `code == "ACCOUNT_DESTINATION_NOT_ALLOWED"`, con cualquier clave (rotarla no lo cambia). Las claves de prueba nunca son restringidas. No cargues la IP de una VPN ni de un servicio que la comparte con otros usuarios (por ejemplo, WARP o Zero Trust de Cloudflare sin una IP de salida dedicada): si la clave se filtra, cualquiera que salga por esa IP podría usarla. Ver [Claves restringidas](https://raya.cash/api/authentication/restricted-keys).
- Las requests que hacés con la clave secreta quedan 30 días en [Developers › Logs](https://raya.cash/dashboard/developers/logs).

## Versionado y compatibilidad

- [Semver](https://semver.org/lang/es/): los cambios incompatibles solo llegan en una versión mayor (`2.0.0`). Las menores (`1.1.0`) suman cosas sin romper nada y las de parche (`1.0.1`) corrigen errores. Todo queda anotado en el [CHANGELOG](https://github.com/rayacash/rayacash-python/blob/master/CHANGELOG.md).
- La API puede sumar campos, valores de enums, eventos, códigos de error y endpoints. El SDK los deja pasar: tu código tiene que ignorar lo que no conoce.
- Python 3.9 a 3.14. Viene con tipos (`py.typed`): mypy y pyright conocen cada objeto y sus campos.

## Desarrollo

```bash
uv sync                 # entorno con las dependencias de desarrollo
uv run pytest           # tests (nunca llaman a la API: usan httpx.MockTransport)
uv run ruff check . && uv run ruff format --check .
uv run mypy && uv run pyright
uv build                # wheel y sdist en dist/
```

Para publicar una versión: actualizá `src/rayacash/_version.py` y el CHANGELOG, y creá un release `vX.Y.Z` en GitHub. El workflow `release.yml` corre los tests y publica en PyPI con Trusted Publishing.

---

Referencia de la API: https://raya.cash/api · Soporte: soporte@raya.cash

Raya Cash S.A

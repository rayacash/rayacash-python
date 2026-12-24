"""Webhooks con FastAPI: ``await request.body()`` da el body crudo.

pip install fastapi uvicorn rayacash
RAYA_WEBHOOK_SECRET=whsec_… uvicorn examples.webhook_fastapi:app
"""

import os

from fastapi import FastAPI, HTTPException, Request, Response

import rayacash

app = FastAPI()
client = rayacash.RayaClient()  # para consultar o reembolsar desde el webhook
processed_events: set[str] = set()  # en producción, tu base de datos


@app.post("/webhooks/raya")
async def raya_webhook(request: Request) -> Response:
    try:
        event = client.construct_event(
            await request.body(),
            request.headers.get("Raya-Signature"),
            os.environ["RAYA_WEBHOOK_SECRET"],
        )
    except rayacash.SignatureVerificationError:
        raise HTTPException(status_code=400, detail="Firma inválida") from None

    # El mismo evento puede llegar más de una vez: procesá cada id una sola vez.
    if event.id in processed_events:
        return Response(status_code=200)

    if event.type == "payment.succeeded":
        # Los eventos pueden llegar desordenados: si necesitás el estado actual, consultalo.
        payment = await client.payments.retrieve_async(event.data.object["id"])
        if payment.status == "succeeded":
            # Un pago de un link de pago trae el id del link en metadata y external_reference
            # en None.
            link_id = payment.metadata.get("payment_link")
            if link_id is not None:
                print(f"Pagaron el link {link_id}: entregá su pedido.")
            else:
                print(f"Pagaron el pedido {payment.external_reference}: entregalo.")
    # Al final: si la consulta falla, respondés 500 y te lo volvemos a mandar.
    processed_events.add(event.id)
    return Response(status_code=200)

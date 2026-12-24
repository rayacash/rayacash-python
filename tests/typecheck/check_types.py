"""Chequeo estático de la superficie pública: lo corren mypy y pyright, nunca pytest.

Si un tipo de retorno cambia sin querer, ``assert_type`` falla en el type checker.
"""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Optional, Union
from unittest import mock

from typing_extensions import Literal, assert_type

import rayacash
from rayacash._dedicated_account_service import DedicatedAccountService
from rayacash._identity_verification_service import IdentityService, IdentityVerificationService
from rayacash._invoice_service import InvoiceService
from rayacash._merchant_service import MerchantService
from rayacash._payment_link_service import PaymentLinkService
from rayacash._payment_service import PaymentService
from rayacash._product_service import ProductService
from rayacash._psp_service import (
    PspBalanceService,
    PspCustomerService,
    PspService,
    PspTransferService,
)
from rayacash._reconciliation_service import ReconciliationService
from rayacash._sandbox_helpers_service import SandboxHelpersService, SandboxPaymentHelpersService


def client_style(client: rayacash.RayaClient) -> None:
    assert_type(client.balance.retrieve(), rayacash.Balance)
    assert_type(client.balance.retrieve().available, float)

    transfer = client.transfers.create(
        amount=Decimal("25000.50"), destination="0000123380736153041182", idempotency_key="k"
    )
    assert_type(transfer, rayacash.Transfer)
    assert_type(transfer.counterparty, rayacash.Transfer.Counterparty)
    assert_type(transfer.counterparty.tax_id, Optional[str])
    assert_type(client.transfers.retrieve("id"), rayacash.Transfer)

    page = client.transfers.list(direction="inbound", limit=100)
    assert_type(page, rayacash.ListObject[rayacash.Transfer])
    assert_type(page.data, list[rayacash.Transfer])
    for item in page.auto_paging_iter():
        assert_type(item, rayacash.Transfer)

    payment = client.payments.create(amount=15000, metadata={"cliente_id": "8812"})
    assert_type(payment, rayacash.Payment)
    assert_type(payment.bank_transfer.alias, Optional[str])
    assert_type(payment.payer, Optional[rayacash.Payment.Payer])
    # El id del merchant (o None). Puede faltar en un evento viejo: por eso la doc dice get().
    assert_type(payment.merchant, Optional[str])
    assert_type(payment.metadata, dict[str, str])
    assert_type(client.payments.create(amount=1, merchant="mch_x"), rayacash.Payment)
    assert_type(client.payments.create(amount=1, merchant=None), rayacash.Payment)
    # Monto abierto (1.6.0): amount es opcional al crear y el de un pago puede ser None (hasta que
    # llega la transferencia de un pago de monto abierto).
    assert_type(payment.amount, Optional[float])
    assert_type(payment.amount_received, Optional[float])
    assert_type(client.payments.create(), rayacash.Payment)
    assert_type(client.payments.create(amount=None, idempotency_key="k"), rayacash.Payment)
    assert_type(client.payments.create(description="Donación"), rayacash.Payment)
    assert_type(client.payments.retrieve("id"), rayacash.Payment)
    assert_type(client.payments.refund("id", idempotency_key="r"), rayacash.Payment)
    assert_type(client.raw_request("get", "/v1/balance"), rayacash.RayaObject)

    event = client.construct_event(b"{}", "t=1,v1=x", "whsec_x")
    assert_type(event, rayacash.Event)
    assert_type(
        event.data.object,
        Union[
            rayacash.Transfer,
            rayacash.Payment,
            rayacash.DedicatedAccount,
            rayacash.DedicatedAccountTransfer,
            rayacash.ConnectOrder,
            rayacash.IdentityVerification,
            rayacash.Invoice,
            rayacash.PspCustomer,
            rayacash.PspTransfer,
            rayacash.PspDocumentRequest,
            rayacash.RayaObject,
        ],
    )


def connected_app_style(client: rayacash.RayaClient) -> None:
    token = client.oauth.token("7650337728110670", "raya_cs_live_x", "c0d3", "https://x/cb")
    assert_type(token, rayacash.OAuthToken)
    assert_type(token.access_token, str)
    assert_type(token.user_id, str)
    assert_type(token.expires_in, Optional[int])

    user = client.users.retrieve("me")
    assert_type(user, rayacash.User)
    assert_type(user.type, rayacash.UserType)
    assert_type(user.identification, Optional[rayacash.User.Identification])
    assert_type(user.address, Optional[rayacash.User.Address])
    assert_type(user.business, Optional[rayacash.User.Business])
    assert_type(user.merchant, Optional[rayacash.User.Merchant])
    if user.business is not None:
        assert_type(user.business.representative, Optional[rayacash.User.Business.Representative])

    order = client.connect.orders.create(
        items=[{"title": "Pedido 1042", "quantity": 1, "unit_price": Decimal("45000")}],
        fee=500,
        back_urls={"success": "https://tienda.example.com/pedidos/1042"},
        auto_return="approved",
    )
    assert_type(order, rayacash.ConnectOrder)
    assert_type(order.object, Literal["connect.order", "checkout"])  # "checkout": legacy (1.1.0)
    assert_type(order.status, rayacash.ConnectOrderStatus)
    assert_type(order.fee, float)
    assert_type(order.back_urls, rayacash.ConnectOrder.BackUrls)
    assert_type(order.back_urls.success, Optional[str])
    assert_type(order.payer, Optional[rayacash.ConnectOrder.Payer])
    item: rayacash.ConnectOrder.Item = order["items"][0]  # order.items es dict.items()
    assert_type(item.unit_price, float)
    assert_type(client.connect.orders.retrieve("id"), rayacash.ConnectOrder)
    assert_type(client.connect.orders.refund("id", idempotency_key="r"), rayacash.ConnectOrder)
    assert_type(order.refund(), rayacash.ConnectOrder)


def connect_payouts_style(client: rayacash.RayaClient) -> None:
    # Con la clave secreta: la plata sale de tu saldo.
    payout = client.connect.payouts.create(
        amount=Decimal("60000.50"), destination="0000123305838495183140", idempotency_key="k"
    )
    assert_type(payout, rayacash.ConnectPayout)
    assert_type(payout.object, Literal["connect.payout"])
    assert_type(payout.status, rayacash.ConnectPayoutStatus)
    assert_type(payout.amount, float)
    assert_type(payout.processing_fee, float)
    assert_type(payout.net_amount, float)
    assert_type(payout.origin, rayacash.ConnectPayout.Origin)
    assert_type(payout.origin.account, str)
    assert_type(payout.origin.alias, Optional[str])
    assert_type(payout.origin.name, str)
    assert_type(payout.counterparty, rayacash.ConnectPayout.Counterparty)
    assert_type(payout.counterparty.tax_id, Optional[str])
    assert_type(payout.reference, Optional[str])
    assert_type(client.connect.payouts.retrieve("id"), rayacash.ConnectPayout)

    page = client.connect.payouts.list(status="completed", limit=100)
    assert_type(page, rayacash.ListObject[rayacash.ConnectPayout])
    assert_type(page.data, list[rayacash.ConnectPayout])
    for item in page.auto_paging_iter():
        assert_type(item, rayacash.ConnectPayout)


async def async_style(client: rayacash.RayaClient) -> None:
    assert_type(await client.balance.retrieve_async(), rayacash.Balance)
    assert_type(await client.payments.refund_async("id"), rayacash.Payment)
    assert_type(await client.payments.create_async(), rayacash.Payment)
    assert_type(await client.payments.create_async(amount=None), rayacash.Payment)
    page = await client.transfers.list_async()
    async for item in page.auto_paging_iter():
        assert_type(item, rayacash.Transfer)
    assert_type(await page.next_page_async(), rayacash.ListObject[rayacash.Transfer])
    assert_type(
        await client.oauth.token_async("id", "secret", "code", "https://x/cb"),
        rayacash.OAuthToken,
    )
    assert_type(await client.users.retrieve_async("me"), rayacash.User)
    assert_type(await client.connect.orders.create_async(items=[]), rayacash.ConnectOrder)
    assert_type(await client.connect.orders.retrieve_async("id"), rayacash.ConnectOrder)
    assert_type(await client.connect.orders.refund_async("id"), rayacash.ConnectOrder)
    assert_type(
        await client.connect.payouts.create_async(amount=1, destination="x", idempotency_key="k"),
        rayacash.ConnectPayout,
    )
    assert_type(await client.connect.payouts.retrieve_async("id"), rayacash.ConnectPayout)
    payouts = await client.connect.payouts.list_async(status="failed")
    assert_type(payouts, rayacash.ListObject[rayacash.ConnectPayout])
    async for payout in payouts.auto_paging_iter():
        assert_type(payout, rayacash.ConnectPayout)


def identity_style(client: rayacash.RayaClient, event: rayacash.Event) -> None:
    # Los servicios tienen nombre, aunque (como los demás) no se exportan desde rayacash.
    assert_type(client.identity, IdentityService)
    assert_type(client.identity.verifications, IdentityVerificationService)

    verification = client.identity.verifications.create(
        type="document",
        external_reference="cliente-8812",
        metadata={"plan": "pro"},
        return_url="https://tienda.example.com/cuenta",
        expires_in=86400,
        idempotency_key="k",
    )
    assert_type(verification, rayacash.IdentityVerification)
    assert_type(verification.object, Literal["identity.verification"])
    assert_type(verification.type, rayacash.IdentityVerificationType)
    assert_type(verification.status, rayacash.IdentityVerificationStatus)
    assert_type(verification.url, str)
    assert_type(verification.metadata, dict[str, str])
    assert_type(verification.reference, Optional[str])
    assert_type(verification.amount, Optional[float])
    assert_type(verification.completed_at, Optional[str])
    assert_type(verification.decline_reason, Optional[rayacash.IdentityVerification.DeclineReason])
    if verification.decline_reason is not None:
        assert_type(verification.decline_reason.code, rayacash.IdentityVerificationDeclineCode)
    checks = verification.checks
    assert_type(checks, rayacash.IdentityVerification.Checks)
    assert_type(checks.document, rayacash.IdentityVerification.DocumentCheck)
    assert_type(checks.document.status, rayacash.IdentityVerificationCheckStatus)
    assert_type(checks.liveness, rayacash.IdentityVerification.LivenessCheck)
    assert_type(checks.liveness.confidence, Optional[float])
    assert_type(checks.face_match, rayacash.IdentityVerification.FaceMatchCheck)
    assert_type(checks.face_match.similarity, Optional[float])
    assert_type(checks.registry, rayacash.IdentityVerification.RegistryCheck)
    assert_type(checks.registry.data_match, Optional[bool])
    assert_type(checks.registry.face_match, Optional[Literal["hit", "accepted", "failed"]])
    assert_type(verification.person, Optional[rayacash.IdentityVerification.Person])
    if verification.person is not None:
        assert_type(verification.person.cuil, Optional[str])
        assert_type(verification.person.address, rayacash.IdentityVerification.Address)
        assert_type(verification.person.address.city, Optional[str])
        document = verification.person.document
        assert_type(document, rayacash.IdentityVerification.IdentityDocument)
        assert_type(document.expiry_date, Optional[str])
        # El ejemplar va con document["copy"] (un valor del dict): document.copy es dict.copy().
        assert_type(document["copy"], Any)
    assert_type(verification.cancel(), rayacash.IdentityVerification)
    assert_type(verification.cancel(idempotency_key="c"), rayacash.IdentityVerification)

    biometric = client.identity.verifications.create(type="biometric", reference="idv_x")
    assert_type(biometric, rayacash.IdentityVerification)
    assert_type(client.identity.verifications.retrieve("id"), rayacash.IdentityVerification)
    assert_type(
        client.identity.verifications.cancel("id", idempotency_key="c"),
        rayacash.IdentityVerification,
    )
    page = client.identity.verifications.list(
        status="verified",
        type="document",
        external_reference="cliente-8812",
        created_gte=datetime(2026, 10, 1, tzinfo=timezone.utc),
        created_lt="2026-11-01T00:00:00-03:00",
        limit=100,
        cursor="c",
    )
    assert_type(page, rayacash.ListObject[rayacash.IdentityVerification])
    assert_type(page.data, list[rayacash.IdentityVerification])
    for item in page.auto_paging_iter():
        assert_type(item, rayacash.IdentityVerification)

    files = client.identity.verifications.files("id")
    assert_type(files, rayacash.IdentityVerificationFiles)
    assert_type(files.object, Literal["identity.verification_files"])
    assert_type(files.front, Optional[rayacash.IdentityVerificationFiles.File])
    if files.selfie is not None:
        assert_type(files.selfie.url, str)
        assert_type(files.selfie.expires_at, str)

    if event.type == "identity.verification.verified" and isinstance(
        event.data.object, rayacash.IdentityVerification
    ):
        assert_type(event.data.object.person, Optional[rayacash.IdentityVerification.Person])
        assert_type(event.data.object.cancel(), rayacash.IdentityVerification)


async def identity_async_style(
    client: rayacash.RayaClient, verification: rayacash.IdentityVerification
) -> None:
    verifications = client.identity.verifications
    assert_type(await verifications.create_async(type="document"), rayacash.IdentityVerification)
    assert_type(await verifications.retrieve_async("id"), rayacash.IdentityVerification)
    assert_type(await verifications.cancel_async("id"), rayacash.IdentityVerification)
    assert_type(await verifications.files_async("id"), rayacash.IdentityVerificationFiles)
    page = await verifications.list_async(status="declined")
    assert_type(page, rayacash.ListObject[rayacash.IdentityVerification])
    async for item in page.auto_paging_iter():
        assert_type(item, rayacash.IdentityVerification)
    assert_type(await page.next_page_async(), rayacash.ListObject[rayacash.IdentityVerification])
    assert_type(await verification.cancel_async(), rayacash.IdentityVerification)
    assert_type(await verification.cancel_async(idempotency_key="c"), rayacash.IdentityVerification)


def global_style() -> None:
    assert_type(rayacash.Balance.retrieve(), rayacash.Balance)
    assert_type(
        rayacash.Transfer.create(amount=1, destination="alias.prueba", idempotency_key="k"),
        rayacash.Transfer,
    )
    assert_type(rayacash.Transfer.list(), rayacash.ListObject[rayacash.Transfer])
    payment = rayacash.Payment.retrieve("id")
    assert_type(payment.refund(), rayacash.Payment)
    assert_type(rayacash.Payment.refund("id"), rayacash.Payment)
    assert_type(rayacash.Payment.create(), rayacash.Payment)
    assert_type(rayacash.Payment.create(amount=None, description="Donación"), rayacash.Payment)
    assert_type(rayacash.OAuth.token("id", "secret", "code", "https://x/cb"), rayacash.OAuthToken)
    assert_type(rayacash.User.retrieve("me"), rayacash.User)
    order = rayacash.ConnectOrder.create(items=[{"title": "x", "quantity": 1, "unit_price": 1}])
    assert_type(order, rayacash.ConnectOrder)
    assert_type(rayacash.ConnectOrder.retrieve("id"), rayacash.ConnectOrder)
    assert_type(order.refund(), rayacash.ConnectOrder)
    assert_type(rayacash.ConnectOrder.refund("id"), rayacash.ConnectOrder)
    payout = rayacash.ConnectPayout.create(amount=1, destination="x", idempotency_key="k")
    assert_type(payout, rayacash.ConnectPayout)
    assert_type(rayacash.ConnectPayout.retrieve("id"), rayacash.ConnectPayout)
    assert_type(
        rayacash.ConnectPayout.list(status="pending"),
        rayacash.ListObject[rayacash.ConnectPayout],
    )


async def global_async_style(payment: rayacash.Payment, order: rayacash.ConnectOrder) -> None:
    assert_type(await payment.refund_async(), rayacash.Payment)
    assert_type(await rayacash.Payment.refund_async("id"), rayacash.Payment)
    assert_type(await rayacash.Payment.create_async(), rayacash.Payment)
    assert_type(await order.refund_async(), rayacash.ConnectOrder)
    assert_type(await rayacash.ConnectOrder.refund_async("id"), rayacash.ConnectOrder)
    assert_type(await rayacash.ConnectOrder.create_async(items=[]), rayacash.ConnectOrder)
    assert_type(await rayacash.ConnectOrder.retrieve_async("id"), rayacash.ConnectOrder)
    assert_type(
        await rayacash.ConnectPayout.create_async(amount=1, destination="x", idempotency_key="k"),
        rayacash.ConnectPayout,
    )
    assert_type(await rayacash.ConnectPayout.retrieve_async("id"), rayacash.ConnectPayout)
    assert_type(
        await rayacash.ConnectPayout.list_async(),
        rayacash.ListObject[rayacash.ConnectPayout],
    )
    assert_type(
        await rayacash.OAuth.token_async("id", "secret", "code", "https://x/cb"),
        rayacash.OAuthToken,
    )
    assert_type(await rayacash.User.retrieve_async("me"), rayacash.User)


def identity_global_style() -> None:
    verification = rayacash.IdentityVerification.create(type="document", metadata={"plan": "pro"})
    assert_type(verification, rayacash.IdentityVerification)
    assert_type(rayacash.IdentityVerification.retrieve("id"), rayacash.IdentityVerification)
    assert_type(
        rayacash.IdentityVerification.list(status="verified", type="biometric"),
        rayacash.ListObject[rayacash.IdentityVerification],
    )
    assert_type(rayacash.IdentityVerification.cancel("id"), rayacash.IdentityVerification)
    assert_type(
        rayacash.IdentityVerification.cancel("id", idempotency_key="c"),
        rayacash.IdentityVerification,
    )
    assert_type(rayacash.IdentityVerification.files("id"), rayacash.IdentityVerificationFiles)
    assert_type(verification.cancel(), rayacash.IdentityVerification)
    assert_type(
        rayacash.IdentityVerification.construct_from({"object": "identity.verification"}),
        rayacash.IdentityVerification,
    )


async def identity_global_async_style() -> None:
    identity = rayacash.IdentityVerification
    assert_type(await identity.create_async(type="document"), rayacash.IdentityVerification)
    assert_type(await identity.retrieve_async("id"), rayacash.IdentityVerification)
    assert_type(await identity.list_async(), rayacash.ListObject[rayacash.IdentityVerification])
    assert_type(await identity.cancel_async("id"), rayacash.IdentityVerification)
    assert_type(await identity.files_async("id"), rayacash.IdentityVerificationFiles)


def psp_style(client: rayacash.RayaClient, event: rayacash.Event) -> None:
    # Los servicios tienen nombre, aunque (como los demás) no se exportan desde rayacash.
    assert_type(client.psp, PspService)
    assert_type(client.psp.customers, PspCustomerService)
    assert_type(client.psp.transfers, PspTransferService)
    assert_type(client.psp.balance, PspBalanceService)

    # Las tres formas de create, una por @overload: con Identidad alcanza la verificación.
    customer = client.psp.customers.create(
        identity_verification="idv_3kT9vQ2mXw7Lp0aBcD4eF6gH",
        external_reference="cliente-8812",
        metadata={"plan": "pro"},
        idempotency_key="k",
    )
    assert_type(customer, rayacash.PspCustomer)
    assert_type(customer.object, Literal["psp.customer"])
    assert_type(customer.status, rayacash.PspCustomerStatus)
    assert_type(customer.person_type, rayacash.PspCustomerPersonType)
    assert_type(customer.tax_id, str)
    assert_type(customer.balance, float)
    assert_type(customer.cvu, Optional[rayacash.PspCustomer.Cvu])
    if customer.cvu is not None:
        assert_type(customer.cvu.account, str)
        assert_type(customer.cvu.alias, Optional[str])
        assert_type(customer.cvu.status, rayacash.PspCvuStatus)
        assert_type(customer.cvu.closed_at, Optional[str])
    assert_type(customer.blocked_by, Optional[rayacash.PspCustomerBlockedBy])
    assert_type(customer.identity_verification, Optional[str])
    assert_type(customer.decline_reason, Optional[rayacash.PspCustomer.DeclineReason])
    if customer.decline_reason is not None:
        assert_type(customer.decline_reason.code, rayacash.PspCustomerDeclineCode)
    assert_type(customer.metadata, dict[str, str])
    assert_type(customer.block(), rayacash.PspCustomer)
    assert_type(customer.unblock(idempotency_key="u"), rayacash.PspCustomer)
    assert_type(customer.close(), rayacash.PspCustomer)
    assert_type(customer.recreate(options={"timeout": 90}), rayacash.PspCustomer)

    with_photos = client.psp.customers.create(
        tax_id="27123456781",
        name="María Laura Ejemplo",
        person_type="F",
        document_front_url="https://x/frente.jpg",
        document_back_url="https://x/dorso.jpg",
        selfie_url="https://x/selfie.jpg",
        external_reference="cliente-8812",
    )
    assert_type(with_photos, rayacash.PspCustomer)
    company = client.psp.customers.create(
        tax_id="30712345672",
        name="Distribuidora Ejemplo S. A.",
        person_type="J",
        metadata={"plan": "pro"},
        idempotency_key="k",
    )
    assert_type(company, rayacash.PspCustomer)
    assert_type(client.psp.customers.retrieve("id"), rayacash.PspCustomer)
    page = client.psp.customers.list(
        status="blocked",
        external_reference="cliente-8812",
        created_gte=datetime(2026, 10, 1, tzinfo=timezone.utc),
        created_lt="2026-11-01T00:00:00-03:00",
        limit=100,
        cursor="c",
    )
    assert_type(page, rayacash.ListObject[rayacash.PspCustomer])
    for item in page.auto_paging_iter():
        assert_type(item, rayacash.PspCustomer)

    balance = client.psp.customers.retrieve_balance("id")
    assert_type(balance, rayacash.PspCustomerBalance)
    assert_type(balance.object, Literal["psp.customer_balance"])
    assert_type(balance.customer, str)
    assert_type(balance.available, float)
    assert_type(balance.transferable, float)
    assert_type(client.psp.customers.block("id"), rayacash.PspCustomer)
    assert_type(client.psp.customers.unblock("id", idempotency_key="u"), rayacash.PspCustomer)
    assert_type(client.psp.customers.close("id"), rayacash.PspCustomer)
    assert_type(client.psp.customers.recreate("id"), rayacash.PspCustomer)

    transfer = client.psp.transfers.create(
        customer="pspc_x",
        amount=Decimal("18350.50"),
        destination="alias.ejemplo",
        idempotency_key="k",
    )
    assert_type(transfer, rayacash.PspTransfer)
    assert_type(transfer.object, Literal["psp.transfer"])
    assert_type(transfer.direction, rayacash.PspTransferDirection)
    assert_type(transfer.status, rayacash.PspTransferStatus)
    assert_type(transfer.fee, float)
    assert_type(transfer.account, str)
    assert_type(transfer.counterparty, rayacash.PspTransfer.Counterparty)
    assert_type(transfer.counterparty.tax_id, Optional[str])
    assert_type(transfer.reference, Optional[str])
    assert_type(client.psp.transfers.retrieve("id"), rayacash.PspTransfer)
    transfers = client.psp.transfers.list(
        customer="pspc_x", direction="outbound", status="failed", limit=10
    )
    assert_type(transfers, rayacash.ListObject[rayacash.PspTransfer])
    assert_type(transfers.data, list[rayacash.PspTransfer])

    totals = client.psp.balance.retrieve()
    assert_type(totals, rayacash.PspBalance)
    assert_type(totals.object, Literal["psp.balance"])
    assert_type(totals.customers_balance, float)

    if event.type == "psp.document_request.created" and isinstance(
        event.data.object, rayacash.PspDocumentRequest
    ):
        request = event.data.object
        assert_type(request.status, rayacash.PspDocumentRequestStatus)
        assert_type(request.submitted_at, Optional[str])
    if event.type == "psp.customer.activated" and isinstance(
        event.data.object, rayacash.PspCustomer
    ):
        assert_type(event.data.object.block(), rayacash.PspCustomer)


async def psp_async_style(client: rayacash.RayaClient, customer: rayacash.PspCustomer) -> None:
    customers = client.psp.customers
    assert_type(await customers.create_async(identity_verification="idv_x"), rayacash.PspCustomer)
    assert_type(
        await customers.create_async(
            tax_id="x",
            name="y",
            person_type="F",
            document_front_url="https://x/frente.jpg",
            document_back_url="https://x/dorso.jpg",
            selfie_url="https://x/selfie.jpg",
        ),
        rayacash.PspCustomer,
    )
    assert_type(
        await customers.create_async(tax_id="x", name="y", person_type="J"), rayacash.PspCustomer
    )
    assert_type(await customers.retrieve_async("id"), rayacash.PspCustomer)
    page = await customers.list_async(status="active")
    assert_type(page, rayacash.ListObject[rayacash.PspCustomer])
    async for item in page.auto_paging_iter():
        assert_type(item, rayacash.PspCustomer)
    assert_type(await customers.retrieve_balance_async("id"), rayacash.PspCustomerBalance)
    assert_type(await customers.block_async("id"), rayacash.PspCustomer)
    assert_type(await customers.unblock_async("id"), rayacash.PspCustomer)
    assert_type(await customers.close_async("id"), rayacash.PspCustomer)
    assert_type(await customers.recreate_async("id", idempotency_key="r"), rayacash.PspCustomer)
    assert_type(await customer.block_async(), rayacash.PspCustomer)
    assert_type(await customer.unblock_async(), rayacash.PspCustomer)
    assert_type(await customer.close_async(idempotency_key="c"), rayacash.PspCustomer)
    assert_type(await customer.recreate_async(), rayacash.PspCustomer)
    transfers = client.psp.transfers
    assert_type(
        await transfers.create_async(customer="c", amount=1, destination="x", idempotency_key="k"),
        rayacash.PspTransfer,
    )
    assert_type(await transfers.retrieve_async("id"), rayacash.PspTransfer)
    assert_type(
        await transfers.list_async(direction="inbound"), rayacash.ListObject[rayacash.PspTransfer]
    )
    assert_type(await client.psp.balance.retrieve_async(), rayacash.PspBalance)


def psp_global_style() -> None:
    customer = rayacash.PspCustomer.create(tax_id="x", name="y", person_type="J")
    assert_type(customer, rayacash.PspCustomer)
    assert_type(
        rayacash.PspCustomer.create(identity_verification="idv_x", metadata={"plan": "pro"}),
        rayacash.PspCustomer,
    )
    assert_type(
        rayacash.PspCustomer.create(
            tax_id="x",
            name="y",
            person_type="F",
            document_front_url="https://x/frente.jpg",
            document_back_url="https://x/dorso.jpg",
            selfie_url="https://x/selfie.jpg",
            idempotency_key="k",
        ),
        rayacash.PspCustomer,
    )
    assert_type(rayacash.PspCustomer.retrieve("id"), rayacash.PspCustomer)
    assert_type(
        rayacash.PspCustomer.list(status="closed"), rayacash.ListObject[rayacash.PspCustomer]
    )
    assert_type(rayacash.PspCustomer.retrieve_balance("id"), rayacash.PspCustomerBalance)
    assert_type(rayacash.PspCustomer.block("id"), rayacash.PspCustomer)
    assert_type(rayacash.PspCustomer.unblock("id", idempotency_key="u"), rayacash.PspCustomer)
    assert_type(rayacash.PspCustomer.close("id"), rayacash.PspCustomer)
    assert_type(rayacash.PspCustomer.recreate("id"), rayacash.PspCustomer)
    assert_type(customer.block(), rayacash.PspCustomer)
    assert_type(
        rayacash.PspTransfer.create(customer="c", amount=1, destination="x", idempotency_key="k"),
        rayacash.PspTransfer,
    )
    assert_type(rayacash.PspTransfer.retrieve("id"), rayacash.PspTransfer)
    assert_type(rayacash.PspTransfer.list(customer="c"), rayacash.ListObject[rayacash.PspTransfer])
    assert_type(rayacash.PspBalance.retrieve(), rayacash.PspBalance)
    assert_type(
        rayacash.PspCustomer.construct_from({"object": "psp.customer"}), rayacash.PspCustomer
    )


async def psp_global_async_style() -> None:
    customer = rayacash.PspCustomer
    assert_type(await customer.create_async(identity_verification="idv_x"), rayacash.PspCustomer)
    assert_type(
        await customer.create_async(
            tax_id="x",
            name="y",
            person_type="F",
            document_front_url="https://x/frente.jpg",
            document_back_url="https://x/dorso.jpg",
            selfie_url="https://x/selfie.jpg",
        ),
        rayacash.PspCustomer,
    )
    assert_type(
        await customer.create_async(tax_id="x", name="y", person_type="J", external_reference="r"),
        rayacash.PspCustomer,
    )
    assert_type(await customer.retrieve_async("id"), rayacash.PspCustomer)
    assert_type(await customer.list_async(), rayacash.ListObject[rayacash.PspCustomer])
    assert_type(await customer.retrieve_balance_async("id"), rayacash.PspCustomerBalance)
    assert_type(await customer.block_async("id"), rayacash.PspCustomer)
    assert_type(await customer.unblock_async("id"), rayacash.PspCustomer)
    assert_type(await customer.close_async("id"), rayacash.PspCustomer)
    assert_type(await customer.recreate_async("id"), rayacash.PspCustomer)
    assert_type(
        await rayacash.PspTransfer.create_async(
            customer="c", amount=1, destination="x", idempotency_key="k"
        ),
        rayacash.PspTransfer,
    )
    assert_type(await rayacash.PspTransfer.retrieve_async("id"), rayacash.PspTransfer)
    assert_type(await rayacash.PspTransfer.list_async(), rayacash.ListObject[rayacash.PspTransfer])
    assert_type(await rayacash.PspBalance.retrieve_async(), rayacash.PspBalance)


async def psp_create_forms_that_do_not_type(client: rayacash.RayaClient) -> None:
    # Lo que la API rechaza no tipa: identity_verification con datos o fotos, una persona humana
    # sin las fotos, una jurídica con fotos, gender (ya no existe) o un id que no es un str. mypy
    # exige que cada ignore haga falta (warn_unused_ignores, de --strict).
    customers = client.psp.customers
    customers.create(identity_verification="idv_x", tax_id="27123456781")  # type: ignore[call-overload]
    customers.create(identity_verification="idv_x", selfie_url="https://x/s.jpg")  # type: ignore[call-overload]
    customers.create(tax_id="27123456781", name="María", person_type="F")  # type: ignore[call-overload]
    customers.create(tax_id="x", name="y", person_type="J", selfie_url="https://x")  # type: ignore[call-overload]
    customers.create(tax_id="x", name="y", person_type="J", gender="F")  # type: ignore[call-overload]
    customers.create(identity_verification=1234)  # type: ignore[call-overload]
    customers.create()  # type: ignore[call-overload]
    await customers.create_async(identity_verification="idv_x", name="y")  # type: ignore[call-overload]
    rayacash.PspCustomer.create(identity_verification="idv_x", person_type="F")  # type: ignore[call-overload]
    await rayacash.PspCustomer.create_async(tax_id="x", name="y")  # type: ignore[call-overload]


def facturador_style(client: rayacash.RayaClient, event: rayacash.Event) -> None:
    # El servicio tiene nombre, aunque (como los demás) no se exporta desde rayacash.
    assert_type(client.invoices, InvoiceService)

    invoice = client.invoices.create(
        dni="12345678",
        amount=Decimal("15000.50"),
        metadata={"pedido": "1042"},
        idempotency_key="k",
    )
    assert_type(invoice, rayacash.Invoice)
    assert_type(invoice.id, str)
    assert_type(invoice.object, Literal["invoice"])
    assert_type(invoice.type, rayacash.InvoiceType)
    assert_type(invoice.type, Literal["B", "C"])
    assert_type(invoice.status, rayacash.InvoiceStatus)
    assert_type(invoice.amount, float)
    assert_type(invoice.net_amount, float)
    assert_type(invoice.vat_amount, Optional[float])
    assert_type(invoice.currency, str)
    assert_type(invoice.dni, str)
    assert_type(invoice.point_of_sale, int)
    assert_type(invoice.number, Optional[int])
    assert_type(invoice.concept, rayacash.InvoiceConcept)
    assert_type(invoice.cae, Optional[str])
    assert_type(invoice.cae_expires_on, Optional[str])
    assert_type(invoice.issued_on, Optional[str])
    assert_type(invoice.failure_reason, Optional[rayacash.Invoice.FailureReason])
    if invoice.failure_reason is not None:
        assert_type(invoice.failure_reason.code, rayacash.InvoiceFailureCode)
        assert_type(invoice.failure_reason.message, str)
    assert_type(invoice.arca_messages, list[rayacash.Invoice.ArcaMessage])
    for message in invoice.arca_messages:
        assert_type(message.type, rayacash.InvoiceArcaMessageType)
        assert_type(message.code, int)
        assert_type(message.message, str)
    assert_type(invoice.metadata, dict[str, str])
    assert_type(invoice.issued_at, Optional[str])
    assert_type(invoice.created_at, str)

    assert_type(
        client.invoices.create(dni="12345678", amount=15000, idempotency_key="k"),
        rayacash.Invoice,
    )
    assert_type(client.invoices.retrieve("inv_x"), rayacash.Invoice)
    assert_type(client.invoices.retrieve("inv_x", options={"timeout": 10}), rayacash.Invoice)
    page = client.invoices.list(
        status="issued",
        created_gte=datetime(2026, 11, 1, tzinfo=timezone.utc),
        created_lt="2026-12-01T00:00:00-03:00",
        limit=100,
        cursor="c",
    )
    assert_type(page, rayacash.ListObject[rayacash.Invoice])
    assert_type(page.data, list[rayacash.Invoice])
    for item in page.auto_paging_iter():
        assert_type(item, rayacash.Invoice)

    if event.type == "invoice.issued" and isinstance(event.data.object, rayacash.Invoice):
        assert_type(event.data.object.cae, Optional[str])
    if event.type in ("invoice.rejected", "invoice.failed"):
        assert_type(event.type, Literal["invoice.rejected", "invoice.failed"])


async def facturador_async_style(client: rayacash.RayaClient) -> None:
    invoices = client.invoices
    assert_type(
        await invoices.create_async(dni="12345678", amount="15000.50", idempotency_key="k"),
        rayacash.Invoice,
    )
    assert_type(await invoices.retrieve_async("inv_x"), rayacash.Invoice)
    page = await invoices.list_async(status="pending")
    assert_type(page, rayacash.ListObject[rayacash.Invoice])
    async for item in page.auto_paging_iter():
        assert_type(item, rayacash.Invoice)
    assert_type(await page.next_page_async(), rayacash.ListObject[rayacash.Invoice])


def facturador_global_style() -> None:
    invoice = rayacash.Invoice.create(
        dni="12345678", amount=15000, metadata={"pedido": "1042"}, idempotency_key="k"
    )
    assert_type(invoice, rayacash.Invoice)
    assert_type(rayacash.Invoice.retrieve("inv_x"), rayacash.Invoice)
    assert_type(
        rayacash.Invoice.list(status="rejected", limit=10), rayacash.ListObject[rayacash.Invoice]
    )
    assert_type(rayacash.Invoice.construct_from({"object": "invoice"}), rayacash.Invoice)


async def facturador_global_async_style() -> None:
    invoice = rayacash.Invoice
    assert_type(
        await invoice.create_async(dni="12345678", amount=1, idempotency_key="k"),
        rayacash.Invoice,
    )
    assert_type(await invoice.retrieve_async("inv_x"), rayacash.Invoice)
    assert_type(await invoice.list_async(), rayacash.ListObject[rayacash.Invoice])


async def facturador_calls_that_do_not_type(client: rayacash.RayaClient) -> None:
    # Lo que nunca puede andar no tipa: sin idempotency_key (es obligatoria), un dni que no es un
    # str, un estado que no existe o un parámetro que configurás en el dashboard. mypy exige que
    # cada ignore haga falta (warn_unused_ignores, de --strict).
    invoices = client.invoices
    invoices.create(dni="12345678", amount=15000)  # type: ignore[call-arg]
    invoices.create(dni=12345678, amount=15000, idempotency_key="k")  # type: ignore[arg-type]
    invoices.create(dni="12345678", amount=15000, idempotency_key="k", type="B")  # type: ignore[call-arg]
    invoices.list(status="voided")  # type: ignore[arg-type]
    invoices.list(dni="12345678")  # type: ignore[call-arg]
    await invoices.create_async(dni="12345678", amount=1)  # type: ignore[call-arg]
    rayacash.Invoice.create(dni="12345678", amount=15000)  # type: ignore[call-arg]


def merchants_style(client: rayacash.RayaClient, payment: rayacash.Payment) -> None:
    # El servicio cuelga de client.payments y tiene nombre, aunque (como los demás) no se exporta.
    assert_type(client.payments, PaymentService)
    assert_type(client.payments.merchants, MerchantService)

    merchant = client.payments.merchants.create(
        name="Panadería Ejemplo",
        descriptor="PANADERIA EJEMPLO",
        tax_id="30715986423",
        idempotency_key="k",
    )
    assert_type(merchant, rayacash.Merchant)
    assert_type(merchant.id, str)
    assert_type(merchant.object, Literal["merchant"])
    assert_type(merchant.name, str)
    assert_type(merchant.descriptor, str)
    assert_type(merchant.tax_id, str)
    assert_type(merchant.status, rayacash.MerchantStatus)
    assert_type(merchant.status, Literal["active", "inactive"])
    assert_type(merchant.deactivated_by, Optional[rayacash.MerchantDeactivatedBy])
    assert_type(merchant.deactivated_by, Optional[Literal["account", "raya"]])
    assert_type(merchant.created_at, str)

    merchants = client.payments.merchants
    assert_type(merchants.create(name="x", descriptor="y", tax_id="z"), rayacash.Merchant)
    assert_type(merchants.retrieve("mch_x"), rayacash.Merchant)
    assert_type(merchants.retrieve("mch_x", options={"timeout": 10}), rayacash.Merchant)
    page = merchants.list(status="active", limit=100, cursor="c")
    assert_type(page, rayacash.ListObject[rayacash.Merchant])
    assert_type(page.data, list[rayacash.Merchant])
    for item in page.auto_paging_iter():
        assert_type(item, rayacash.Merchant)
    assert_type(merchants.list(), rayacash.ListObject[rayacash.Merchant])
    assert_type(merchants.update("mch_x", descriptor="OTRO"), rayacash.Merchant)
    assert_type(merchants.update("mch_x", name="x", idempotency_key="u"), rayacash.Merchant)
    assert_type(merchants.update("mch_x"), rayacash.Merchant)
    assert_type(merchants.deactivate("mch_x"), rayacash.Merchant)
    assert_type(merchants.reactivate("mch_x", idempotency_key="r"), rayacash.Merchant)

    # Desde un merchant, con el RayaClient del que vino. update es el de dict: el de la API es
    # modify.
    assert_type(merchant.modify(name="x"), rayacash.Merchant)
    assert_type(merchant.modify(descriptor="OTRO", idempotency_key="m"), rayacash.Merchant)
    assert_type(merchant.deactivate(), rayacash.Merchant)
    assert_type(merchant.reactivate(idempotency_key="r"), rayacash.Merchant)
    assert_type(merchant.update({"name": "x"}), None)

    # Cobrar a su nombre: merchant es el id, y el Payment lo trae (o None).
    created = client.payments.create(amount=15000, merchant=merchant.id)
    assert_type(created.merchant, Optional[str])
    assert_type(payment.merchant, Optional[str])


async def merchants_async_style(client: rayacash.RayaClient, merchant: rayacash.Merchant) -> None:
    merchants = client.payments.merchants
    assert_type(
        await merchants.create_async(name="x", descriptor="y", tax_id="z", idempotency_key="k"),
        rayacash.Merchant,
    )
    assert_type(await merchants.retrieve_async("mch_x"), rayacash.Merchant)
    page = await merchants.list_async(status="inactive")
    assert_type(page, rayacash.ListObject[rayacash.Merchant])
    async for item in page.auto_paging_iter():
        assert_type(item, rayacash.Merchant)
    assert_type(await page.next_page_async(), rayacash.ListObject[rayacash.Merchant])
    assert_type(await merchants.update_async("mch_x", name="x"), rayacash.Merchant)
    assert_type(await merchants.deactivate_async("mch_x"), rayacash.Merchant)
    assert_type(await merchants.reactivate_async("mch_x"), rayacash.Merchant)
    assert_type(await merchant.modify_async(descriptor="OTRO"), rayacash.Merchant)
    assert_type(await merchant.deactivate_async(idempotency_key="d"), rayacash.Merchant)
    assert_type(await merchant.reactivate_async(), rayacash.Merchant)
    payment = await client.payments.create_async(amount=1, merchant="mch_x")
    assert_type(payment.merchant, Optional[str])


def merchants_global_style() -> None:
    merchant = rayacash.Merchant.create(name="x", descriptor="y", tax_id="z")
    assert_type(merchant, rayacash.Merchant)
    assert_type(rayacash.Merchant.retrieve("mch_x"), rayacash.Merchant)
    assert_type(
        rayacash.Merchant.list(status="active", limit=10), rayacash.ListObject[rayacash.Merchant]
    )
    assert_type(rayacash.Merchant.modify("mch_x", descriptor="OTRO"), rayacash.Merchant)
    assert_type(rayacash.Merchant.modify("mch_x", name="x", idempotency_key="m"), rayacash.Merchant)
    assert_type(rayacash.Merchant.deactivate("mch_x"), rayacash.Merchant)
    assert_type(rayacash.Merchant.reactivate("mch_x", idempotency_key="r"), rayacash.Merchant)
    assert_type(merchant.deactivate(), rayacash.Merchant)
    assert_type(rayacash.Merchant.construct_from({"object": "merchant"}), rayacash.Merchant)
    assert_type(rayacash.Payment.create(amount=1, merchant="mch_x"), rayacash.Payment)


async def merchants_global_async_style() -> None:
    merchant = rayacash.Merchant
    assert_type(
        await merchant.create_async(name="x", descriptor="y", tax_id="z"), rayacash.Merchant
    )
    assert_type(await merchant.retrieve_async("mch_x"), rayacash.Merchant)
    assert_type(await merchant.list_async(), rayacash.ListObject[rayacash.Merchant])
    assert_type(await merchant.modify_async("mch_x", name="x"), rayacash.Merchant)
    assert_type(await merchant.deactivate_async("mch_x"), rayacash.Merchant)
    assert_type(await merchant.reactivate_async("mch_x"), rayacash.Merchant)
    assert_type(await rayacash.Payment.create_async(amount=1, merchant="mch_x"), rayacash.Payment)


async def merchants_calls_that_do_not_type(
    client: rayacash.RayaClient, merchant: rayacash.Merchant
) -> None:
    # Lo que nunca puede andar no tipa: un alta sin sus tres campos o con uno que no es un str, un
    # estado que no existe, lo que no se actualiza (tax_id, status), parámetros en las acciones,
    # el Merchant en vez de su id y el update de dict usado como el de la API. mypy exige que cada
    # ignore haga falta (warn_unused_ignores, de --strict).
    merchants = client.payments.merchants
    merchants.create(name="x", descriptor="y")  # type: ignore[call-arg]
    merchants.create(name="x", descriptor="y", tax_id=30715986423)  # type: ignore[arg-type]
    merchants.create(name="x", descriptor="y", tax_id="z", status="active")  # type: ignore[call-arg]
    merchants.list(status="pending")  # type: ignore[arg-type]
    merchants.list(tax_id="30715986423")  # type: ignore[call-arg]
    merchants.update("mch_x", tax_id="30715986423")  # type: ignore[call-arg]
    merchants.update("mch_x", status="inactive")  # type: ignore[call-arg]
    merchants.deactivate("mch_x", reason="cierre")  # type: ignore[call-arg]
    merchants.retrieve("mch_x", idempotency_key="k")  # type: ignore[call-arg]
    await merchants.create_async(name="x", tax_id="z")  # type: ignore[call-arg]
    client.payments.create(amount=1, merchant=merchant)  # type: ignore[arg-type]
    client.payments.create(amount=1, merchant=1042)  # type: ignore[arg-type]
    rayacash.Merchant.create(name="x", descriptor="y")  # type: ignore[call-arg]
    rayacash.Merchant.modify("mch_x", tax_id="z")  # type: ignore[call-arg]
    merchant.modify("mch_x")  # type: ignore[call-arg]
    rayacash.Merchant.update("mch_x", name="x")  # type: ignore[arg-type]


def products_style(client: rayacash.RayaClient) -> None:
    # Los servicios cuelgan del cliente y tienen nombre, aunque (como los demás) no se exportan.
    assert_type(client.products, ProductService)

    product = client.products.create(
        name="Remera negra",
        unit_price=Decimal("15000.50"),
        description="Algodón peinado, talle único.",
        image_url="https://tienda.example.com/remera-negra.jpg",
        idempotency_key="k",
    )
    assert_type(product, rayacash.Product)
    assert_type(product.id, str)
    assert_type(product.object, Literal["product"])
    assert_type(product.status, rayacash.ProductStatus)
    assert_type(product.status, Literal["active", "archived"])
    assert_type(product.name, str)
    assert_type(product.description, Optional[str])
    assert_type(product.unit_price, float)
    assert_type(product.currency, str)
    assert_type(product.image_url, Optional[str])
    assert_type(product.created_at, str)
    assert_type(product.archived_at, Optional[str])

    products = client.products
    # unit_price acepta los mismos tipos que un monto de Connect.
    assert_type(products.create(name="x", unit_price=15000), rayacash.Product)
    assert_type(products.create(name="x", unit_price=15000.5), rayacash.Product)
    assert_type(products.create(name="x", unit_price="15000.50"), rayacash.Product)
    assert_type(products.create(name="x", unit_price=1, image_url=None), rayacash.Product)
    assert_type(products.retrieve("prod_x"), rayacash.Product)
    assert_type(products.retrieve("prod_x", options={"timeout": 10}), rayacash.Product)
    page = products.list(status="active", limit=100, cursor="c")
    assert_type(page, rayacash.ListObject[rayacash.Product])
    assert_type(page.data, list[rayacash.Product])
    for item in page.auto_paging_iter():
        assert_type(item, rayacash.Product)
    assert_type(products.list(), rayacash.ListObject[rayacash.Product])
    assert_type(products.update("prod_x", unit_price="16500"), rayacash.Product)
    # "" borra la descripción o la imagen.
    assert_type(products.update("prod_x", description="", image_url=""), rayacash.Product)
    assert_type(products.update("prod_x", status="archived", idempotency_key="u"), rayacash.Product)
    assert_type(products.update("prod_x"), rayacash.Product)

    # Desde un producto, con el RayaClient del que vino. update es el de dict: el de la API es
    # modify.
    assert_type(product.modify(unit_price=16500), rayacash.Product)
    assert_type(product.modify(status="active", idempotency_key="m"), rayacash.Product)
    assert_type(product.update({"name": "x"}), None)


def payment_links_style(client: rayacash.RayaClient) -> None:
    assert_type(client.payment_links, PaymentLinkService)

    link = client.payment_links.create(
        items=[
            {"product": "prod_x"},
            {"name": "Pedido 1042", "unit_price": Decimal("48500.50"), "description": "Remeras"},
        ],
        title="Remeras",
        open_amount=False,
        promotion={"buy": 3, "pay": 2, "name": "3x2"},
        recurring=False,
        max_quantity=3,
        max_payments=100,
        collect={"email": True},
        after_payment={"type": "redirect", "url": "https://tienda.example.com/gracias"},
        idempotency_key="k",
    )
    assert_type(link, rayacash.PaymentLink)
    assert_type(link.id, str)
    assert_type(link.object, Literal["payment_link"])
    assert_type(link.status, rayacash.PaymentLinkStatus)
    assert_type(link.status, Literal["active", "inactive"])
    assert_type(link.title, str)
    assert_type(link.checkout_url, str)
    assert_type(link.open_amount, bool)
    assert_type(link.currency, str)
    assert_type(link.promotion, Optional[rayacash.PaymentLink.Promotion])
    if link.promotion is not None:
        assert_type(link.promotion.name, str)
        assert_type(link.promotion.buy, int)
        assert_type(link.promotion.pay, int)
    assert_type(link.recurring, bool)
    assert_type(link.max_quantity, int)
    assert_type(link.max_payments, Optional[int])
    assert_type(link.collect, rayacash.PaymentLink.Collect)
    assert_type(link.collect.email, bool)
    assert_type(link.collect.dni_each, bool)
    assert_type(link.after_payment, rayacash.PaymentLink.AfterPayment)
    assert_type(link.after_payment.type, Literal["message", "redirect"])
    assert_type(link.after_payment.message, Optional[str])
    assert_type(link.after_payment.url, Optional[str])
    assert_type(link.sold_out, bool)
    assert_type(link.paid_count, int)
    assert_type(link.paid_amount, float)
    assert_type(link.created_at, str)
    assert_type(link.deactivated_at, Optional[str])
    item: rayacash.PaymentLink.Item = link["items"][0]  # link.items es dict.items()
    assert_type(item.id, str)
    assert_type(item.product, Optional[str])
    assert_type(item.name, str)
    assert_type(item.description, Optional[str])
    assert_type(item.unit_price, float)
    assert_type(item.image_url, Optional[str])

    payment_links = client.payment_links
    assert_type(payment_links.create(items=[{"product": "prod_x"}]), rayacash.PaymentLink)
    # También una lista que ya tenés armada, con ítems de un solo tipo de valor.
    items = [{"product": "prod_x"}, {"product": "prod_y"}]
    assert_type(payment_links.create(items=items), rayacash.PaymentLink)
    assert_type(payment_links.create(title="Donación", open_amount=True), rayacash.PaymentLink)
    assert_type(payment_links.retrieve("plink_x"), rayacash.PaymentLink)
    page = payment_links.list(status="active", limit=100, cursor="c")
    assert_type(page, rayacash.ListObject[rayacash.PaymentLink])
    assert_type(page.data, list[rayacash.PaymentLink])
    for each in page.auto_paging_iter():
        assert_type(each, rayacash.PaymentLink)
    assert_type(
        payment_links.update(
            "plink_x", title="x", max_quantity=2, collect={"dni": True}, status="active"
        ),
        rayacash.PaymentLink,
    )
    # max_payments: un número, o "" para sacarle el tope.
    assert_type(payment_links.update("plink_x", max_payments=50), rayacash.PaymentLink)
    assert_type(payment_links.update("plink_x", max_payments=""), rayacash.PaymentLink)
    assert_type(payment_links.update("plink_x"), rayacash.PaymentLink)
    assert_type(payment_links.delete("plink_x"), rayacash.PaymentLink)
    assert_type(payment_links.delete("plink_x", options={"timeout": 10}), rayacash.PaymentLink)
    # Los pagos de un link: el Payment de siempre.
    payments = payment_links.list_payments("plink_x", status="succeeded", limit=100, cursor="c")
    assert_type(payments, rayacash.ListObject[rayacash.Payment])
    for payment in payments.auto_paging_iter():
        assert_type(payment, rayacash.Payment)

    # Desde un link, con el RayaClient del que vino. update es el de dict: el de la API es modify.
    assert_type(link.modify(max_payments="", status="active"), rayacash.PaymentLink)
    assert_type(link.modify(title="x", idempotency_key="m"), rayacash.PaymentLink)
    assert_type(link.delete(), rayacash.PaymentLink)
    assert_type(link.list_payments(), rayacash.ListObject[rayacash.Payment])
    assert_type(link.list_payments(status="refunded"), rayacash.ListObject[rayacash.Payment])
    assert_type(link.update({"title": "x"}), None)

    assert_type(client.raw_request("delete", "/v1/payment_links/plink_x"), rayacash.RayaObject)


async def payment_links_async_style(
    client: rayacash.RayaClient, product: rayacash.Product, link: rayacash.PaymentLink
) -> None:
    products = client.products
    assert_type(await products.create_async(name="x", unit_price=1), rayacash.Product)
    assert_type(await products.retrieve_async("prod_x"), rayacash.Product)
    product_page = await products.list_async(status="archived")
    assert_type(product_page, rayacash.ListObject[rayacash.Product])
    async for item in product_page.auto_paging_iter():
        assert_type(item, rayacash.Product)
    assert_type(await products.update_async("prod_x", description=""), rayacash.Product)
    assert_type(await product.modify_async(status="archived"), rayacash.Product)

    payment_links = client.payment_links
    assert_type(
        await payment_links.create_async(items=[{"product": "prod_x"}], idempotency_key="k"),
        rayacash.PaymentLink,
    )
    assert_type(await payment_links.retrieve_async("plink_x"), rayacash.PaymentLink)
    page = await payment_links.list_async(status="inactive")
    assert_type(page, rayacash.ListObject[rayacash.PaymentLink])
    async for each in page.auto_paging_iter():
        assert_type(each, rayacash.PaymentLink)
    assert_type(await page.next_page_async(), rayacash.ListObject[rayacash.PaymentLink])
    assert_type(await payment_links.update_async("plink_x", max_payments=""), rayacash.PaymentLink)
    assert_type(await payment_links.delete_async("plink_x"), rayacash.PaymentLink)
    payments = await payment_links.list_payments_async("plink_x", status="pending")
    assert_type(payments, rayacash.ListObject[rayacash.Payment])
    assert_type(await link.modify_async(status="active"), rayacash.PaymentLink)
    assert_type(await link.delete_async(), rayacash.PaymentLink)
    assert_type(await link.list_payments_async(), rayacash.ListObject[rayacash.Payment])
    assert_type(
        await client.raw_request_async("delete", "/v1/payment_links/plink_x"), rayacash.RayaObject
    )


def payment_links_global_style() -> None:
    product = rayacash.Product.create(name="x", unit_price=15000)
    assert_type(product, rayacash.Product)
    assert_type(rayacash.Product.retrieve("prod_x"), rayacash.Product)
    assert_type(rayacash.Product.list(status="active"), rayacash.ListObject[rayacash.Product])
    assert_type(rayacash.Product.modify("prod_x", unit_price=1), rayacash.Product)
    assert_type(product.modify(description=""), rayacash.Product)
    assert_type(rayacash.Product.construct_from({"object": "product"}), rayacash.Product)

    link = rayacash.PaymentLink.create(items=[{"product": "prod_x"}])
    assert_type(link, rayacash.PaymentLink)
    assert_type(rayacash.PaymentLink.retrieve("plink_x"), rayacash.PaymentLink)
    assert_type(
        rayacash.PaymentLink.list(status="active", limit=10),
        rayacash.ListObject[rayacash.PaymentLink],
    )
    assert_type(
        rayacash.PaymentLink.modify("plink_x", max_payments="", idempotency_key="m"),
        rayacash.PaymentLink,
    )
    assert_type(rayacash.PaymentLink.delete("plink_x"), rayacash.PaymentLink)
    assert_type(
        rayacash.PaymentLink.list_payments("plink_x", limit=10),
        rayacash.ListObject[rayacash.Payment],
    )
    assert_type(link.delete(), rayacash.PaymentLink)
    assert_type(
        rayacash.PaymentLink.construct_from({"object": "payment_link"}), rayacash.PaymentLink
    )


async def payment_links_global_async_style() -> None:
    product = rayacash.Product
    assert_type(await product.create_async(name="x", unit_price="1.5"), rayacash.Product)
    assert_type(await product.retrieve_async("prod_x"), rayacash.Product)
    assert_type(await product.list_async(), rayacash.ListObject[rayacash.Product])
    assert_type(await product.modify_async("prod_x", name="x"), rayacash.Product)
    link = rayacash.PaymentLink
    assert_type(await link.create_async(title="x", open_amount=True), rayacash.PaymentLink)
    assert_type(await link.retrieve_async("plink_x"), rayacash.PaymentLink)
    assert_type(await link.list_async(), rayacash.ListObject[rayacash.PaymentLink])
    assert_type(await link.modify_async("plink_x", title="x"), rayacash.PaymentLink)
    assert_type(await link.delete_async("plink_x"), rayacash.PaymentLink)
    assert_type(await link.list_payments_async("plink_x"), rayacash.ListObject[rayacash.Payment])


async def payment_links_calls_that_do_not_type(
    client: rayacash.RayaClient, product: rayacash.Product, link: rayacash.PaymentLink
) -> None:
    # Lo que nunca puede andar no tipa: un alta sin lo obligatorio o con un monto que no es un
    # monto, un estado que no existe, un max_payments que no es un número ni "", lo que no se
    # actualiza (los ítems, la promoción), una clave en el DELETE, el objeto entero en vez de su id
    # y el update de dict usado como el de la API. mypy exige que cada ignore haga falta
    # (warn_unused_ignores, de --strict).
    products = client.products
    products.create(name="x")  # type: ignore[call-arg]
    products.create(name="x", unit_price=[1])  # type: ignore[arg-type]
    products.create(name="x", unit_price=1, status="active")  # type: ignore[call-arg]
    products.create(name="x", unitPrice=1)  # type: ignore[call-arg]
    products.list(status="inactive")  # type: ignore[arg-type]
    products.update("prod_x", status="inactive")  # type: ignore[arg-type]
    products.update("prod_x", currency="ARS")  # type: ignore[call-arg]
    products.retrieve("prod_x", idempotency_key="k")  # type: ignore[call-arg]
    products.delete("prod_x")  # type: ignore[attr-defined]
    product.modify("prod_x")  # type: ignore[call-arg]
    rayacash.Product.update("prod_x", name="x")  # type: ignore[arg-type]

    payment_links = client.payment_links
    payment_links.create(items={"product": "prod_x"})  # type: ignore[arg-type]
    payment_links.create(items=["prod_x"])  # type: ignore[list-item]
    payment_links.create(collect=["email"])  # type: ignore[arg-type]
    payment_links.create(maxPayments=1)  # type: ignore[call-arg]
    payment_links.create(metadata={"pedido": "1042"})  # type: ignore[call-arg]
    payment_links.list(status="archived")  # type: ignore[arg-type]
    payment_links.update("plink_x", max_payments="100")  # type: ignore[arg-type]
    payment_links.update("plink_x", items=[])  # type: ignore[call-arg]
    payment_links.update("plink_x", promotion={"buy": 2, "pay": 1})  # type: ignore[call-arg]
    payment_links.delete("plink_x", idempotency_key="k")  # type: ignore[call-arg]
    payment_links.delete(link)  # type: ignore[arg-type]
    payment_links.list_payments("plink_x", status="active")  # type: ignore[arg-type]
    link.delete("plink_x")  # type: ignore[call-arg, arg-type]
    link.modify(max_payments="100")  # type: ignore[arg-type]
    rayacash.PaymentLink.delete()  # type: ignore[call-arg]
    rayacash.PaymentLink.update("plink_x", title="x")  # type: ignore[arg-type]
    await payment_links.update_async("plink_x", recurring=True)  # type: ignore[call-arg]


def sandbox_style(client: rayacash.RayaClient, event: rayacash.Event) -> None:
    # Los servicios tienen nombre, aunque (como los demás) no se exportan desde rayacash.
    assert_type(client.test_helpers, SandboxHelpersService)
    assert_type(client.test_helpers.payments, SandboxPaymentHelpersService)
    simulated = client.test_helpers.payments.simulate_transfer("id")
    assert_type(simulated, Union[rayacash.Payment, rayacash.ConnectOrder])
    assert_type(
        client.test_helpers.payments.simulate_transfer("id", amount=Decimal("1000.50")),
        Union[rayacash.Payment, rayacash.ConnectOrder],
    )
    if isinstance(simulated, rayacash.Payment):
        assert_type(simulated.failure_code, Optional[Literal["amount_mismatch"]])
    else:
        assert_type(simulated.net_amount, float)
    assert_type(
        rayacash.Payment.simulate_transfer("id", amount=1000),
        Union[rayacash.Payment, rayacash.ConnectOrder],
    )
    assert_type(event.livemode, bool)


async def sandbox_async_style(client: rayacash.RayaClient) -> None:
    assert_type(
        await client.test_helpers.payments.simulate_transfer_async("id", amount="1000.50"),
        Union[rayacash.Payment, rayacash.ConnectOrder],
    )
    assert_type(
        await rayacash.Payment.simulate_transfer_async("id"),
        Union[rayacash.Payment, rayacash.ConnectOrder],
    )


def code_written_for_1_1_0(client: rayacash.RayaClient, event: rayacash.Event) -> None:
    """Los nombres de la 1.1.0 siguen tipando (alias deprecados hasta la 2.0.0)."""
    checkout: rayacash.Checkout = client.checkout.orders.create(items=[], fee=500)
    assert_type(checkout, rayacash.ConnectOrder)
    status: rayacash.CheckoutStatus = checkout.status
    assert_type(status, rayacash.ConnectOrderStatus)
    item: rayacash.Checkout.Item = checkout["items"][0]
    assert_type(item, rayacash.ConnectOrder.Item)
    assert_type(checkout.payer, Optional[rayacash.Checkout.Payer])
    assert_type(client.checkout.orders.retrieve(checkout_id="id"), rayacash.Checkout)
    assert_type(client.checkout.orders.refund(checkout.id, idempotency_key="r"), rayacash.Checkout)
    assert_type(
        client.connect.orders.refund(checkout_id="id", idempotency_key="r"), rayacash.Checkout
    )
    assert_type(rayacash.Checkout.create(items=[]), rayacash.ConnectOrder)
    assert_type(rayacash.Checkout.retrieve(checkout_id="id"), rayacash.ConnectOrder)
    assert_type(rayacash.Checkout.refund(checkout_id="id"), rayacash.ConnectOrder)
    assert_type(rayacash.Checkout.refund("id"), rayacash.ConnectOrder)
    assert_type(checkout.refund(), rayacash.ConnectOrder)
    if event.type == "checkout.succeeded" and isinstance(event.data.object, rayacash.Checkout):
        assert_type(event.data.object, rayacash.ConnectOrder)
    # En la 1.1.0 era un atributo común: se puede reemplazar (también con un mock) y borrar.
    client.checkout = mock.MagicMock()
    client.checkout = client.connect
    del client.checkout


async def code_written_for_1_1_0_async(client: rayacash.RayaClient) -> None:
    assert_type(await client.checkout.orders.create_async(items=[]), rayacash.Checkout)
    assert_type(
        await client.checkout.orders.retrieve_async(checkout_id="id"), rayacash.ConnectOrder
    )
    assert_type(await client.connect.orders.refund_async(checkout_id="id"), rayacash.ConnectOrder)
    assert_type(await rayacash.Checkout.retrieve_async(checkout_id="id"), rayacash.ConnectOrder)
    assert_type(await rayacash.Checkout.refund_async(checkout_id="id"), rayacash.ConnectOrder)
    assert_type(await rayacash.Checkout.create_async(items=[]), rayacash.ConnectOrder)


def errors(error: rayacash.RayaError) -> None:
    assert_type(error.code, Optional[str])
    assert_type(error.request_id, Optional[str])
    if isinstance(error, rayacash.InvalidRequestError):
        assert_type(error.param, Optional[str])


def dedicated_accounts_style(client: rayacash.RayaClient, event: rayacash.Event) -> None:
    # El servicio cuelga del cliente y tiene nombre, aunque (como los demás) no se exporta.
    assert_type(client.dedicated_accounts, DedicatedAccountService)

    account = client.dedicated_accounts.create(
        alias="cliente.8812",
        amount=Decimal("45000.50"),
        single_use=True,
        description="Cuenta del cliente 8812",
        external_reference="cliente-8812",
        metadata={"cliente_id": "8812"},
        idempotency_key="k",
    )
    assert_type(account, rayacash.DedicatedAccount)
    assert_type(account.cvu, str)
    assert_type(account.object, Literal["dedicated_account"])
    assert_type(account.alias, Optional[str])
    assert_type(account.holder_name, str)
    # status es un string abierto (pueden sumarse valores): un valor nuevo se compara sin errores.
    assert_type(account.status, str)
    if account.status == "suspended":
        pass
    assert_type(account.amount, Optional[float])
    # single_use es un bool, nunca None.
    assert_type(account.single_use, bool)
    assert_type(account.currency, str)
    assert_type(account.description, Optional[str])
    assert_type(account.external_reference, Optional[str])
    assert_type(account.metadata, dict[str, str])
    assert_type(account.created_at, str)
    assert_type(account.expires_at, Optional[str])
    assert_type(account.closed_at, Optional[str])
    # closed_by también es un string abierto: account, raya, single_use y los que se sumen.
    assert_type(account.closed_by, Optional[str])
    if account.closed_by == "single_use":
        pass
    if account.closed_by == "compliance":
        pass

    accounts = client.dedicated_accounts
    assert_type(accounts.create(), rayacash.DedicatedAccount)
    assert_type(accounts.create(amount=45000, alias=None), rayacash.DedicatedAccount)
    assert_type(accounts.create(single_use=False), rayacash.DedicatedAccount)
    assert_type(accounts.create(amount=45000, single_use=None), rayacash.DedicatedAccount)
    assert_type(accounts.retrieve("0000123360268641645335"), rayacash.DedicatedAccount)
    assert_type(accounts.retrieve("cvu", options={"timeout": 10}), rayacash.DedicatedAccount)
    assert_type(accounts.close("cvu"), rayacash.DedicatedAccount)
    assert_type(accounts.close("cvu", idempotency_key="c"), rayacash.DedicatedAccount)

    # Desde una cuenta, con el RayaClient del que vino.
    assert_type(account.close(), rayacash.DedicatedAccount)
    assert_type(account.close(idempotency_key="c"), rayacash.DedicatedAccount)

    # Las transferencias llegan en los eventos (y en el listed de una conciliación).
    obj = event.data.object
    if isinstance(obj, rayacash.DedicatedAccountTransfer):
        assert_type(obj.id, str)
        assert_type(obj.object, Literal["dedicated_account.transfer"])
        assert_type(obj.dedicated_account, str)
        assert_type(obj.status, str)
        assert_type(obj.amount, Optional[float])
        assert_type(obj.payer, Optional[rayacash.DedicatedAccountTransfer.Payer])
        if obj.payer is not None:
            assert_type(obj.payer.name, Optional[str])
            assert_type(obj.payer.tax_id, Optional[str])
            assert_type(obj.payer.account, Optional[str])
        assert_type(obj.reference, Optional[str])
        assert_type(obj.metadata, dict[str, str])
        # return_reason también es un string abierto.
        assert_type(obj.return_reason, Optional[str])
        if obj.return_reason == "nuevo_motivo":
            pass
        assert_type(obj.returned_at, Optional[str])
    if isinstance(obj, rayacash.DedicatedAccount):
        assert_type(obj.close(), rayacash.DedicatedAccount)
    if event.type in ("dedicated_account.transfer_received", "dedicated_account.transfer_returned"):
        assert_type(
            event.type,
            Literal["dedicated_account.transfer_received", "dedicated_account.transfer_returned"],
        )


async def dedicated_accounts_async_style(
    client: rayacash.RayaClient, account: rayacash.DedicatedAccount
) -> None:
    accounts = client.dedicated_accounts
    assert_type(
        await accounts.create_async(amount="45000.50", idempotency_key="k"),
        rayacash.DedicatedAccount,
    )
    assert_type(await accounts.create_async(), rayacash.DedicatedAccount)
    assert_type(await accounts.create_async(single_use=True), rayacash.DedicatedAccount)
    assert_type(await accounts.retrieve_async("cvu"), rayacash.DedicatedAccount)
    assert_type(await accounts.close_async("cvu", idempotency_key="c"), rayacash.DedicatedAccount)
    assert_type(await account.close_async(), rayacash.DedicatedAccount)


def dedicated_accounts_global_style() -> None:
    account = rayacash.DedicatedAccount.create(amount=45000, external_reference="cliente-8812")
    assert_type(account, rayacash.DedicatedAccount)
    assert_type(rayacash.DedicatedAccount.create(), rayacash.DedicatedAccount)
    assert_type(rayacash.DedicatedAccount.create(single_use=True), rayacash.DedicatedAccount)
    assert_type(rayacash.DedicatedAccount.retrieve("cvu"), rayacash.DedicatedAccount)
    assert_type(rayacash.DedicatedAccount.close("cvu"), rayacash.DedicatedAccount)
    assert_type(
        rayacash.DedicatedAccount.close("cvu", idempotency_key="c"), rayacash.DedicatedAccount
    )
    assert_type(account.close(), rayacash.DedicatedAccount)
    assert_type(
        rayacash.DedicatedAccount.construct_from({"object": "dedicated_account"}),
        rayacash.DedicatedAccount,
    )
    assert_type(
        rayacash.DedicatedAccountTransfer.construct_from({"object": "dedicated_account.transfer"}),
        rayacash.DedicatedAccountTransfer,
    )


async def dedicated_accounts_global_async_style() -> None:
    account = rayacash.DedicatedAccount
    assert_type(await account.create_async(alias="cliente.8812"), rayacash.DedicatedAccount)
    assert_type(await account.create_async(single_use=False), rayacash.DedicatedAccount)
    assert_type(await account.retrieve_async("cvu"), rayacash.DedicatedAccount)
    assert_type(await account.close_async("cvu"), rayacash.DedicatedAccount)


async def dedicated_accounts_calls_that_do_not_type(
    client: rayacash.RayaClient, account: rayacash.DedicatedAccount
) -> None:
    # Lo que nunca puede andar no tipa: el CVU como número (perdería los ceros) o la cuenta entera
    # en vez de su CVU, un monto que no es un monto, un single_use que no es un bool (ni el nombre
    # de Node.js), lo que el alta no recibe (el cvu, el estado), una lista (no hay), el cierre con
    # body o con el CVU desde una cuenta, y la idempotency_key en un GET. mypy exige que cada
    # ignore haga falta (warn_unused_ignores, de --strict).
    accounts = client.dedicated_accounts
    accounts.retrieve(123360268641645335)  # type: ignore[arg-type]
    accounts.close(account)  # type: ignore[arg-type]
    accounts.create(amount=[45000])  # type: ignore[arg-type]
    accounts.create(metadata=["cliente_id"])  # type: ignore[arg-type]
    accounts.create(single_use="true")  # type: ignore[arg-type]
    accounts.create(single_use=1)  # type: ignore[arg-type]
    accounts.create(singleUse=True)  # type: ignore[call-arg]
    rayacash.DedicatedAccount.create(single_use="false")  # type: ignore[arg-type]
    accounts.create(cvu="0000123360268641645335")  # type: ignore[call-arg]
    accounts.create(status="active")  # type: ignore[call-arg]
    accounts.list()  # type: ignore[attr-defined]
    accounts.close("cvu", reason="baja")  # type: ignore[call-arg]
    accounts.retrieve("cvu", idempotency_key="k")  # type: ignore[call-arg]
    account.close("cvu")  # type: ignore[call-arg]
    await accounts.create_async(alias=8812)  # type: ignore[arg-type]
    rayacash.DedicatedAccount.close()  # type: ignore[call-arg]
    rayacash.DedicatedAccount.retrieve(123360268641645335)  # type: ignore[arg-type]


def reconciliations_style(client: rayacash.RayaClient) -> None:
    # El servicio cuelga del cliente y tiene nombre, aunque (como los demás) no se exporta.
    assert_type(client.reconciliations, ReconciliationService)

    reconciliation = client.reconciliations.create(coelsa_id="M8R2T5W1Z4C7F0H3K6N9PQ")
    assert_type(reconciliation, rayacash.Reconciliation)
    assert_type(reconciliation.object, Literal["reconciliation"])
    assert_type(reconciliation.coelsa_id, str)
    # status y destination son strings abiertos (pueden sumarse valores): un valor nuevo se
    # compara sin errores.
    assert_type(reconciliation.status, str)
    if reconciliation.status == "un_estado_nuevo":
        pass
    assert_type(reconciliation.destination, Optional[str])
    if reconciliation.destination == "otro_destino":
        pass
    assert_type(reconciliation.dedicated_account, Optional[str])
    # transfer es la clase anidada (lo que informa la red de transferencias), no rayacash.Transfer.
    assert_type(reconciliation.transfer, Optional[rayacash.Reconciliation.Transfer])
    if reconciliation.transfer is not None:
        assert_type(reconciliation.transfer.amount, Optional[float])
        assert_type(reconciliation.transfer.created_at, Optional[str])
        assert_type(reconciliation.transfer.payer_name, Optional[str])
    # listed es el objeto de la API (la Transfer de transfers, no la anidada), o None.
    assert_type(
        reconciliation.listed,
        Optional[Union[rayacash.Payment, rayacash.Transfer, rayacash.DedicatedAccountTransfer]],
    )
    listed = reconciliation.listed
    if isinstance(listed, rayacash.Payment):
        assert_type(listed.payer, Optional[rayacash.Payment.Payer])
        assert_type(listed.refund(), rayacash.Payment)
    elif isinstance(listed, rayacash.Transfer):
        assert_type(listed.counterparty, rayacash.Transfer.Counterparty)
        assert_type(listed.reference, Optional[str])
    elif isinstance(listed, rayacash.DedicatedAccountTransfer):
        assert_type(listed.dedicated_account, str)
        assert_type(listed.payer, Optional[rayacash.DedicatedAccountTransfer.Payer])
    assert_type(reconciliation.returned, Optional[rayacash.Reconciliation.Returned])
    if reconciliation.returned is not None:
        # returned.status y returned.reason también son strings abiertos.
        assert_type(reconciliation.returned.status, str)
        if reconciliation.returned.status == "nuevo_estado":
            pass
        assert_type(reconciliation.returned.reason, Optional[str])
        assert_type(reconciliation.returned.returned_at, Optional[str])

    reconciliations = client.reconciliations
    assert_type(
        reconciliations.create(coelsa_id="x", options={"timeout": 10}), rayacash.Reconciliation
    )
    assert_type(
        reconciliations.create(coelsa_id="x", options={"api_key": "raya_sk_live_x"}),
        rayacash.Reconciliation,
    )


async def reconciliations_async_style(client: rayacash.RayaClient) -> None:
    assert_type(
        await client.reconciliations.create_async(coelsa_id="M8R2T5W1Z4C7F0H3K6N9PQ"),
        rayacash.Reconciliation,
    )
    assert_type(
        await client.reconciliations.create_async(
            coelsa_id="x", options={"max_network_retries": 0}
        ),
        rayacash.Reconciliation,
    )


def reconciliations_global_style() -> None:
    assert_type(rayacash.Reconciliation.create(coelsa_id="x"), rayacash.Reconciliation)
    assert_type(
        rayacash.Reconciliation.create(coelsa_id="x", options={"api_key": "raya_sk_live_x"}),
        rayacash.Reconciliation,
    )
    assert_type(
        rayacash.Reconciliation.construct_from({"object": "reconciliation"}),
        rayacash.Reconciliation,
    )


async def reconciliations_global_async_style() -> None:
    assert_type(await rayacash.Reconciliation.create_async(coelsa_id="x"), rayacash.Reconciliation)


async def reconciliations_calls_that_do_not_type(client: rayacash.RayaClient) -> None:
    # Lo que nunca puede andar no tipa: sin coelsa_id, por posición, algo que no es un str, con
    # idempotency_key (como parámetro o en options), con el nombre de Node.js o el del dashboard, y
    # lo que no existe (consultar por id, listar). mypy exige que cada ignore haga falta
    # (warn_unused_ignores, de --strict).
    reconciliations = client.reconciliations
    reconciliations.create()  # type: ignore[call-arg]
    reconciliations.create("M8R2T5W1Z4C7F0H3K6N9PQ")  # type: ignore[call-arg]
    reconciliations.create(coelsa_id=8812)  # type: ignore[arg-type]
    reconciliations.create(coelsa_id=None)  # type: ignore[arg-type]
    reconciliations.create(coelsa_id="x", idempotency_key="k")  # type: ignore[call-arg]
    reconciliations.create(coelsa_id="x", options={"idempotency_key": "k"})  # type: ignore[arg-type]
    reconciliations.create(coelsaId="x")  # type: ignore[call-arg]
    reconciliations.create(id_coelsa="x")  # type: ignore[call-arg]
    reconciliations.retrieve("x")  # type: ignore[attr-defined]
    reconciliations.list()  # type: ignore[attr-defined]
    await reconciliations.create_async(coelsa_id=8812)  # type: ignore[arg-type]
    rayacash.Reconciliation.create()  # type: ignore[call-arg]
    rayacash.Reconciliation.create(coelsa_id=8812)  # type: ignore[arg-type]
    await rayacash.Reconciliation.create_async(coelsa_id="x", idempotency_key="k")  # type: ignore[call-arg]

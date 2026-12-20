"""Billing service composition with a transactional pharmacy application contract."""

from typing import Annotated

from fastapi import Depends
from tortoise.transactions import in_transaction

from app.modules.billing.repository import BillingRepository
from app.modules.billing.service import BillingService
from app.modules.pharmacy.dependencies import get_pharmacy_service


async def get_billing_service() -> BillingService:
    pharmacy = await get_pharmacy_service()
    return BillingService(BillingRepository(), pharmacy, in_transaction)


BillingServiceDependency = Annotated[BillingService, Depends(get_billing_service)]

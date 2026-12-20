"""Pharmacy service composition."""

from typing import Annotated

from fastapi import Depends
from tortoise.transactions import in_transaction

from app.modules.pharmacy.repository import PharmacyRepository
from app.modules.pharmacy.service import PharmacyService


async def get_pharmacy_service() -> PharmacyService:
    return PharmacyService(PharmacyRepository(), in_transaction)


PharmacyServiceDependency = Annotated[PharmacyService, Depends(get_pharmacy_service)]

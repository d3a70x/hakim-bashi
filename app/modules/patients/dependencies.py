"""Patient service composition."""

from typing import Annotated

from fastapi import Depends
from tortoise.transactions import in_transaction

from app.modules.patients.repository import PatientRepository
from app.modules.patients.service import PatientService


async def get_patient_service() -> PatientService:
    return PatientService(PatientRepository(), in_transaction)


PatientServiceDependency = Annotated[PatientService, Depends(get_patient_service)]

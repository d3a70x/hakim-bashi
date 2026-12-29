"""Patient service composition."""

from typing import Annotated

from fastapi import Depends
from tortoise.transactions import in_transaction

from app.modules.auth.dependencies_provider import AuthServiceDependency
from app.modules.patients.repository import PatientRepository
from app.modules.patients.service import PatientService


async def get_patient_service(auth: AuthServiceDependency) -> PatientService:
    return PatientService(PatientRepository(), auth, in_transaction)


PatientServiceDependency = Annotated[PatientService, Depends(get_patient_service)]

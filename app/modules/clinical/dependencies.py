"""Clinical service composition."""

from typing import Annotated

from fastapi import Depends

from app.modules.clinical.repository import ClinicalRepository
from app.modules.clinical.service import ClinicalService


async def get_clinical_service() -> ClinicalService:
    return ClinicalService(ClinicalRepository())


ClinicalServiceDependency = Annotated[ClinicalService, Depends(get_clinical_service)]

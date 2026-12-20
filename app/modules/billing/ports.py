"""Application contract for transactional prescription dispensing."""

from typing import Protocol

from app.modules.auth.models import UserRecord


class InventoryDispensing(Protocol):
    async def deduct_for_invoice(
        self, invoice_id: int, items: list[tuple[int, int]], actor: UserRecord
    ) -> None: ...

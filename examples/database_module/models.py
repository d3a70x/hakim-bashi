"""Tortoise mapping for the Items table."""

from tortoise import fields
from tortoise.models import Model


class ItemRecord(Model):
    """An item with a database-enforced unique name."""

    id = fields.IntField(primary_key=True)
    name = fields.CharField(max_length=100, unique=True)
    description = fields.CharField(max_length=1000, null=True)

    class Meta(Model.Meta):
        table = "items"


__models__ = (ItemRecord,)

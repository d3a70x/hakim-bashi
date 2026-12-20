"""Public Items request and response models."""

from pydantic import BaseModel, ConfigDict, Field


class ItemWrite(BaseModel):
    """Fields required by create and full replacement."""

    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=1000)


class ItemResponse(BaseModel):
    """Public item representation."""

    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    description: str | None


class ItemPage(BaseModel):
    """A stable page of items with its requested bounds."""

    items: list[ItemResponse]
    limit: int
    offset: int

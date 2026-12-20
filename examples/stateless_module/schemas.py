"""Public contract for slug generation."""

from pydantic import BaseModel, ConfigDict, Field


class SlugRequest(BaseModel):
    """Text supplied for normalization."""

    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1, max_length=500)


class SlugResponse(BaseModel):
    """The generated URL slug."""

    slug: str

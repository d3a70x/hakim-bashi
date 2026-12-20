"""Response models for process probes."""

from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """A running process."""

    status: Literal["ok"] = "ok"


class ReadinessResponse(BaseModel):
    """A process ready for traffic."""

    status: Literal["ready"] = "ready"

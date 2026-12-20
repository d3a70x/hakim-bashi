"""Application errors with stable codes and client-safe detail."""

from typing import ClassVar


class ApplicationError(Exception):
    """Base for expected application failures with intentionally public messages."""

    code: ClassVar[str] = "APPLICATION_ERROR"

    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


class NotFoundError(ApplicationError):
    """The requested application resource does not exist."""

    code = "RESOURCE_NOT_FOUND"


class ConflictError(ApplicationError):
    """The operation conflicts with current application state."""

    code = "CONFLICT"


class BusinessRuleError(ApplicationError):
    """The request violates a business rule."""

    code = "BUSINESS_RULE_VIOLATION"

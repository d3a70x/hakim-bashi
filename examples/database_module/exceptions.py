"""Domain errors for Items operations."""

from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError


class ItemNotFoundError(NotFoundError):
    """The requested item does not exist."""

    code = "ITEM_NOT_FOUND"

    def __init__(self) -> None:
        super().__init__("The requested item does not exist.")


class DuplicateItemNameError(ConflictError):
    """The chosen item name is already in use."""

    code = "ITEM_NAME_EXISTS"

    def __init__(self) -> None:
        super().__init__("An item with that name already exists.")


class EmptyItemNameError(BusinessRuleError):
    """A name must contain non-whitespace characters."""

    code = "EMPTY_ITEM_NAME"

    def __init__(self) -> None:
        super().__init__("The item name must contain a non-whitespace character.")

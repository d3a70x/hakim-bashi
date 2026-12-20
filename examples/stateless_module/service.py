"""Generate readable URL slugs from text."""

import re
from unicodedata import normalize

from app.core.exceptions import BusinessRuleError


class EmptySlugError(BusinessRuleError):
    """The input cannot produce a slug."""

    code = "EMPTY_SLUG"


class SlugService:
    """Apply the slug format and length rules."""

    def generate(self, text: str) -> str:
        """Normalize accents, keep ASCII letters and digits, and cap length at 80."""
        normalized = normalize("NFKD", text).encode("ascii", "ignore").decode("ascii").lower()
        slug = re.sub(r"[^a-z0-9]+", "-", normalized).strip("-")[:80].rstrip("-")
        if not slug:
            raise EmptySlugError("Text must contain a letter or digit that can form a URL slug.")
        return slug

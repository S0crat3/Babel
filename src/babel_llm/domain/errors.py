class DomainError(Exception):
    """Base class for domain errors."""


class MissingSourceError(DomainError):
    """A corpus text is missing for the requested language."""

"""Custom exceptions for the application."""


class AIProcessingError(Exception):
    """Raised when AI processing fails."""

    pass


class CalendarServiceError(Exception):
    """Raised when calendar service operations fail."""

    pass


class WhatsAppServiceError(Exception):
    """Raised when WhatsApp service operations fail."""

    pass


class RepositoryError(Exception):
    """Raised when repository operations fail."""

    pass


class ValidationError(Exception):
    """Raised when data validation fails."""

    pass


"""Validation utilities."""

from datetime import datetime
from typing import Optional
from urllib.parse import urlparse

from src.utils.errors import ValidationError


def validate_event_data(
    title: str,
    start_time: datetime,
    end_time: datetime,
    description: Optional[str] = None,
) -> None:
    """Validate event data.

    Args:
        title: Event title
        start_time: Event start time
        end_time: Event end time
        description: Event description (optional)

    Raises:
        ValidationError: If validation fails
    """
    if not title or not title.strip():
        raise ValidationError("Event title is required")

    if len(title) > 255:
        raise ValidationError("Event title must be 255 characters or less")

    if start_time >= end_time:
        raise ValidationError("Event start time must be before end time")

    if description and len(description) > 10000:
        raise ValidationError("Event description must be 10000 characters or less")


def validate_whatsapp_id(whatsapp_id: str) -> None:
    """Validate WhatsApp ID format.

    Args:
        whatsapp_id: WhatsApp ID to validate

    Raises:
        ValidationError: If validation fails
    """
    if not whatsapp_id or not whatsapp_id.strip():
        raise ValidationError("WhatsApp ID is required")

    # Basic validation: should be numeric and reasonable length
    if not whatsapp_id.isdigit():
        raise ValidationError("WhatsApp ID must contain only digits")

    if len(whatsapp_id) < 10 or len(whatsapp_id) > 20:
        raise ValidationError("WhatsApp ID must be between 10 and 20 digits")


def validate_phone_number(phone_number: str) -> None:
    """Validate phone number format.

    Args:
        phone_number: Phone number to validate

    Raises:
        ValidationError: If validation fails
    """
    if not phone_number or not phone_number.strip():
        raise ValidationError("Phone number is required")

    # Remove common formatting characters
    cleaned = phone_number.replace("+", "").replace("-", "").replace(" ", "").replace("(", "").replace(")", "")

    if not cleaned.isdigit():
        raise ValidationError("Phone number must contain only digits and formatting characters")

    if len(cleaned) < 10 or len(cleaned) > 15:
        raise ValidationError("Phone number must be between 10 and 15 digits")


def validate_azure_openai_endpoint(endpoint: str) -> None:
    """Validate Azure OpenAI endpoint URL format.

    Args:
        endpoint: Azure OpenAI endpoint URL to validate

    Raises:
        ValidationError: If validation fails
    """
    if not endpoint or not endpoint.strip():
        raise ValidationError("Azure OpenAI endpoint is required")

    endpoint = endpoint.strip()

    try:
        parsed = urlparse(endpoint)
    except Exception as e:
        raise ValidationError(f"Invalid endpoint URL format: {str(e)}")

    if not parsed.scheme:
        raise ValidationError("Endpoint must include a scheme (http:// or https://)")

    if parsed.scheme not in ["http", "https"]:
        raise ValidationError("Endpoint must use http:// or https:// scheme")

    if not parsed.netloc:
        raise ValidationError("Endpoint must include a valid hostname")

    # Validate that it looks like an Azure OpenAI endpoint (optional check)
    # Allow custom endpoints but prefer standard Azure OpenAI format
    if ".openai.azure.com" not in parsed.netloc.lower():
        # Still allow it, but could log a warning in the future
        pass


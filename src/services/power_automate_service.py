"""Power Automate service for triggering calendar event creation."""

from datetime import datetime
from typing import Dict, Any, Optional

from src.clients.power_automate_client import PowerAutomateClient
from src.utils.config import get_settings
from src.utils.errors import CalendarServiceError


async def trigger_calendar_event_creation(
    subject: str,
    start_time: datetime,
    end_time: datetime,
    time_zone: Optional[str] = None,
    calendar_id: Optional[str] = None,
    description: Optional[str] = None,
    location: Optional[str] = None,
) -> Dict[str, Any]:
    """Trigger Power Automate flow to create calendar event in Outlook.

    Args:
        subject: Event subject/title
        start_time: Event start time
        end_time: Event end time
        time_zone: Time zone (e.g., "America/Sao_Paulo", "UTC"). Uses default from config if not provided
        calendar_id: Calendar ID (optional, uses default calendar if not provided)
        description: Event description (optional)
        location: Event location (optional)

    Returns:
        Dictionary with response data from Power Automate

    Raises:
        CalendarServiceError: If Power Automate flow trigger fails
    """
    try:
        settings = get_settings()
        if not time_zone:
            time_zone = settings.power_automate_timezone

        client = PowerAutomateClient()
        result = await client.create_calendar_event(
            subject=subject,
            start_time=start_time,
            end_time=end_time,
            time_zone=time_zone,
            calendar_id=calendar_id,
            description=description,
            location=location,
        )
        return result
    except Exception as e:
        raise CalendarServiceError(f"Failed to trigger Power Automate flow: {str(e)}")


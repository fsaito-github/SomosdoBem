"""Calendar service for managing calendar events."""

from datetime import datetime
from typing import Dict, Any, Optional
from src.clients.outlook_calendar_client import OutlookCalendarClient
from src.utils.errors import CalendarServiceError


async def create_calendar_event(
    outlook_client: OutlookCalendarClient,
    access_token: str,
    title: str,
    start_time: datetime,
    end_time: datetime,
    description: Optional[str] = None,
    location: Optional[str] = None,
) -> Dict[str, Any]:
    """Create event in Outlook Calendar.

    Args:
        outlook_client: Outlook Calendar client instance
        access_token: OAuth access token
        title: Event title
        start_time: Event start time
        end_time: Event end time
        description: Event description (optional)
        location: Event location (optional)

    Returns:
        Dictionary with created event data

    Raises:
        CalendarServiceError: If event creation fails
    """
    try:
        event = await outlook_client.create_event(
            access_token=access_token,
            title=title,
            start_time=start_time,
            end_time=end_time,
            description=description,
            location=location,
        )
        return event
    except Exception as e:
        raise CalendarServiceError(f"Failed to create calendar event: {str(e)}")


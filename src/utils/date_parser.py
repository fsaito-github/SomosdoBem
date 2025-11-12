"""Date parsing utilities for Portuguese language."""

from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple
import re
from zoneinfo import ZoneInfo


def parse_date_and_time(date_str: str, time_str: str, reference_date: Optional[datetime] = None, timezone_str: str = "America/Sao_Paulo") -> Tuple[datetime, datetime]:
    """Parse date and time strings and return start and end datetimes.

    Args:
        date_str: Date string in YYYY-MM-DD format
        time_str: Time string in HH:MM format
        reference_date: Reference date for relative dates (defaults to now in local timezone)
        timezone_str: Timezone string (default: "America/Sao_Paulo" for GMT-3)

    Returns:
        Tuple of (start_time, end_time) as datetime objects with timezone info

    Raises:
        ValueError: If date or time format is invalid
    """
    # Use local timezone (America/Sao_Paulo = GMT-3)
    local_tz = ZoneInfo(timezone_str)
    
    if reference_date is None:
        reference_date = datetime.now(local_tz)

    try:
        # Parse date
        if date_str.lower() in ["hoje", "today"]:
            event_date = reference_date.date()
        elif date_str.lower() in ["amanhã", "amanha", "tomorrow"]:
            event_date = (reference_date + timedelta(days=1)).date()
        else:
            parsed_date = datetime.strptime(date_str, "%Y-%m-%d")
            event_date = parsed_date.date()

        # Parse time
        time_parts = time_str.split(":")
        if len(time_parts) != 2:
            raise ValueError(f"Invalid time format: {time_str}")

        hour = int(time_parts[0])
        minute = int(time_parts[1])

        if hour < 0 or hour > 23 or minute < 0 or minute > 59:
            raise ValueError(f"Invalid time values: {time_str}")

        # Create start time in local timezone (America/Sao_Paulo)
        start_time = datetime.combine(event_date, datetime.min.time().replace(hour=hour, minute=minute))
        start_time = start_time.replace(tzinfo=local_tz)

        # Default end time is 1 hour after start
        end_time = start_time + timedelta(hours=1)

        return start_time, end_time

    except ValueError as e:
        raise ValueError(f"Failed to parse date/time: {str(e)}")


def parse_relative_date(date_str: str, reference_date: Optional[datetime] = None) -> datetime:
    """Parse relative date strings in Portuguese.

    Args:
        date_str: Date string (e.g., "amanhã", "hoje", "próxima semana")
        reference_date: Reference date (defaults to now)

    Returns:
        Parsed datetime

    Raises:
        ValueError: If date string cannot be parsed
    """
    if reference_date is None:
        reference_date = datetime.now(timezone.utc)

    date_str_lower = date_str.lower().strip()

    if date_str_lower in ["hoje", "today"]:
        return reference_date
    elif date_str_lower in ["amanhã", "amanha", "tomorrow"]:
        return reference_date + timedelta(days=1)
    elif "próxima semana" in date_str_lower or "proxima semana" in date_str_lower:
        return reference_date + timedelta(days=7)
    elif "próximo mês" in date_str_lower or "proximo mes" in date_str_lower:
        # Approximate: add 30 days
        return reference_date + timedelta(days=30)
    else:
        # Try to parse as absolute date
        try:
            return datetime.strptime(date_str, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        except ValueError:
            raise ValueError(f"Could not parse date: {date_str}")


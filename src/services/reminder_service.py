"""Reminder service for managing event reminders."""

from datetime import datetime, timedelta
from typing import List
from sqlalchemy.orm import Session

from src.database.models import Event
from src.repositories.event_repository import get_events_by_user_id, update_event


def get_upcoming_events(
    db: Session,
    user_id: int,
    hours_ahead: int = 24,
) -> List[Event]:
    """Get upcoming events for a user within specified hours.

    Args:
        db: Database session
        user_id: User ID
        hours_ahead: Number of hours ahead to look for events

    Returns:
        List of upcoming Event objects
    """
    now = datetime.now(timezone.utc)
    cutoff_time = now + timedelta(hours=hours_ahead)

    all_events = get_events_by_user_id(db, user_id)
    upcoming_events = [
        event
        for event in all_events
        if event.start_time <= cutoff_time and event.start_time >= now and not event.reminder_sent
    ]

    return upcoming_events


def mark_reminder_sent(
    db: Session,
    event_id: int,
) -> bool:
    """Mark event reminder as sent.

    Args:
        db: Database session
        event_id: Event ID

    Returns:
        True if updated, False if event not found
    """
    updated_event = update_event(db, event_id, reminder_sent=True)
    return updated_event is not None


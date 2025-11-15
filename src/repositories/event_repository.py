"""Event repository with CRUD operations."""

from typing import Optional, List
from datetime import datetime
from sqlalchemy.orm import Session

from src.database.models import Event
from src.utils.errors import RepositoryError


def create_event(
    db: Session,
    user_id: int,
    title: str,
    start_time: datetime,
    end_time: datetime,
    description: Optional[str] = None,
    location: Optional[str] = None,
    outlook_event_id: Optional[str] = None,
) -> Event:
    """Create a new event.

    Args:
        db: Database session
        user_id: User ID
        title: Event title
        start_time: Event start time
        end_time: Event end time
        description: Event description (optional)
        location: Event location (optional)
        outlook_event_id: Outlook event ID (optional)

    Returns:
        Created Event object

    Raises:
        RepositoryError: If creation fails
    """
    try:
        event = Event(
            user_id=user_id,
            title=title,
            start_time=start_time,
            end_time=end_time,
            description=description,
            location=location,
            outlook_event_id=outlook_event_id,
        )
        db.add(event)
        db.commit()
        db.refresh(event)
        return event
    except Exception as e:
        db.rollback()
        raise RepositoryError(f"Failed to create event: {str(e)}")


def get_event_by_id(db: Session, event_id: int) -> Optional[Event]:
    """Get event by ID.

    Args:
        db: Database session
        event_id: Event ID

    Returns:
        Event object or None if not found
    """
    return db.query(Event).filter(Event.id == event_id).first()


def get_event_by_outlook_id(db: Session, outlook_event_id: str) -> Optional[Event]:
    """Get event by Outlook event ID.

    Args:
        db: Database session
        outlook_event_id: Outlook event ID

    Returns:
        Event object or None if not found
    """
    return db.query(Event).filter(Event.outlook_event_id == outlook_event_id).first()


def get_events_by_user_id(db: Session, user_id: int) -> List[Event]:
    """Get all events for a user.

    Args:
        db: Database session
        user_id: User ID

    Returns:
        List of Event objects
    """
    return db.query(Event).filter(Event.user_id == user_id).all()


def update_event(
    db: Session,
    event_id: int,
    title: Optional[str] = None,
    description: Optional[str] = None,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    location: Optional[str] = None,
    outlook_event_id: Optional[str] = None,
    reminder_sent: Optional[bool] = None,
) -> Optional[Event]:
    """Update event.

    Args:
        db: Database session
        event_id: Event ID
        title: New title (optional)
        description: New description (optional)
        start_time: New start time (optional)
        end_time: New end time (optional)
        location: New location (optional)
        outlook_event_id: New Outlook event ID (optional)
        reminder_sent: New reminder sent status (optional)

    Returns:
        Updated Event object or None if not found

    Raises:
        RepositoryError: If update fails
    """
    try:
        event = get_event_by_id(db, event_id)
        if not event:
            return None

        if title is not None:
            event.title = title
        if description is not None:
            event.description = description
        if start_time is not None:
            event.start_time = start_time
        if end_time is not None:
            event.end_time = end_time
        if location is not None:
            event.location = location
        if outlook_event_id is not None:
            event.outlook_event_id = outlook_event_id
        if reminder_sent is not None:
            event.reminder_sent = reminder_sent

        db.commit()
        db.refresh(event)
        return event
    except Exception as e:
        db.rollback()
        raise RepositoryError(f"Failed to update event: {str(e)}")


def delete_event(db: Session, event_id: int) -> bool:
    """Delete event.

    Args:
        db: Database session
        event_id: Event ID

    Returns:
        True if deleted, False if not found

    Raises:
        RepositoryError: If deletion fails
    """
    try:
        event = get_event_by_id(db, event_id)
        if not event:
            return False

        db.delete(event)
        db.commit()
        return True
    except Exception as e:
        db.rollback()
        raise RepositoryError(f"Failed to delete event: {str(e)}")


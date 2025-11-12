"""Events REST API routes."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime

from src.database.connection import get_db
from src.database.models import EventResponse, EventCreate
from src.repositories.event_repository import (
    create_event,
    get_event_by_id,
    get_events_by_user_id,
    update_event,
    delete_event,
)
from src.utils.errors import RepositoryError, ValidationError
from src.utils.validators import validate_event_data

router = APIRouter()


@router.post("/", response_model=EventResponse)
async def create_event_endpoint(
    event: EventCreate,
    db: Session = Depends(get_db),
):
    """Create a new event.

    Args:
        event: Event data
        db: Database session

    Returns:
        Created event

    Raises:
        HTTPException: If creation fails
    """
    try:
        validate_event_data(
            title=event.title,
            start_time=event.start_time,
            end_time=event.end_time,
            description=event.description,
        )

        db_event = create_event(
            db,
            user_id=event.user_id,
            title=event.title,
            start_time=event.start_time,
            end_time=event.end_time,
            description=event.description,
            location=event.location,
            outlook_event_id=event.outlook_event_id,
        )

        return EventResponse.model_validate(db_event)

    except ValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except RepositoryError as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{event_id}", response_model=EventResponse)
async def get_event(
    event_id: int,
    db: Session = Depends(get_db),
):
    """Get event by ID.

    Args:
        event_id: Event ID
        db: Database session

    Returns:
        Event data

    Raises:
        HTTPException: If event not found
    """
    event = get_event_by_id(db, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    return EventResponse.model_validate(event)


@router.get("/user/{user_id}", response_model=List[EventResponse])
async def get_user_events(
    user_id: int,
    db: Session = Depends(get_db),
):
    """Get all events for a user.

    Args:
        user_id: User ID
        db: Database session

    Returns:
        List of events
    """
    events = get_events_by_user_id(db, user_id)
    return [EventResponse.model_validate(event) for event in events]


@router.put("/{event_id}", response_model=EventResponse)
async def update_event_endpoint(
    event_id: int,
    title: str | None = None,
    description: str | None = None,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    location: str | None = None,
    db: Session = Depends(get_db),
):
    """Update an event.

    Args:
        event_id: Event ID
        title: New title (optional)
        description: New description (optional)
        start_time: New start time (optional)
        end_time: New end time (optional)
        location: New location (optional)
        db: Database session

    Returns:
        Updated event

    Raises:
        HTTPException: If update fails
    """
    try:
        if start_time and end_time:
            validate_event_data(
                title=title or "Temp",
                start_time=start_time,
                end_time=end_time,
                description=description,
            )

        updated_event = update_event(
            db,
            event_id,
            title=title,
            description=description,
            start_time=start_time,
            end_time=end_time,
            location=location,
        )

        if not updated_event:
            raise HTTPException(status_code=404, detail="Event not found")

        return EventResponse.model_validate(updated_event)

    except ValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except RepositoryError as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{event_id}")
async def delete_event_endpoint(
    event_id: int,
    db: Session = Depends(get_db),
):
    """Delete an event.

    Args:
        event_id: Event ID
        db: Database session

    Returns:
        Success message

    Raises:
        HTTPException: If deletion fails
    """
    try:
        deleted = delete_event(db, event_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Event not found")

        return {"message": "Event deleted successfully"}

    except RepositoryError as e:
        raise HTTPException(status_code=500, detail=str(e))


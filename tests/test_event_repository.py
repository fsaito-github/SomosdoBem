"""Tests for event repository."""

import pytest
from datetime import datetime, timezone
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.database.models import Base, User, Event
from src.repositories.event_repository import (
    create_event,
    get_event_by_id,
    get_events_by_user_id,
    update_event,
    delete_event,
)


@pytest.fixture
def db_session():
    """Create an in-memory database session for testing."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


@pytest.fixture
def test_user(db_session):
    """Create a test user."""
    user = User(
        whatsapp_id="5511999999999",
        name="Test User",
        phone_number="+5511999999999",
    )
    db_session.add(user)
    db_session.commit()
    return user


def test_create_event(db_session, test_user):
    """Test creating an event."""
    event_data = {
        "user_id": test_user.id,
        "title": "Doctor Appointment",
        "description": "Annual checkup",
        "start_time": datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc),
        "end_time": datetime(2024, 1, 15, 11, 0, tzinfo=timezone.utc),
        "outlook_event_id": "outlook-123",
    }

    event = create_event(db_session, **event_data)

    assert event.id is not None
    assert event.user_id == test_user.id
    assert event.title == "Doctor Appointment"
    assert event.outlook_event_id == "outlook-123"


def test_get_event_by_id(db_session, test_user):
    """Test getting event by ID."""
    event = Event(
        user_id=test_user.id,
        title="Test Event",
        start_time=datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc),
        end_time=datetime(2024, 1, 15, 11, 0, tzinfo=timezone.utc),
    )
    db_session.add(event)
    db_session.commit()

    found_event = get_event_by_id(db_session, event.id)

    assert found_event is not None
    assert found_event.id == event.id
    assert found_event.title == "Test Event"


def test_get_events_by_user_id(db_session, test_user):
    """Test getting events by user ID."""
    event1 = Event(
        user_id=test_user.id,
        title="Event 1",
        start_time=datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc),
        end_time=datetime(2024, 1, 15, 11, 0, tzinfo=timezone.utc),
    )
    event2 = Event(
        user_id=test_user.id,
        title="Event 2",
        start_time=datetime(2024, 1, 16, 10, 0, tzinfo=timezone.utc),
        end_time=datetime(2024, 1, 16, 11, 0, tzinfo=timezone.utc),
    )
    db_session.add_all([event1, event2])
    db_session.commit()

    events = get_events_by_user_id(db_session, test_user.id)

    assert len(events) == 2
    assert event1 in events
    assert event2 in events


def test_update_event(db_session, test_user):
    """Test updating an event."""
    event = Event(
        user_id=test_user.id,
        title="Test Event",
        start_time=datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc),
        end_time=datetime(2024, 1, 15, 11, 0, tzinfo=timezone.utc),
    )
    db_session.add(event)
    db_session.commit()

    updated_event = update_event(db_session, event.id, title="Updated Event")

    assert updated_event is not None
    assert updated_event.title == "Updated Event"


def test_delete_event(db_session, test_user):
    """Test deleting an event."""
    event = Event(
        user_id=test_user.id,
        title="Test Event",
        start_time=datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc),
        end_time=datetime(2024, 1, 15, 11, 0, tzinfo=timezone.utc),
    )
    db_session.add(event)
    db_session.commit()
    event_id = event.id

    delete_event(db_session, event_id)

    found_event = get_event_by_id(db_session, event_id)
    assert found_event is None


"""Tests for database models."""

import pytest
from datetime import datetime, timezone
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.database.models import User, Event, CalendarConnection, Base


@pytest.fixture
def db_session():
    """Create an in-memory database session for testing."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


def test_user_creation(db_session):
    """Test creating a User model."""
    user = User(
        whatsapp_id="5511999999999",
        name="Test User",
        phone_number="+5511999999999",
    )
    db_session.add(user)
    db_session.commit()

    assert user.id is not None
    assert user.whatsapp_id == "5511999999999"
    assert user.name == "Test User"
    assert user.phone_number == "+5511999999999"
    assert user.created_at is not None
    assert user.updated_at is not None


def test_event_creation(db_session):
    """Test creating an Event model."""
    user = User(
        whatsapp_id="5511999999999",
        name="Test User",
        phone_number="+5511999999999",
    )
    db_session.add(user)
    db_session.commit()

    event = Event(
        user_id=user.id,
        title="Doctor Appointment",
        description="Annual checkup",
        start_time=datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc),
        end_time=datetime(2024, 1, 15, 11, 0, tzinfo=timezone.utc),
        outlook_event_id="outlook-123",
    )
    db_session.add(event)
    db_session.commit()

    assert event.id is not None
    assert event.user_id == user.id
    assert event.title == "Doctor Appointment"
    assert event.description == "Annual checkup"
    assert event.outlook_event_id == "outlook-123"
    assert event.created_at is not None


def test_calendar_connection_creation(db_session):
    """Test creating a CalendarConnection model."""
    user = User(
        whatsapp_id="5511999999999",
        name="Test User",
        phone_number="+5511999999999",
    )
    db_session.add(user)
    db_session.commit()

    connection = CalendarConnection(
        user_id=user.id,
        provider="outlook",
        access_token="token-123",
        refresh_token="refresh-123",
        expires_at=datetime(2024, 12, 31, 23, 59, 59, tzinfo=timezone.utc),
    )
    db_session.add(connection)
    db_session.commit()

    assert connection.id is not None
    assert connection.user_id == user.id
    assert connection.provider == "outlook"
    assert connection.access_token == "token-123"
    assert connection.refresh_token == "refresh-123"
    assert connection.created_at is not None


def test_user_events_relationship(db_session):
    """Test relationship between User and Event."""
    user = User(
        whatsapp_id="5511999999999",
        name="Test User",
        phone_number="+5511999999999",
    )
    db_session.add(user)
    db_session.commit()

    event1 = Event(
        user_id=user.id,
        title="Event 1",
        start_time=datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc),
        end_time=datetime(2024, 1, 15, 11, 0, tzinfo=timezone.utc),
    )
    event2 = Event(
        user_id=user.id,
        title="Event 2",
        start_time=datetime(2024, 1, 16, 10, 0, tzinfo=timezone.utc),
        end_time=datetime(2024, 1, 16, 11, 0, tzinfo=timezone.utc),
    )
    db_session.add_all([event1, event2])
    db_session.commit()

    db_session.refresh(user)
    assert len(user.events) == 2
    assert event1 in user.events
    assert event2 in user.events


def test_user_calendar_connections_relationship(db_session):
    """Test relationship between User and CalendarConnection."""
    user = User(
        whatsapp_id="5511999999999",
        name="Test User",
        phone_number="+5511999999999",
    )
    db_session.add(user)
    db_session.commit()

    connection = CalendarConnection(
        user_id=user.id,
        provider="outlook",
        access_token="token-123",
        refresh_token="refresh-123",
        expires_at=datetime(2024, 12, 31, 23, 59, 59, tzinfo=timezone.utc),
    )
    db_session.add(connection)
    db_session.commit()

    db_session.refresh(user)
    assert len(user.calendar_connections) == 1
    assert connection in user.calendar_connections


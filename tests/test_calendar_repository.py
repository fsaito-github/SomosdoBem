"""Tests for calendar repository."""

import pytest
from datetime import datetime, timezone
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.database.models import Base, User, CalendarConnection
from src.repositories.calendar_repository import (
    create_calendar_connection,
    get_calendar_connection_by_user_id,
    get_calendar_connection_by_user_and_provider,
    update_calendar_connection,
    delete_calendar_connection,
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


def test_create_calendar_connection(db_session, test_user):
    """Test creating a calendar connection."""
    connection_data = {
        "user_id": test_user.id,
        "provider": "outlook",
        "access_token": "token-123",
        "refresh_token": "refresh-123",
        "expires_at": datetime(2024, 12, 31, 23, 59, 59, tzinfo=timezone.utc),
    }

    connection = create_calendar_connection(db_session, **connection_data)

    assert connection.id is not None
    assert connection.user_id == test_user.id
    assert connection.provider == "outlook"
    assert connection.access_token == "token-123"


def test_get_calendar_connection_by_user_id(db_session, test_user):
    """Test getting calendar connection by user ID."""
    connection = CalendarConnection(
        user_id=test_user.id,
        provider="outlook",
        access_token="token-123",
        refresh_token="refresh-123",
        expires_at=datetime(2024, 12, 31, 23, 59, 59, tzinfo=timezone.utc),
    )
    db_session.add(connection)
    db_session.commit()

    connections = get_calendar_connection_by_user_id(db_session, test_user.id)

    assert len(connections) == 1
    assert connection in connections


def test_get_calendar_connection_by_user_and_provider(db_session, test_user):
    """Test getting calendar connection by user ID and provider."""
    connection = CalendarConnection(
        user_id=test_user.id,
        provider="outlook",
        access_token="token-123",
        refresh_token="refresh-123",
        expires_at=datetime(2024, 12, 31, 23, 59, 59, tzinfo=timezone.utc),
    )
    db_session.add(connection)
    db_session.commit()

    found_connection = get_calendar_connection_by_user_and_provider(
        db_session, test_user.id, "outlook"
    )

    assert found_connection is not None
    assert found_connection.provider == "outlook"


def test_update_calendar_connection(db_session, test_user):
    """Test updating a calendar connection."""
    connection = CalendarConnection(
        user_id=test_user.id,
        provider="outlook",
        access_token="token-123",
        refresh_token="refresh-123",
        expires_at=datetime(2024, 12, 31, 23, 59, 59, tzinfo=timezone.utc),
    )
    db_session.add(connection)
    db_session.commit()

    updated_connection = update_calendar_connection(
        db_session, connection.id, access_token="new-token-456"
    )

    assert updated_connection is not None
    assert updated_connection.access_token == "new-token-456"


def test_delete_calendar_connection(db_session, test_user):
    """Test deleting a calendar connection."""
    connection = CalendarConnection(
        user_id=test_user.id,
        provider="outlook",
        access_token="token-123",
        refresh_token="refresh-123",
        expires_at=datetime(2024, 12, 31, 23, 59, 59, tzinfo=timezone.utc),
    )
    db_session.add(connection)
    db_session.commit()
    connection_id = connection.id

    delete_calendar_connection(db_session, connection_id)

    found_connection = get_calendar_connection_by_user_and_provider(
        db_session, test_user.id, "outlook"
    )
    assert found_connection is None


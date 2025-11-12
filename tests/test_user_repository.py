"""Tests for user repository."""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.database.models import Base, User
from src.repositories.user_repository import (
    create_user,
    get_user_by_id,
    get_user_by_whatsapp_id,
    update_user,
    delete_user,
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


def test_create_user(db_session):
    """Test creating a user."""
    user_data = {
        "whatsapp_id": "5511999999999",
        "name": "Test User",
        "phone_number": "+5511999999999",
    }

    user = create_user(db_session, **user_data)

    assert user.id is not None
    assert user.whatsapp_id == "5511999999999"
    assert user.name == "Test User"
    assert user.phone_number == "+5511999999999"


def test_get_user_by_id(db_session):
    """Test getting user by ID."""
    user = User(
        whatsapp_id="5511999999999",
        name="Test User",
        phone_number="+5511999999999",
    )
    db_session.add(user)
    db_session.commit()

    found_user = get_user_by_id(db_session, user.id)

    assert found_user is not None
    assert found_user.id == user.id
    assert found_user.whatsapp_id == "5511999999999"


def test_get_user_by_whatsapp_id(db_session):
    """Test getting user by WhatsApp ID."""
    user = User(
        whatsapp_id="5511999999999",
        name="Test User",
        phone_number="+5511999999999",
    )
    db_session.add(user)
    db_session.commit()

    found_user = get_user_by_whatsapp_id(db_session, "5511999999999")

    assert found_user is not None
    assert found_user.whatsapp_id == "5511999999999"


def test_get_user_by_whatsapp_id_not_found(db_session):
    """Test getting user by WhatsApp ID when not found."""
    found_user = get_user_by_whatsapp_id(db_session, "5511888888888")

    assert found_user is None


def test_update_user(db_session):
    """Test updating a user."""
    user = User(
        whatsapp_id="5511999999999",
        name="Test User",
        phone_number="+5511999999999",
    )
    db_session.add(user)
    db_session.commit()

    updated_user = update_user(db_session, user.id, name="Updated Name")

    assert updated_user is not None
    assert updated_user.name == "Updated Name"
    assert updated_user.whatsapp_id == "5511999999999"


def test_delete_user(db_session):
    """Test deleting a user."""
    user = User(
        whatsapp_id="5511999999999",
        name="Test User",
        phone_number="+5511999999999",
    )
    db_session.add(user)
    db_session.commit()
    user_id = user.id

    delete_user(db_session, user_id)

    found_user = get_user_by_id(db_session, user_id)
    assert found_user is None


"""Tests for Power Platform route."""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
from datetime import datetime, timezone
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.api.main import app
from src.database.models import Base, User, Event
from src.repositories.user_repository import create_user
from src.repositories.event_repository import get_events_by_user_id


@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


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
    return create_user(
        db_session,
        whatsapp_id="5511999999999",
        phone_number="+5511999999999",
        name="Test User",
    )


def test_receive_power_platform_events_basic_payload(client, db_session, test_user):
    """Test receiving basic payload from Power Platform."""
    with patch('src.api.routes.power_platform.get_db', return_value=db_session):
        payload = {
            "user_id": test_user.id,
            "events": [
                {
                    "title": "Test Event",
                    "start_time": "2024-01-15T10:00:00",
                    "end_time": "2024-01-15T11:00:00",
                }
            ]
        }
        
        response = client.post("/api/power-platform/events", json=payload)
        
        assert response.status_code == 200
        result = response.json()
        assert "status" in result
        assert result["status"] == "success"
        assert result["user_id"] == test_user.id
        assert result["events_received"] == 1
        assert result["events_saved"] == 1
        assert len(result["saved_event_ids"]) == 1
        # Event ID should be a positive integer
        assert result["saved_event_ids"][0] > 0


def test_receive_power_platform_events_empty_payload(client, db_session):
    """Test receiving empty payload from Power Platform."""
    with patch('src.api.routes.power_platform.get_db', return_value=db_session):
        payload = {}
        
        response = client.post("/api/power-platform/events", json=payload)
        
        assert response.status_code == 200
        assert "status" in response.json()


"""Tests for calendar service."""

import pytest
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime, timezone

from src.services.calendar_service import create_calendar_event
from src.clients.outlook_calendar_client import OutlookCalendarClient


@pytest.fixture
def mock_outlook_client():
    """Mock Outlook Calendar client."""
    with patch('src.services.calendar_service.OutlookCalendarClient') as mock:
        client_instance = Mock(spec=OutlookCalendarClient)
        mock.return_value = client_instance
        yield client_instance


@pytest.mark.asyncio
async def test_create_calendar_event_success(mock_outlook_client):
    """Test successful calendar event creation."""
    mock_outlook_client.create_event = AsyncMock(return_value={
        "id": "outlook-event-123",
        "subject": "Test Event",
    })

    result = await create_calendar_event(
        outlook_client=mock_outlook_client,
        access_token="test-token",
        title="Test Event",
        start_time=datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc),
        end_time=datetime(2024, 1, 15, 11, 0, tzinfo=timezone.utc),
    )

    assert result is not None
    assert result["id"] == "outlook-event-123"
    mock_outlook_client.create_event.assert_called_once()


@pytest.mark.asyncio
async def test_create_calendar_event_failure(mock_outlook_client):
    """Test calendar event creation failure."""
    from src.utils.errors import CalendarServiceError

    mock_outlook_client.create_event = AsyncMock(side_effect=CalendarServiceError("API Error"))

    with pytest.raises(CalendarServiceError):
        await create_calendar_event(
            outlook_client=mock_outlook_client,
            access_token="test-token",
            title="Test Event",
            start_time=datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc),
            end_time=datetime(2024, 1, 15, 11, 0, tzinfo=timezone.utc),
        )


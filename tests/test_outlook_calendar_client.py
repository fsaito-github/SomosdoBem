"""Tests for Outlook Calendar client."""

import pytest
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime, timezone

from src.clients.outlook_calendar_client import OutlookCalendarClient
from src.utils.config import get_settings


@pytest.fixture
def mock_settings():
    """Mock settings for Microsoft OAuth."""
    with patch('src.clients.outlook_calendar_client.get_settings') as mock:
        settings = Mock()
        settings.microsoft_client_id = "test-client-id"
        settings.microsoft_client_secret = "test-client-secret"
        settings.microsoft_tenant_id = "test-tenant-id"
        settings.microsoft_redirect_uri = "http://localhost:8000/api/auth/callback"
        mock.return_value = settings
        yield settings


@pytest.fixture
def outlook_client(mock_settings):
    """Create OutlookCalendarClient instance."""
    return OutlookCalendarClient()


@pytest.mark.asyncio
async def test_create_event_success(outlook_client):
    """Test successful event creation."""
    mock_response = Mock()
    mock_response.status_code = 201
    mock_response.json.return_value = {
        "id": "outlook-event-123",
        "subject": "Test Event",
        "start": {"dateTime": "2024-01-15T10:00:00Z"},
    }
    mock_response.raise_for_status = Mock()

    with patch.object(outlook_client.graph_client, 'post', new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_response

        result = await outlook_client.create_event(
            access_token="test-token",
            title="Test Event",
            start_time=datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc),
            end_time=datetime(2024, 1, 15, 11, 0, tzinfo=timezone.utc),
        )

        assert result is not None
        assert result.get("id") == "outlook-event-123"
        mock_post.assert_called_once()


@pytest.mark.asyncio
async def test_create_event_failure(outlook_client):
    """Test event creation failure."""
    import httpx
    mock_response = Mock()
    mock_response.status_code = 400
    mock_response.text = "Bad Request"
    mock_response.raise_for_status = Mock(side_effect=httpx.HTTPStatusError(
        "Bad Request", request=Mock(), response=mock_response
    ))

    with patch.object(outlook_client.graph_client, 'post', new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_response

        with pytest.raises(Exception):
            await outlook_client.create_event(
                access_token="test-token",
                title="Test Event",
                start_time=datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc),
                end_time=datetime(2024, 1, 15, 11, 0, tzinfo=timezone.utc),
            )


def test_get_authorization_url(outlook_client):
    """Test getting OAuth authorization URL."""
    url = outlook_client.get_authorization_url(state="test-state")
    assert url is not None
    assert "login.microsoftonline.com" in url
    assert "client_id" in url


def test_get_token_from_code(outlook_client):
    """Test getting access token from authorization code."""
    with patch('msal.ConfidentialClientApplication') as mock_msal:
        mock_app = Mock()
        mock_app.acquire_token_by_authorization_code.return_value = {
            "access_token": "test-token",
            "refresh_token": "test-refresh",
            "expires_in": 3600,
        }
        mock_msal.return_value = mock_app

        result = outlook_client.get_token_from_code("test-code")
        assert result is not None
        assert "access_token" in result


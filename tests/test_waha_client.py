"""Tests for WAHA client."""

import pytest
from unittest.mock import Mock, patch, AsyncMock
import httpx

from src.clients.waha_client import WAHAClient
from src.utils.config import get_settings


@pytest.fixture
def mock_settings():
    """Mock settings for WAHA."""
    with patch('src.clients.waha_client.get_settings') as mock:
        settings = Mock()
        settings.waha_base_url = "http://localhost:3000"
        settings.waha_api_key = "test-api-key"
        mock.return_value = settings
        yield settings


@pytest.fixture
def waha_client(mock_settings):
    """Create WAHAClient instance."""
    return WAHAClient()


@pytest.mark.asyncio
async def test_send_message_success(waha_client):
    """Test successful message sending."""
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"sent": True, "id": "message-123"}

    with patch.object(waha_client.client, 'post', new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_response

        result = await waha_client.send_message(
            chat_id="5511999999999",
            text="Test message"
        )

        assert result is not None
        assert result.get("sent") is True
        mock_post.assert_called_once()


@pytest.mark.asyncio
async def test_send_message_failure(waha_client):
    """Test message sending failure."""
    mock_response = Mock()
    mock_response.status_code = 400
    mock_response.raise_for_status = Mock(side_effect=httpx.HTTPStatusError(
        "Bad Request", request=Mock(), response=mock_response
    ))

    with patch.object(waha_client.client, 'post', new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_response

        with pytest.raises(httpx.HTTPStatusError):
            await waha_client.send_message(
                chat_id="5511999999999",
                text="Test message"
            )


@pytest.mark.asyncio
async def test_set_webhook_success(waha_client):
    """Test successful webhook setup."""
    mock_response = Mock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"success": True}

    with patch.object(waha_client.client, 'post', new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_response

        result = await waha_client.set_webhook(
            webhook_url="http://localhost:8000/api/waha/webhook"
        )

        assert result is not None
        assert result.get("success") is True
        mock_post.assert_called_once()


def test_client_initialization(mock_settings):
    """Test WAHAClient initialization."""
    client = WAHAClient()
    assert client.client is not None
    assert isinstance(client.client, httpx.AsyncClient)


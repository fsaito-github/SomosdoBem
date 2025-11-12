"""Tests for WhatsApp service."""

import pytest
from unittest.mock import Mock, patch, AsyncMock

from src.services.whatsapp_service import send_whatsapp_message
from src.clients.waha_client import WAHAClient


@pytest.fixture
def mock_waha_client():
    """Mock WAHA client."""
    with patch('src.services.whatsapp_service.WAHAClient') as mock:
        client_instance = Mock(spec=WAHAClient)
        mock.return_value = client_instance
        yield client_instance


@pytest.mark.asyncio
async def test_send_whatsapp_message_success(mock_waha_client):
    """Test successful WhatsApp message sending."""
    mock_waha_client.send_message = AsyncMock(return_value={
        "sent": True,
        "id": "message-123",
    })

    result = await send_whatsapp_message(
        waha_client=mock_waha_client,
        chat_id="5511999999999",
        text="Test message",
    )

    assert result is not None
    assert result["sent"] is True
    mock_waha_client.send_message.assert_called_once()


@pytest.mark.asyncio
async def test_send_whatsapp_message_failure(mock_waha_client):
    """Test WhatsApp message sending failure."""
    from src.utils.errors import WhatsAppServiceError

    mock_waha_client.send_message = AsyncMock(side_effect=WhatsAppServiceError("API Error"))

    with pytest.raises(WhatsAppServiceError):
        await send_whatsapp_message(
            waha_client=mock_waha_client,
            chat_id="5511999999999",
            text="Test message",
        )


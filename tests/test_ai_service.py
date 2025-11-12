"""Tests for AI service."""

import pytest
from unittest.mock import Mock, patch, AsyncMock

from src.services.ai_service import extract_event_from_message
from src.clients.azure_openai_client import AzureOpenAIClient


@pytest.fixture
def mock_ai_client():
    """Mock Azure OpenAI client."""
    with patch('src.services.ai_service.AzureOpenAIClient') as mock:
        client_instance = Mock(spec=AzureOpenAIClient)
        mock.return_value = client_instance
        yield client_instance


@pytest.mark.asyncio
async def test_extract_event_from_message_success(mock_ai_client):
    """Test successful event extraction from message."""
    mock_ai_client.extract_event_info = AsyncMock(return_value={
        "title": "Doctor Appointment",
        "date": "2024-01-15",
        "time": "10:00",
        "description": "Annual checkup",
    })

    result = await extract_event_from_message("Lembre-me de ir ao médico amanhã às 10h")

    assert result is not None
    assert result["title"] == "Doctor Appointment"
    assert result["date"] == "2024-01-15"
    assert result["time"] == "10:00"


@pytest.mark.asyncio
async def test_extract_event_from_message_failure(mock_ai_client):
    """Test event extraction failure."""
    from src.utils.errors import AIProcessingError

    mock_ai_client.extract_event_info = AsyncMock(side_effect=AIProcessingError("AI Error"))

    with pytest.raises(AIProcessingError):
        await extract_event_from_message("Invalid message")


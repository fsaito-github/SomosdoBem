"""Tests for Azure OpenAI client."""

import pytest
from unittest.mock import Mock, patch, AsyncMock
from openai import AsyncAzureOpenAI

from src.clients.azure_openai_client import AzureOpenAIClient
from src.utils.config import get_settings


@pytest.fixture
def mock_settings():
    """Mock settings for Azure OpenAI."""
    with patch('src.clients.azure_openai_client.get_settings') as mock:
        settings = Mock()
        settings.azure_openai_endpoint = "https://test.openai.azure.com/"
        settings.azure_openai_api_key = "test-api-key"
        settings.azure_openai_deployment_name = "test-deployment"
        settings.azure_openai_api_version = "2024-02-15-preview"
        mock.return_value = settings
        yield settings


@pytest.fixture
def azure_openai_client(mock_settings):
    """Create AzureOpenAIClient instance."""
    return AzureOpenAIClient()


@pytest.mark.asyncio
async def test_extract_event_info_success(azure_openai_client):
    """Test successful event information extraction."""
    mock_response = Mock()
    mock_response.choices = [Mock()]
    mock_response.choices[0].message = Mock()
    mock_response.choices[0].message.content = '{"title": "Doctor Appointment", "date": "2024-01-15", "time": "10:00", "description": "Annual checkup"}'

    with patch.object(azure_openai_client.client.chat.completions, 'create', new_callable=AsyncMock) as mock_create:
        mock_create.return_value = mock_response

        result = await azure_openai_client.extract_event_info("Lembre-me de ir ao médico amanhã às 10h")

        assert result is not None
        assert "title" in result or "date" in result or "time" in result
        mock_create.assert_called_once()


@pytest.mark.asyncio
async def test_extract_event_info_failure(azure_openai_client):
    """Test event information extraction failure."""
    with patch.object(azure_openai_client.client.chat.completions, 'create', new_callable=AsyncMock) as mock_create:
        mock_create.side_effect = Exception("API Error")

        with pytest.raises(Exception):
            await azure_openai_client.extract_event_info("Invalid message")


def test_client_initialization(mock_settings):
    """Test AzureOpenAIClient initialization."""
    client = AzureOpenAIClient()
    assert client.client is not None
    assert isinstance(client.client, AsyncAzureOpenAI)


@pytest.mark.asyncio
async def test_validate_endpoint_success(azure_openai_client):
    """Test successful endpoint validation."""
    mock_response = Mock()
    mock_response.choices = [Mock()]
    mock_response.choices[0].message = Mock()
    mock_response.choices[0].message.content = '{"test": "ok"}'

    with patch.object(azure_openai_client.client.chat.completions, 'create', new_callable=AsyncMock) as mock_create:
        mock_create.return_value = mock_response

        is_valid, message = await azure_openai_client.validate_endpoint()

        assert is_valid is True
        assert "valid" in message.lower()
        mock_create.assert_called_once()


@pytest.mark.asyncio
async def test_validate_endpoint_failure_invalid_credentials(azure_openai_client):
    """Test endpoint validation failure with invalid credentials."""
    from openai import AuthenticationError
    from unittest.mock import Mock
    import httpx

    mock_response = Mock()
    mock_response.request = Mock()
    mock_response.status_code = 401
    mock_response.headers = {}

    with patch.object(azure_openai_client.client.chat.completions, 'create', new_callable=AsyncMock) as mock_create:
        mock_create.side_effect = AuthenticationError("Invalid API key", response=mock_response, body=None)

        is_valid, message = await azure_openai_client.validate_endpoint()

        assert is_valid is False
        assert "authentication" in message.lower() or "invalid" in message.lower()
        mock_create.assert_called_once()


@pytest.mark.asyncio
async def test_validate_endpoint_failure_connection_error(azure_openai_client):
    """Test endpoint validation failure with connection error."""
    from openai import APIConnectionError
    from unittest.mock import Mock
    import httpx

    mock_request = Mock(spec=httpx.Request)

    with patch.object(azure_openai_client.client.chat.completions, 'create', new_callable=AsyncMock) as mock_create:
        mock_create.side_effect = APIConnectionError(message="Connection failed", request=mock_request)

        is_valid, message = await azure_openai_client.validate_endpoint()

        assert is_valid is False
        assert "connection" in message.lower() or "unable to reach" in message.lower()
        mock_create.assert_called_once()


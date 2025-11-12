"""AI service for processing natural language commands."""

from typing import Dict, Any
from src.clients.azure_openai_client import AzureOpenAIClient
from src.utils.errors import AIProcessingError


async def extract_event_from_message(message: str) -> Dict[str, Any]:
    """Extract event information from natural language message.

    Args:
        message: Natural language message from user

    Returns:
        Dictionary with extracted event information

    Raises:
        AIProcessingError: If processing fails
    """
    ai_client = AzureOpenAIClient()
    try:
        event_info = await ai_client.extract_event_info(message)
        return event_info
    except Exception as e:
        raise AIProcessingError(f"Failed to extract event from message: {str(e)}")


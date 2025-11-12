"""WhatsApp service for sending messages."""

from typing import Dict, Any
from src.clients.waha_client import WAHAClient
from src.utils.errors import WhatsAppServiceError


async def send_whatsapp_message(
    waha_client: WAHAClient,
    chat_id: str,
    text: str,
) -> Dict[str, Any]:
    """Send message via WhatsApp.

    Args:
        waha_client: WAHA client instance
        chat_id: WhatsApp chat ID (phone number)
        text: Message text

    Returns:
        Dictionary with response data

    Raises:
        WhatsAppServiceError: If message sending fails
    """
    try:
        result = await waha_client.send_message(chat_id=chat_id, text=text)
        return result
    except Exception as e:
        raise WhatsAppServiceError(f"Failed to send WhatsApp message: {str(e)}")


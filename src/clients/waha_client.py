"""WAHA (WhatsApp HTTP API) client."""

from typing import Dict, Any
import httpx

from src.utils.config import get_settings
from src.utils.errors import WhatsAppServiceError


class WAHAClient:
    """Client for WAHA HTTP API."""

    def __init__(self) -> None:
        """Initialize WAHA client."""
        settings = get_settings()
        self.base_url = settings.waha_base_url.rstrip("/")
        self.api_key = settings.waha_api_key

        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=30.0,
            headers={
                "X-Api-Key": self.api_key,
            } if self.api_key else {},
        )

    async def send_message(
        self, chat_id: str, text: str, session: str = "default"
    ) -> Dict[str, Any]:
        """Send message via WhatsApp.

        Args:
            chat_id: WhatsApp chat ID (phone number)
            text: Message text
            session: WAHA session name (default: "default")

        Returns:
            Dictionary with response data

        Raises:
            WhatsAppServiceError: If message sending fails
        """
        payload = {
            "chatId": chat_id,
            "text": text,
            "session": session,
        }

        try:
            response = await self.client.post(
                "/api/sendText",
                json=payload,
            )
            response.raise_for_status()
            return response.json()

        except httpx.HTTPStatusError as e:
            raise WhatsAppServiceError(f"Failed to send message: {e.response.text}")
        except Exception as e:
            raise WhatsAppServiceError(f"Unexpected error sending message: {str(e)}")

    async def set_webhook(self, webhook_url: str) -> Dict[str, Any]:
        """Configure webhook URL in WAHA.

        Args:
            webhook_url: Webhook URL to receive messages

        Returns:
            Dictionary with response data

        Raises:
            WhatsAppServiceError: If webhook setup fails
        """
        payload = {
            "url": webhook_url,
        }

        try:
            response = await self.client.post(
                "/api/webhook",
                json=payload,
            )
            response.raise_for_status()
            return response.json()

        except httpx.HTTPStatusError as e:
            raise WhatsAppServiceError(f"Failed to set webhook: {e.response.text}")
        except Exception as e:
            raise WhatsAppServiceError(f"Unexpected error setting webhook: {str(e)}")


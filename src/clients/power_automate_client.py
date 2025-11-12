"""Power Automate webhook client."""

import logging
from datetime import datetime
from typing import Dict, Any, Optional
import httpx

from src.utils.config import get_settings
from src.utils.errors import CalendarServiceError

logger = logging.getLogger(__name__)


class PowerAutomateClient:
    """Client for Power Automate webhook."""

    def __init__(self) -> None:
        """Initialize Power Automate client."""
        settings = get_settings()
        self.webhook_url = settings.power_automate_webhook_url

        if not self.webhook_url:
            raise ValueError("Power Automate webhook URL is required")

        self.client = httpx.AsyncClient(
            timeout=30.0,
        )

    async def create_calendar_event(
        self,
        subject: str,
        start_time: datetime,
        end_time: datetime,
        time_zone: str,
        calendar_id: Optional[str] = None,
        description: Optional[str] = None,
        location: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Trigger Power Automate flow to create calendar event.

        Args:
            subject: Event subject/title
            start_time: Event start time
            end_time: Event end time
            time_zone: Time zone (e.g., "America/Sao_Paulo", "UTC")
            calendar_id: Calendar ID (optional, uses default if not provided)
            description: Event description (optional)
            location: Event location (optional)

        Returns:
            Dictionary with response data from Power Automate

        Raises:
            CalendarServiceError: If webhook call fails
        """
        # Convert to local time (remove timezone info) since Power Automate uses "Time zone" field
        # Power Automate expects the datetime in the specified timezone without timezone offset
        from zoneinfo import ZoneInfo
        
        # If datetime has timezone, convert to the target timezone and remove timezone info
        if start_time.tzinfo:
            target_tz = ZoneInfo(time_zone)
            start_local = start_time.astimezone(target_tz).replace(tzinfo=None)
            end_local = end_time.astimezone(target_tz).replace(tzinfo=None)
        else:
            # Already in local time
            start_local = start_time
            end_local = end_time
        
        payload = {
            "Subject": subject,
            "Start time": start_local.isoformat(),
            "End time": end_local.isoformat(),
            "Time zone": time_zone,
        }

        if calendar_id:
            payload["Calendar id"] = calendar_id

        if description:
            payload["Description"] = description

        if location:
            payload["Location"] = location

        try:
            logger.info(f"🌐 Enviando requisição para Power Automate: {self.webhook_url}")
            logger.info(f"📦 Payload: {payload}")
            
            response = await self.client.post(
                self.webhook_url,
                json=payload,
                headers={
                    "Content-Type": "application/json",
                },
            )
            
            logger.info(f"📥 Power Automate respondeu: Status {response.status_code}")
            logger.info(f"📄 Response body: {response.text[:200] if response.text else '(vazio)'}")
            
            response.raise_for_status()
            
            # Power Automate may return 202 Accepted with empty body (async execution)
            if response.status_code == 202:
                logger.info(f"✅ Power Automate aceitou a requisição (202 Accepted - execução assíncrona)")
                # Try to parse JSON even for 202 if there's content
                if response.text and response.text.strip():
                    try:
                        result = response.json()
                        logger.info(f"✅ Power Automate retornou JSON: {result}")
                        return result
                    except Exception:
                        pass
                return {"status": "accepted", "message": "Flow triggered successfully"}
            
            # Try to parse JSON if response has content
            if response.text and response.text.strip():
                try:
                    result = response.json()
                    logger.info(f"✅ Power Automate retornou: {result}")
                    
                    # Extract event ID if available (common field names)
                    event_id = (
                        result.get("id") or 
                        result.get("eventId") or 
                        result.get("event_id") or
                        result.get("outlookEventId") or
                        result.get("outlook_event_id")
                    )
                    if event_id:
                        logger.info(f"📋 ID do evento extraído: {event_id}")
                        result["id"] = event_id
                    
                    return result
                except Exception as json_error:
                    logger.warning(f"⚠️ Resposta não é JSON válido: {str(json_error)}")
                    return {"status": "success", "raw_response": response.text[:200]}
            else:
                # Empty response is also valid for 200/202
                logger.info(f"✅ Power Automate retornou resposta vazia (sucesso)")
                return {"status": "success", "message": "Flow executed successfully"}

        except httpx.HTTPStatusError as e:
            logger.error(f"❌ Erro HTTP do Power Automate: {e.response.status_code} - {e.response.text}")
            raise CalendarServiceError(
                f"Failed to trigger Power Automate flow: {e.response.text}"
            )
        except Exception as e:
            logger.error(f"❌ Erro inesperado ao chamar Power Automate: {str(e)}")
            raise CalendarServiceError(
                f"Unexpected error calling Power Automate: {str(e)}"
            )


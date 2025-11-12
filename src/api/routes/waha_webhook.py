"""WAHA webhook routes for receiving WhatsApp messages."""

import logging
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

from src.database.connection import get_db
from src.repositories.user_repository import get_user_by_whatsapp_id, create_user
from src.services.ai_service import extract_event_from_message
from src.services.power_automate_service import trigger_calendar_event_creation
from src.services.whatsapp_service import send_whatsapp_message
from src.clients.waha_client import WAHAClient
from src.repositories.event_repository import create_event
from src.utils.date_parser import parse_date_and_time
from src.utils.config import get_settings
from src.utils.errors import AIProcessingError, CalendarServiceError, WhatsAppServiceError, ValidationError
from src.utils.validators import validate_whatsapp_id, validate_event_data
from src.utils.event_validator import (
    validate_extracted_event_info,
    validate_parsed_datetime,
)
from src.utils.message_formatter import format_event_confirmation_message, format_error_message

router = APIRouter()


async def _send_error_message(
    waha_client: WAHAClient,
    from_number: str,
    error_type: str,
) -> None:
    """Send error message to user via WhatsApp.
    
    Args:
        waha_client: WAHA client instance
        from_number: WhatsApp number to send message to
        error_type: Type of error (ai, parsing, calendar, generic)
    """
    error_message = format_error_message(error_type)
    try:
        await send_whatsapp_message(waha_client, from_number, error_message)
    except Exception:
        logger.error(f"❌ Falha ao enviar mensagem de erro via WhatsApp")


def _extract_optional_field(event_info: Dict[str, Any], field: str) -> Optional[str]:
    """Extract and clean optional field from event_info.
    
    Args:
        event_info: Dictionary with event information
        field: Field name to extract
        
    Returns:
        Cleaned field value or None if not present
    """
    value = event_info.get(field)
    return value.strip() if value else None


class WAHAWebhookMessage(BaseModel):
    """WAHA webhook message model."""

    from_: str
    to: str
    text: str
    timestamp: int

    class Config:
        fields = {"from_": "from"}


@router.post("/webhook")
async def receive_whatsapp_message(
    message: Dict[str, Any],
    db: Session = Depends(get_db),
):
    """Receive WhatsApp message via WAHA webhook.

    Args:
        message: Webhook message data
        db: Database session

    Returns:
        Success response
    """
    try:
        logger.info(f"📥 Webhook recebido: {message}")
        
        # Extract payload from WAHA webhook structure
        payload = message.get("payload", {})
        
        # Extract message data from payload
        from_number = payload.get("from", "")
        text = payload.get("body", "") or payload.get("text", "") or payload.get("caption", "")
        from_me = payload.get("fromMe", False)
        has_media = payload.get("hasMedia", False)
        
        logger.info(f"📱 Mensagem de {from_number}: {text[:100] if text else '(sem texto)'} (fromMe: {from_me}, hasMedia: {has_media})")
        
        # Ignore messages sent by the bot itself (to prevent loops)
        # Check if it's a bot message (confirmation or error messages)
        is_bot_message = text and (
            text.startswith("✅") or 
            text.startswith("*Evento criado") or
            "Evento criado com sucesso" in text or
            text.startswith("Desculpe, não consegui") or
            "Desculpe, ocorreu um erro" in text
        )
        
        if from_me and is_bot_message:
            logger.info("⏭️ Ignorando mensagem do bot (fromMe=True) - prevenção de loop")
            return {"status": "ignored", "reason": "Bot message (confirmation or error)"}
        
        # Allow fromMe messages that are NOT bot messages (user sending from their own WhatsApp)
        # This allows the user to send messages from the same number connected to WAHA
        
        # Ignore messages without text (media-only messages without caption)
        if not text and not has_media:
            logger.info("⏭️ Ignorando mensagem sem texto e sem mídia")
            return {"status": "ignored", "reason": "No text or media content"}
        
        # For group messages, use participant or author instead of from
        if "@g.us" in from_number:
            participant = payload.get("participant", "")
            author = payload.get("author", "")
            # Use participant or author for group messages
            if participant:
                from_number = participant.split("@")[0] if "@" in participant else participant
            elif author:
                from_number = author.split(":")[0].split("@")[0] if ":" in author else author.split("@")[0] if "@" in author else author
            logger.info(f"📱 Mensagem de grupo, usando remetente: {from_number}")

        if not from_number:
            logger.warning(f"⚠️ Campo 'from' faltando após processamento")
            return {"status": "ignored", "reason": "Missing from field"}

        if not text:
            logger.warning(f"⚠️ Mensagem sem texto (pode ser apenas mídia)")
            return {"status": "ignored", "reason": "No text content"}

        # TEST MODE: Accept only messages from specific numbers/IDs
        # TODO: Remove this restriction in production
        ALLOWED_TEST_NUMBERS = [
            "5511964112756",  # Your WhatsApp number for testing
            "137825601253522@lid",  # Your WhatsApp ID for testing
        ]
        
        # Check if message is from allowed number/ID
        is_allowed = False
        for allowed in ALLOWED_TEST_NUMBERS:
            if from_number == allowed or from_number.endswith(f"@{allowed}") or from_number.startswith(f"{allowed}@"):
                is_allowed = True
                logger.info(f"✅ Mensagem permitida: {from_number} corresponde a {allowed}")
                break
        
        if not is_allowed:
            logger.info(f"⏭️ Ignorando mensagem de {from_number} (modo teste: apenas {', '.join(ALLOWED_TEST_NUMBERS)})")
            return {"status": "ignored", "reason": "Test mode: only allowed numbers"}
        
        logger.info(f"✅ Mensagem aprovada para processamento: {from_number}")

        # Create WAHA client once for reuse throughout the function
        waha_client = WAHAClient()

        # Validate WhatsApp ID (skip validation for @lid format IDs)
        try:
            # Extract numeric part for validation if it contains @
            numeric_part = from_number.split("@")[0] if "@" in from_number else from_number
            logger.info(f"🔍 Validando ID WhatsApp: {numeric_part}")
            validate_whatsapp_id(numeric_part)
            logger.info(f"✅ ID WhatsApp validado com sucesso")
        except Exception as e:
            logger.error(f"❌ Erro na validação do WhatsApp ID: {str(e)}")
            return {"status": "error", "message": str(e)}

        # Get or create user
        logger.info(f"👤 Buscando/criando usuário para {from_number}...")
        user = get_user_by_whatsapp_id(db, from_number)
        if not user:
            logger.info(f"➕ Criando novo usuário para {from_number}")
            user = create_user(
                db,
                whatsapp_id=from_number,
                phone_number=from_number,
                name=None,
            )
            logger.info(f"✅ Usuário criado: ID {user.id}")
        else:
            logger.info(f"✅ Usuário encontrado: ID {user.id}")

        # Extract event information using AI
        try:
            logger.info(f"🤖 Processando mensagem com IA...")
            logger.info(f"📝 Texto da mensagem: {text}")
            event_info = await extract_event_from_message(text)
            logger.info(f"✅ IA extraiu: {event_info}")
        except AIProcessingError as e:
            logger.error(f"❌ Erro ao processar com IA: {str(e)}")
            await _send_error_message(waha_client, from_number, "ai")
            return {"status": "error", "message": str(e)}

        # Validate extracted event information (format, values, etc.)
        is_valid, validation_error = validate_extracted_event_info(event_info)
        if not is_valid:
            logger.warning(f"⚠️ Validação falhou: {validation_error}")
            logger.info(f"⏭️ Não será criado evento - dados inválidos")
            await _send_error_message(waha_client, from_number, "ai")
            return {"status": "error", "message": validation_error}
        
        # Extract validated fields
        title = event_info.get("title", "").strip()
        date_str = event_info.get("date", "").strip()
        time_str = event_info.get("time", "").strip()

        # Parse date and time
        try:
            settings = get_settings()
            
            logger.info(f"📅 Parseando data e hora: date={date_str}, time={time_str}")
            start_time, end_time = parse_date_and_time(
                date_str,
                time_str,
                timezone_str=settings.power_automate_timezone,
            )
            logger.info(f"✅ Data/hora parseadas: start={start_time} (timezone: {start_time.tzinfo}), end={end_time} (timezone: {end_time.tzinfo})")
        except Exception as e:
            logger.error(f"❌ Erro ao parsear data/hora: {str(e)}")
            logger.info(f"⏭️ Não será criado evento - erro no parsing")
            await _send_error_message(waha_client, from_number, "parsing")
            return {"status": "error", "message": f"Date/time parsing failed: {str(e)}"}
        
        # Validate parsed datetimes
        is_valid, validation_error = validate_parsed_datetime(start_time, end_time)
        if not is_valid:
            logger.warning(f"⚠️ Validação de datetime falhou: {validation_error}")
            logger.info(f"⏭️ Não será criado evento - datetime inválido")
            await _send_error_message(waha_client, from_number, "parsing")
            return {"status": "error", "message": validation_error}

        # Final validation before calling Power Automate
        # Use validate_event_data() to ensure all constraints are met
        description = _extract_optional_field(event_info, "description")
        location = _extract_optional_field(event_info, "location")
        
        try:
            validate_event_data(
                title=title,
                start_time=start_time,
                end_time=end_time,
                description=description,
            )
            logger.info(f"✅ Validação final passou: título={len(title)} chars, start={start_time}, end={end_time}")
        except ValidationError as e:
            logger.warning(f"⚠️ Validação final falhou: {str(e)}")
            logger.info(f"⏭️ Não será criado evento - validação final falhou")
            await _send_error_message(waha_client, from_number, "parsing")
            return {"status": "error", "message": str(e)}
        
        # Trigger Power Automate flow to create event in Outlook Calendar
        # Note: Power Automate doesn't require pre-authentication, the flow handles authentication
        # At this point, all validations have passed
        try:
            logger.info(f"🔄 Chamando Power Automate para criar evento...")
            logger.info(f"📤 Payload Power Automate: subject={title}, start={start_time}, end={end_time}, description={description}, location={location}")
            
            power_automate_response = await trigger_calendar_event_creation(
                subject=title,
                start_time=start_time,
                end_time=end_time,
                description=description,
                location=location,
            )
            
            logger.info(f"✅ Power Automate respondeu: {power_automate_response}")
            
        except CalendarServiceError as e:
            logger.error(f"❌ Erro ao chamar Power Automate: {str(e)}")
            await _send_error_message(waha_client, from_number, "calendar")
            return {"status": "error", "message": str(e)}

        # Save event to database
        # Power Automate returns the Outlook event ID in the response
        outlook_event_id = power_automate_response.get("id") if power_automate_response else None
        db_event = None
        try:
            logger.info(f"💾 Salvando evento no banco de dados...")
            db_event = create_event(
                db,
                user_id=user.id,
                title=title,
                start_time=start_time,
                end_time=end_time,
                description=description,
                location=location,
                outlook_event_id=outlook_event_id,
            )
            logger.info(f"✅ Evento salvo no banco: ID {db_event.id}, Outlook ID: {outlook_event_id}")
        except Exception as e:
            # Event was created in Outlook but failed to save in DB
            # Log error but don't fail the request
            logger.error(f"❌ Falha ao salvar evento no banco de dados: {str(e)}")

        # Send confirmation message via WhatsApp
        try:
            logger.info(f"📤 Enviando mensagem de confirmação para {from_number}...")
            confirmation_message = format_event_confirmation_message(
                title=title,
                start_time=start_time,
                end_time=end_time,
                description=description,
                location=location,
            )
            
            await send_whatsapp_message(waha_client, from_number, confirmation_message)
            logger.info(f"✅ Mensagem de confirmação enviada com sucesso")
        except Exception as e:
            logger.error(f"❌ Falha ao enviar mensagem de confirmação: {str(e)}")
            # Don't fail the request if confirmation message fails

        # Return success response
        logger.info(f"✅ Webhook processado com sucesso. Event ID: {outlook_event_id}, DB Event ID: {db_event.id if db_event else None}")
        return {"status": "success", "event_id": outlook_event_id, "db_event_id": db_event.id if db_event else None}

    except Exception as e:
        logger.error(f"❌ Erro ao processar webhook: {str(e)}", exc_info=True)
        return {"status": "error", "message": f"Unexpected error: {str(e)}"}


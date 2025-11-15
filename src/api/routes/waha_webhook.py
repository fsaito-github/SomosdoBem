"""WAHA webhook routes for receiving WhatsApp messages."""

import logging
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from typing import Dict, Any, Optional
from collections import deque
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

# Track processed message IDs to prevent duplicate processing
# Store message IDs with timestamp, cleanup old entries periodically
_processed_message_ids: deque = deque(maxlen=1000)  # Keep last 1000 message IDs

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


def _extract_required_field(event_info: Dict[str, Any], field: str, default: str = "") -> str:
    """Extract and clean required field from event_info.
    
    Args:
        event_info: Dictionary with event information
        field: Field name to extract
        default: Default value if field is not present
        
    Returns:
        Cleaned field value (never None)
    """
    value = event_info.get(field, default)
    return value.strip() if value else default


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
        
        # Extract message ID to prevent duplicate processing
        message_id = payload.get("id", "")
        if message_id:
            # Check if this message was already processed
            if message_id in _processed_message_ids:
                logger.info(f"⏭️ Ignorando mensagem duplicada (ID já processado: {message_id})")
                return {"status": "ignored", "reason": "Duplicate message ID"}
            # Add to processed messages
            _processed_message_ids.append(message_id)
        
        # Extract message data from payload
        from_number = payload.get("from", "")
        text = payload.get("body", "") or payload.get("text", "") or payload.get("caption", "")
        from_me = payload.get("fromMe", False)
        has_media = payload.get("hasMedia", False)
        
        logger.info(f"📱 Mensagem de {from_number}: {text[:100] if text else '(sem texto)'} (fromMe: {from_me}, hasMedia: {has_media}, ID: {message_id})")
        
        # Ignore messages sent by the bot itself (to prevent loops)
        # Check if it's a bot message (confirmation or error messages)
        is_bot_message = text and (
            text.startswith("✅") or 
            text.startswith("*Evento criado") or
            "Evento criado com sucesso" in text or
            text.startswith("Desculpe, não consegui") or
            "Desculpe, ocorreu um erro" in text
        )
        
        # Ignore bot messages (fromMe=True means sent by our bot via API)
        # Also check source to be more robust
        source = payload.get("source", "")
        if (from_me or source == "api") and is_bot_message:
            logger.info(f"⏭️ Ignorando mensagem do bot (fromMe={from_me}, source={source}) - prevenção de loop")
            return {"status": "ignored", "reason": "Bot message (confirmation or error)"}
        
        # Allow fromMe messages that are NOT bot messages (user sending from their own WhatsApp)
        # This allows the user to send messages from the same number connected to WAHA
        
        # Ignore messages without text (media-only messages without caption)
        if not text and not has_media:
            logger.info("⏭️ Ignorando mensagem sem texto e sem mídia")
            return {"status": "ignored", "reason": "No text or media content"}
        
        # TEST MODE: Accept only messages from specific numbers/IDs or groups
        # TODO: Remove this restriction in production
        ALLOWED_TEST_NUMBERS = [
            "5511964112756",  # Your WhatsApp number for testing
            "137825601253522@lid",  # Your WhatsApp ID for testing
            "5519992055130",  # +55 19 99205-5130
        ]
        ALLOWED_TEST_GROUPS = [
            "120363422582210706@g.us",  # WhatsApp group ID for testing
        ]
        
        # For group messages, use participant or author instead of from
        group_id = None
        whatsapp_id_for_message = from_number  # Keep original format for sending messages
        if "@g.us" in from_number:
            group_id = from_number  # Store original group ID
            participant = payload.get("participant", "")
            author = payload.get("author", "")
            # Use participant or author for group messages
            if participant:
                whatsapp_id_for_message = participant  # Keep full format with suffix (e.g., @lid)
                from_number = participant.split("@")[0] if "@" in participant else participant
            elif author:
                whatsapp_id_for_message = author  # Keep full format
                from_number = author.split(":")[0].split("@")[0] if ":" in author else author.split("@")[0] if "@" in author else author
            logger.info(f"📱 Mensagem de grupo {group_id}, usando remetente: {from_number} (ID completo para envio: {whatsapp_id_for_message})")

        # Extract SenderAlt from _data if available (for @lid format numbers)
        sender_alt = None
        if "@lid" in from_number:
            _data = payload.get("_data", {})
            info = _data.get("Info", {})
            sender_alt = info.get("SenderAlt", "")
            if sender_alt:
                # Extract numeric part from SenderAlt (format: 5519992055130@s.whatsapp.net)
                sender_alt_number = sender_alt.split("@")[0] if "@" in sender_alt else sender_alt
                logger.info(f"📱 Número alternativo encontrado (SenderAlt): {sender_alt_number}")

        if not from_number:
            logger.warning(f"⚠️ Campo 'from' faltando após processamento")
            return {"status": "ignored", "reason": "Missing from field"}

        if not text:
            logger.warning(f"⚠️ Mensagem sem texto (pode ser apenas mídia)")
            return {"status": "ignored", "reason": "No text content"}
        
        # Check if message is from allowed number/ID or allowed group
        is_allowed = False
        
        # Check if group is allowed (for group messages)
        if group_id:
            for allowed_group in ALLOWED_TEST_GROUPS:
                if group_id == allowed_group:
                    is_allowed = True
                    logger.info(f"✅ Mensagem permitida: grupo {group_id} está na lista permitida")
                    break
        
        # Check if participant/number is allowed
        if not is_allowed:
            for allowed in ALLOWED_TEST_NUMBERS:
                # Check direct match
                if from_number == allowed or from_number.endswith(f"@{allowed}") or from_number.startswith(f"{allowed}@"):
                    is_allowed = True
                    logger.info(f"✅ Mensagem permitida: {from_number} corresponde a {allowed}")
                    break
                # Check SenderAlt if available (for @lid format)
                if sender_alt:
                    sender_alt_number = sender_alt.split("@")[0] if "@" in sender_alt else sender_alt
                    if sender_alt_number == allowed:
                        is_allowed = True
                        logger.info(f"✅ Mensagem permitida: SenderAlt {sender_alt_number} corresponde a {allowed}")
                        break
        
        if not is_allowed:
            logger.info(f"⏭️ Ignorando mensagem de {from_number} (grupo: {group_id if group_id else 'N/A'}) (modo teste: apenas {', '.join(ALLOWED_TEST_NUMBERS + ALLOWED_TEST_GROUPS)})")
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
            await _send_error_message(waha_client, whatsapp_id_for_message, "ai")
            return {"status": "error", "message": str(e)}

        # Validate extracted event information (format, values, etc.)
        is_valid, validation_error = validate_extracted_event_info(event_info)
        if not is_valid:
            logger.warning(f"⚠️ Validação falhou: {validation_error}")
            logger.info(f"⏭️ Não será criado evento - dados inválidos")
            await _send_error_message(waha_client, whatsapp_id_for_message, "ai")
            return {"status": "error", "message": validation_error}
        
        # Extract validated fields
        title = _extract_required_field(event_info, "title")
        date_str = _extract_required_field(event_info, "date")
        time_str = _extract_required_field(event_info, "time")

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
            await _send_error_message(waha_client, whatsapp_id_for_message, "parsing")
            return {"status": "error", "message": f"Date/time parsing failed: {str(e)}"}
        
        # Validate parsed datetimes
        is_valid, validation_error = validate_parsed_datetime(start_time, end_time)
        if not is_valid:
            logger.warning(f"⚠️ Validação de datetime falhou: {validation_error}")
            logger.info(f"⏭️ Não será criado evento - datetime inválido")
            await _send_error_message(waha_client, whatsapp_id_for_message, "parsing")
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
            await _send_error_message(waha_client, whatsapp_id_for_message, "parsing")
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
            await _send_error_message(waha_client, whatsapp_id_for_message, "calendar")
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
            # Use whatsapp_id_for_message which keeps the full format (e.g., with @lid suffix) for group messages
            logger.info(f"📤 Enviando mensagem de confirmação para {whatsapp_id_for_message}...")
            confirmation_message = format_event_confirmation_message(
                title=title,
                start_time=start_time,
                end_time=end_time,
                description=description,
                location=location,
            )
            
            await send_whatsapp_message(waha_client, whatsapp_id_for_message, confirmation_message)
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


"""Power Platform webhook routes for receiving Outlook calendar events."""

import logging
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session
from typing import Dict, Any, List, Optional
import json
from datetime import datetime
from zoneinfo import ZoneInfo

logger = logging.getLogger(__name__)

from src.database.connection import get_db
from src.repositories.user_repository import get_user_by_id, get_user_by_email, create_user
from src.repositories.event_repository import create_event, get_event_by_outlook_id
from src.utils.config import get_settings
from src.utils.errors import RepositoryError, WhatsAppServiceError
from src.services.whatsapp_service import send_whatsapp_message
from src.clients.waha_client import WAHAClient
from src.utils.message_formatter import format_outlook_event_notification, format_outlook_events_consolidated_notification

router = APIRouter()


def parse_iso_datetime(datetime_str: str, timezone_str: str = "America/Sao_Paulo") -> datetime:
    """Parse ISO datetime string to datetime object with timezone.
    
    Converts UTC datetimes to the target timezone (default: America/Sao_Paulo, GMT-3).
    
    Args:
        datetime_str: ISO format datetime string (e.g., "2024-01-15T10:00:00" or "2024-01-15T10:00:00+00:00")
        timezone_str: Target timezone to convert to (default: America/Sao_Paulo)
    
    Returns:
        Datetime object with timezone info, converted to target timezone
    
    Raises:
        ValueError: If datetime string cannot be parsed
    """
    try:
        # Target timezone
        target_tz = ZoneInfo(timezone_str)
        
        # Try parsing with timezone info first
        if "T" in datetime_str:
            # ISO format with or without timezone
            if datetime_str.endswith("Z"):
                # UTC timezone - convert to target timezone
                dt = datetime.fromisoformat(datetime_str.replace("Z", "+00:00"))
                dt_converted = dt.astimezone(target_tz)
                logger.debug(f"🔄 Convertendo datetime UTC (Z) para {timezone_str}: {dt} -> {dt_converted}")
                dt = dt_converted
            elif "+" in datetime_str or (datetime_str.count("-") > 2 and ":" in datetime_str[-6:]):
                # Has timezone offset - parse and convert to target timezone
                dt = datetime.fromisoformat(datetime_str)
                original_tz = dt.tzinfo
                dt_converted = dt.astimezone(target_tz)
                logger.debug(f"🔄 Convertendo datetime com timezone {original_tz} para {timezone_str}: {dt} -> {dt_converted}")
                dt = dt_converted
            else:
                # No timezone, assume UTC and convert to target timezone
                dt = datetime.fromisoformat(datetime_str)
                utc_tz = ZoneInfo("UTC")
                dt = dt.replace(tzinfo=utc_tz)
                dt_converted = dt.astimezone(target_tz)
                logger.debug(f"🔄 Assumindo UTC e convertendo para {timezone_str}: {dt} -> {dt_converted}")
                dt = dt_converted
        else:
            # Just date, assume start of day in UTC, then convert to target timezone
            dt = datetime.fromisoformat(datetime_str)
            utc_tz = ZoneInfo("UTC")
            dt = dt.replace(tzinfo=utc_tz)
            dt_converted = dt.astimezone(target_tz)
            logger.debug(f"🔄 Convertendo data (assumindo UTC) para {timezone_str}: {dt} -> {dt_converted}")
            dt = dt_converted
        
        return dt
    except Exception as e:
        logger.error(f"❌ Erro ao parsear datetime '{datetime_str}': {str(e)}")
        raise ValueError(f"Failed to parse datetime '{datetime_str}': {str(e)}")


class PowerPlatformEvent(BaseModel):
    """Model for a single event from Power Platform."""
    
    title: Optional[str] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    description: Optional[str] = None
    location: Optional[str] = None
    outlook_event_id: Optional[str] = None
    # Allow extra fields for flexibility during initial development
    class Config:
        extra = "allow"


class OutlookEventRaw(BaseModel):
    """Model for raw Outlook event from Power Platform."""
    
    subject: Optional[str] = None
    start: Optional[str] = None
    end: Optional[str] = None
    startWithTimeZone: Optional[str] = None
    endWithTimeZone: Optional[str] = None
    body: Optional[str] = None
    location: Optional[str] = None
    id: Optional[str] = None
    organizer: Optional[str] = None
    timeZone: Optional[str] = None
    # Allow extra fields for flexibility
    class Config:
        extra = "allow"


class PowerPlatformPayload(BaseModel):
    """Model for Power Platform webhook payload."""
    
    user_id: Optional[int] = None
    events: Optional[List[PowerPlatformEvent]] = None
    # Allow extra fields for flexibility during initial development
    class Config:
        extra = "allow"


def _map_outlook_event_to_internal(outlook_event: OutlookEventRaw) -> Dict[str, Any]:
    """Map Outlook event format to internal format.
    
    Args:
        outlook_event: Raw Outlook event from Power Platform
    
    Returns:
        Dictionary with mapped event data
    """
    # Prefer timezone-aware datetime, fallback to naive
    start_time_str = outlook_event.startWithTimeZone or outlook_event.start
    end_time_str = outlook_event.endWithTimeZone or outlook_event.end
    
    return {
        "title": outlook_event.subject or "Sem título",
        "start_time": start_time_str,
        "end_time": end_time_str,
        "description": outlook_event.body if outlook_event.body else None,
        "location": outlook_event.location if outlook_event.location else None,
        "outlook_event_id": outlook_event.id,
        "organizer": outlook_event.organizer,
    }


@router.post("/events")
async def receive_power_platform_events(
    request: Request,
    db: Session = Depends(get_db),
    user_id: Optional[int] = Query(None, description="User ID (can be provided as query parameter)"),
):
    """Receive Outlook calendar events from Power Platform.
    
    This endpoint receives events captured by Power Platform from Outlook calendar,
    saves them to the database, and will later send notifications via WhatsApp.
    
    Supports two formats:
    1. Array of Outlook events directly (Power Platform format)
    2. Object with user_id and events (original format)
    
    Args:
        body: Webhook payload from Power Platform (flexible structure)
        db: Database session
    
    Returns:
        Success response with status and saved events count
    """
    try:
        logger.info(f"📥 Power Platform webhook recebido")
        logger.info(f"🔗 Request URL: {request.url}")
        logger.info(f"🔗 Query params: {dict(request.query_params)}")
        logger.info(f"📋 Headers: {dict(request.headers)}")
        
        # Parse body as JSON
        try:
            body = await request.json()
            logger.info(f"✅ JSON parseado com sucesso")
        except Exception as e:
            logger.error(f"❌ Erro ao parsear JSON: {str(e)}")
            raise HTTPException(status_code=400, detail=f"Invalid JSON: {str(e)}")
        
        logger.info(f"📦 Tipo do body: {type(body)}")
        logger.debug(f"📦 Estrutura completa do body: {body}")
        
        # Determine format: array or object
        outlook_events_raw = []
        
        if isinstance(body, list):
            # Format 1: Array of events directly from Power Platform
            logger.info(f"✅ Formato detectado: Array direto de eventos ({len(body)} eventos)")
            outlook_events_raw = body
            # user_id should come from query parameter
            if not user_id:
                logger.warning("⚠️ user_id não fornecido. Tentando obter do primeiro evento (organizer)")
        elif isinstance(body, dict):
            # Format 2: Object with user_id and events
            if "user_id" in body:
                user_id = body.get("user_id") or user_id  # Query param takes precedence
                logger.info(f"✅ Formato detectado: Objeto com user_id={user_id}")
            
            if "events" in body and isinstance(body["events"], list):
                # Convert to OutlookEventRaw format if needed
                for event in body["events"]:
                    if isinstance(event, dict):
                        # Check if it's already in Outlook format
                        if "subject" in event or "start" in event:
                            outlook_events_raw.append(event)
                        else:
                            # Convert from our internal format
                            outlook_events_raw.append({
                                "subject": event.get("title"),
                                "start": event.get("start_time"),
                                "end": event.get("end_time"),
                                "startWithTimeZone": event.get("start_time"),
                                "endWithTimeZone": event.get("end_time"),
                                "body": event.get("description"),
                                "location": event.get("location"),
                                "id": event.get("outlook_event_id"),
                                "organizer": None,
                            })
        
        if not outlook_events_raw:
            logger.warning("⚠️ Nenhum evento encontrado no payload")
            return {
                "status": "success",
                "message": "No events to process",
                "events_received": 0,
                "events_saved": 0,
            }
        
        logger.info(f"📋 Total de eventos recebidos: {len(outlook_events_raw)}")
        
        # Get timezone from settings
        settings = get_settings()
        timezone_str = settings.power_automate_timezone
        logger.info(f"🌍 Timezone configurado: {timezone_str}")
        
        # Process events
        saved_events = []
        errors = []
        user = None
        waha_client = None  # Initialize WAHA client lazily
        processed_events_for_notification = []  # Store events for consolidated notification
        logger.info(f"🚀 Iniciando processamento de {len(outlook_events_raw)} evento(s)")
        
        for idx, event_raw in enumerate(outlook_events_raw):
            try:
                # Parse as OutlookEventRaw
                outlook_event = OutlookEventRaw(**event_raw) if isinstance(event_raw, dict) else event_raw
                
                # Map to internal format
                event_data = _map_outlook_event_to_internal(outlook_event)
                
                logger.info(f"📅 Processando evento {idx + 1}: subject={event_data['title']}, start={event_data['start_time']}, end={event_data['end_time']}")
                
                # Identify user if not already identified (only on first iteration)
                if not user:
                    if user_id:
                        user = get_user_by_id(db, user_id)
                        if user:
                            logger.info(f"👤 Usuário encontrado por user_id: {user.whatsapp_id}")
                    elif event_data.get("organizer"):
                        # Try to find user by email (organizer)
                        organizer_email = event_data.get("organizer", "").strip()
                        logger.info(f"🔍 Tentando encontrar usuário pelo organizer email: {organizer_email}")
                        user = get_user_by_email(db, organizer_email)
                        if user:
                            logger.info(f"👤 Usuário encontrado por email: {user.whatsapp_id} (ID: {user.id})")
                        else:
                            # Create user automatically if not found
                            logger.info(f"➕ Usuário não encontrado. Criando automaticamente com email: {organizer_email}")
                            try:
                                # Generate identifiers that fit database constraints
                                # whatsapp_id: max 50 chars (email should fit, but truncate if needed)
                                # phone_number: max 20 chars (use hash-based identifier)
                                # email: max 255 chars (email should fit)
                                
                                # Use absolute value of hash to avoid negative numbers
                                email_hash = str(abs(hash(organizer_email)))[:15]  # First 15 digits of hash
                                phone_number = f"PP{email_hash}"  # PP = Power Platform prefix, max 17 chars
                                
                                # Truncate whatsapp_id if needed (max 50 chars)
                                whatsapp_id = organizer_email[:50]
                                
                                user = create_user(
                                    db=db,
                                    whatsapp_id=whatsapp_id,
                                    phone_number=phone_number,
                                    name=None,
                                )
                                # Update email after creation
                                from src.repositories.user_repository import update_user
                                user = update_user(db, user.id, email=organizer_email)
                                logger.info(f"✅ Usuário criado automaticamente: ID={user.id}, email={user.email}, whatsapp_id={user.whatsapp_id}")
                            except Exception as e:
                                logger.error(f"❌ Erro ao criar usuário automaticamente: {str(e)}")
                                raise ValueError(f"Failed to create user automatically: {str(e)}")
                
                if not user:
                    error_msg = "User not found and could not be created automatically. "
                    if event_data.get("organizer"):
                        error_msg += f"Organizer email: {event_data.get('organizer')}. "
                    error_msg += "Please provide user_id as query parameter (e.g., ?user_id=1)."
                    raise ValueError(error_msg)
                
                # Parse datetimes
                if not event_data["start_time"] or not event_data["end_time"]:
                    raise ValueError("start_time and end_time are required")
                
                logger.debug(f"🕐 Parseando horários - start: {event_data['start_time']}, end: {event_data['end_time']}")
                start_time = parse_iso_datetime(event_data["start_time"], timezone_str)
                end_time = parse_iso_datetime(event_data["end_time"], timezone_str)
                logger.info(f"🕐 Horários convertidos para {timezone_str} - start: {start_time}, end: {end_time}")
                
                # Validate title
                if not event_data["title"]:
                    raise ValueError("title is required")
                
                # Check if event already exists (by outlook_event_id)
                db_event = None
                if event_data.get("outlook_event_id"):
                    existing_event = get_event_by_outlook_id(db, event_data["outlook_event_id"])
                    if existing_event:
                        logger.info(f"ℹ️ Evento já existe no banco: ID={existing_event.id}, outlook_id={event_data['outlook_event_id']}")
                        db_event = existing_event
                
                # Save event to database if it doesn't exist
                if not db_event:
                    db_event = create_event(
                        db=db,
                        user_id=user.id,
                        title=event_data["title"],
                        start_time=start_time,
                        end_time=end_time,
                        description=event_data["description"],
                        location=event_data["location"],
                        outlook_event_id=event_data["outlook_event_id"],
                    )
                    logger.info(f"✅ Evento salvo: ID={db_event.id}, title={db_event.title}")
                else:
                    logger.info(f"ℹ️ Usando evento existente: ID={db_event.id}, title={db_event.title}")
                
                saved_events.append(db_event.id)
                
                # Store event data for consolidated notification
                processed_events_for_notification.append({
                    "title": event_data["title"],
                    "start_time": start_time,
                    "end_time": end_time,
                    "description": event_data["description"],
                    "location": event_data["location"],
                })
                
            except Exception as e:
                error_msg = f"Erro ao processar evento {idx + 1}: {str(e)}"
                logger.error(f"❌ {error_msg}")
                errors.append(error_msg)
        
        # Send consolidated WhatsApp notification for all processed events
        # Power Platform notifications are always sent to the configured WhatsApp group
        logger.info(f"📨 Verificando necessidade de enviar notificações - eventos processados: {len(processed_events_for_notification)}")
        if processed_events_for_notification:
            try:
                # Initialize WAHA client if not already done
                if waha_client is None:
                    logger.debug("🔧 Inicializando cliente WAHA...")
                    waha_client = WAHAClient()
                    logger.debug("✅ Cliente WAHA inicializado")
                
                # Power Platform always sends to the configured WhatsApp group
                whatsapp_group_id = settings.power_platform_whatsapp_group_id
                
                if not whatsapp_group_id:
                    logger.error(f"❌ POWER_PLATFORM_WHATSAPP_GROUP_ID não configurado no .env. Configure o ID do grupo do WhatsApp para receber notificações do Power Platform.")
                    errors.append("POWER_PLATFORM_WHATSAPP_GROUP_ID não configurado")
                else:
                    # Format consolidated notification message
                    notification_message = format_outlook_events_consolidated_notification(
                        events=processed_events_for_notification
                    )
                    
                    # Send consolidated message via WhatsApp to the group
                    logger.info(f"📤 Enviando notificação consolidada via WhatsApp para o grupo {whatsapp_group_id} ({len(processed_events_for_notification)} eventos)...")
                    await send_whatsapp_message(
                        waha_client=waha_client,
                        chat_id=whatsapp_group_id,
                        text=notification_message,
                    )
                    logger.info(f"✅ Notificação consolidada enviada com sucesso para o grupo {whatsapp_group_id}")
                    
            except WhatsAppServiceError as e:
                logger.error(f"❌ Erro ao enviar notificação consolidada via WhatsApp: {str(e)}")
                # Don't fail the request if WhatsApp fails
                errors.append(f"Falha ao enviar notificação WhatsApp: {str(e)}")
            except Exception as e:
                logger.error(f"❌ Erro inesperado ao enviar notificação consolidada via WhatsApp: {str(e)}")
                # Don't fail the request if WhatsApp fails
                errors.append(f"Falha ao enviar notificação WhatsApp: {str(e)}")
        
        # Log final summary
        logger.info(f"✅ Processamento concluído - Eventos recebidos: {len(outlook_events_raw)}, Salvos: {len(saved_events)}, Notificações: {len(processed_events_for_notification) if processed_events_for_notification else 0}, Erros: {len(errors)}")
        if errors:
            logger.warning(f"⚠️ Erros durante processamento: {errors}")
        
        return {
            "status": "success",
            "message": f"Processed {len(saved_events)} events successfully",
            "user_id": user.id if user else None,
            "events_received": len(outlook_events_raw),
            "events_saved": len(saved_events),
            "saved_event_ids": saved_events,
            "notifications_sent": len(processed_events_for_notification) if processed_events_for_notification else 0,
            "errors": errors if errors else None,
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Erro ao processar webhook do Power Platform: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error processing webhook: {str(e)}")


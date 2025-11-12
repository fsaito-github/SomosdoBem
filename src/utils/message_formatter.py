"""Message formatting utilities for WhatsApp responses."""

from datetime import datetime
from typing import Optional


def format_event_confirmation_message(
    title: str,
    start_time: datetime,
    end_time: datetime,
    description: Optional[str] = None,
    location: Optional[str] = None,
) -> str:
    """Format confirmation message for event creation.

    Args:
        title: Event title
        start_time: Event start time
        end_time: Event end time
        description: Event description (optional)
        location: Event location (optional)

    Returns:
        Formatted confirmation message in Portuguese
    """
    # Format date and time in Brazilian format
    date_str = start_time.strftime("%d/%m/%Y")
    start_time_str = start_time.strftime("%H:%M")
    end_time_str = end_time.strftime("%H:%M")
    
    # Calculate duration
    duration = end_time - start_time
    hours = duration.seconds // 3600
    minutes = (duration.seconds % 3600) // 60
    
    if hours > 0 and minutes > 0:
        duration_str = f"{hours}h {minutes}min"
    elif hours > 0:
        duration_str = f"{hours}h"
    else:
        duration_str = f"{minutes}min"
    
    # Build message
    message = f"✅ *Evento criado com sucesso!*\n\n"
    message += f"📅 *{title}*\n"
    message += f"📆 {date_str} às {start_time_str}\n"
    message += f"⏰ Duração: {duration_str}\n"
    
    if location:
        message += f"📍 {location}\n"
    
    if description:
        # Truncate description if too long
        desc = description[:100] + "..." if len(description) > 100 else description
        message += f"\n📝 {desc}\n"
    
    message += f"\nO evento foi adicionado ao seu calendário Outlook."
    
    return message


def format_error_message(error_type: str = "generic") -> str:
    """Format error message for WhatsApp.

    Args:
        error_type: Type of error (generic, parsing, calendar, ai)

    Returns:
        Formatted error message in Portuguese
    """
    messages = {
        "generic": "Desculpe, ocorreu um erro ao processar sua solicitação. Por favor, tente novamente.",
        "parsing": "Desculpe, não consegui entender a data ou hora. Por favor, tente novamente com um formato mais claro.",
        "calendar": "Desculpe, não consegui criar o evento no calendário. Por favor, tente novamente.",
        "ai": "Desculpe, não consegui entender sua mensagem. Por favor, tente novamente com mais detalhes.",
    }
    
    return messages.get(error_type, messages["generic"])


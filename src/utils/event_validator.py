"""Event validation utilities for extracted AI data."""

import re
from datetime import datetime
from typing import Tuple, Optional

from src.utils.errors import ValidationError


def validate_date_format(date_str: str) -> Tuple[bool, Optional[str]]:
    """Validate date format YYYY-MM-DD and values.
    
    Args:
        date_str: Date string to validate
        
    Returns:
        Tuple[bool, Optional[str]]: (is_valid, error_message)
    """
    if not date_str or not date_str.strip():
        return False, "Data é obrigatória"
    
    date_str = date_str.strip()
    
    # Validate format YYYY-MM-DD
    if not re.match(r'^\d{4}-\d{2}-\d{2}$', date_str):
        return False, f"Formato de data inválido: {date_str}. Use YYYY-MM-DD (ex: 2025-11-13)"
    
    # Validate values
    try:
        parsed_date = datetime.strptime(date_str, '%Y-%m-%d')
        
        # Check if date is reasonable (not too old or too far in future)
        current_year = datetime.now().year
        year = parsed_date.year
        
        if year < 2020:
            return False, f"Data muito antiga: {date_str}. Use uma data a partir de 2020"
        
        if year > current_year + 5:
            return False, f"Data muito futura: {date_str}. Use uma data até {current_year + 5}"
        
        return True, None
    except ValueError as e:
        return False, f"Data inválida: {date_str}. {str(e)}"


def validate_time_format(time_str: str) -> Tuple[bool, Optional[str]]:
    """Validate time format HH:MM and values.
    
    Args:
        time_str: Time string to validate
        
    Returns:
        Tuple[bool, Optional[str]]: (is_valid, error_message)
    """
    if not time_str or not time_str.strip():
        return False, "Hora é obrigatória"
    
    time_str = time_str.strip()
    
    # Validate format HH:MM
    if not re.match(r'^\d{2}:\d{2}$', time_str):
        return False, f"Formato de hora inválido: {time_str}. Use HH:MM (ex: 10:00, 14:30)"
    
    # Validate values
    try:
        hour, minute = map(int, time_str.split(':'))
        
        if hour < 0 or hour > 23:
            return False, f"Hora inválida: {hour}. Use valores entre 00 e 23"
        
        if minute < 0 or minute > 59:
            return False, f"Minuto inválido: {minute}. Use valores entre 00 e 59"
        
        return True, None
    except (ValueError, AttributeError) as e:
        return False, f"Hora inválida: {time_str}. {str(e)}"


def validate_title(title: str) -> Tuple[bool, Optional[str]]:
    """Validate event title.
    
    Args:
        title: Title string to validate
        
    Returns:
        Tuple[bool, Optional[str]]: (is_valid, error_message)
    """
    if not title or not title.strip():
        return False, "Título do evento é obrigatório"
    
    title = title.strip()
    
    # Minimum length
    if len(title) < 2:
        return False, f"Título muito curto: '{title}'. Use pelo menos 2 caracteres"
    
    # Maximum length (database constraint)
    if len(title) > 255:
        return False, f"Título muito longo: {len(title)} caracteres. Use no máximo 255 caracteres"
    
    # Must have at least one letter (not just numbers or special chars)
    if not any(c.isalpha() for c in title):
        return False, f"Título deve conter pelo menos uma letra: '{title}'"
    
    return True, None


def validate_extracted_event_info(event_info: dict) -> Tuple[bool, Optional[str]]:
    """Validate extracted event information from AI.
    
    Args:
        event_info: Dictionary with extracted event information
        
    Returns:
        Tuple[bool, Optional[str]]: (is_valid, error_message)
    """
    # Extract and trim fields
    title = event_info.get("title", "").strip() if event_info.get("title") else ""
    date_str = event_info.get("date", "").strip() if event_info.get("date") else ""
    time_str = event_info.get("time", "").strip() if event_info.get("time") else ""
    
    # Validate title
    is_valid, error_msg = validate_title(title)
    if not is_valid:
        return False, error_msg
    
    # Validate date format
    is_valid, error_msg = validate_date_format(date_str)
    if not is_valid:
        return False, error_msg
    
    # Validate time format
    is_valid, error_msg = validate_time_format(time_str)
    if not is_valid:
        return False, error_msg
    
    # Validate optional fields if present
    description = event_info.get("description", "").strip() if event_info.get("description") else None
    location = event_info.get("location", "").strip() if event_info.get("location") else None
    
    if description:
        if len(description) > 10000:
            return False, f"Descrição muito longa: {len(description)} caracteres. Use no máximo 10000 caracteres"
        if not description.strip():
            return False, "Descrição não pode conter apenas espaços"
    
    if location:
        if len(location) > 255:
            return False, f"Localização muito longa: {len(location)} caracteres. Use no máximo 255 caracteres"
        if not location.strip():
            return False, "Localização não pode conter apenas espaços"
    
    return True, None


def validate_parsed_datetime(start_time: Optional[datetime], end_time: Optional[datetime]) -> Tuple[bool, Optional[str]]:
    """Validate parsed datetime objects.
    
    Args:
        start_time: Start datetime
        end_time: End datetime
        
    Returns:
        Tuple[bool, Optional[str]]: (is_valid, error_message)
    """
    if start_time is None:
        return False, "Data/hora de início não pôde ser parseada"
    
    if end_time is None:
        return False, "Data/hora de fim não pôde ser parseada"
    
    # Check if both have timezone
    if start_time.tzinfo is None:
        return False, "Data/hora de início deve ter timezone configurado"
    
    if end_time.tzinfo is None:
        return False, "Data/hora de fim deve ter timezone configurado"
    
    # Check if start < end
    if start_time >= end_time:
        return False, f"Data/hora de início ({start_time}) deve ser anterior à data/hora de fim ({end_time})"
    
    return True, None


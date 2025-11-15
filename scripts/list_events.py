#!/usr/bin/env python3
"""Script to list events from the database."""

import sys
import os
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.database.connection import get_db
from src.repositories.event_repository import get_events_by_user_id, get_event_by_id
from src.repositories.user_repository import get_user_by_id, get_user_by_email, get_user_by_whatsapp_id
from src.database.models import Event, User


def format_datetime(dt: datetime) -> str:
    """Format datetime for display."""
    if dt:
        return dt.strftime("%Y-%m-%d %H:%M:%S %Z")
    return "N/A"


def list_all_events():
    """List all events from database."""
    db = next(get_db())
    
    try:
        # Get all events
        events = db.query(Event).order_by(Event.created_at.desc()).all()
        
        if not events:
            print("📭 Nenhum evento encontrado no banco de dados.")
            return
        
        print(f"📅 Total de eventos encontrados: {len(events)}\n")
        print("=" * 100)
        
        for idx, event in enumerate(events, 1):
            user = db.query(User).filter(User.id == event.user_id).first()
            
            print(f"\n📋 Evento #{idx} (ID: {event.id})")
            print(f"   Título: {event.title}")
            print(f"   Usuário: {user.name if user and user.name else 'N/A'} (ID: {event.user_id}, WhatsApp: {user.whatsapp_id if user else 'N/A'})")
            if user and user.email:
                print(f"   Email: {user.email}")
            print(f"   Início: {format_datetime(event.start_time)}")
            print(f"   Fim: {format_datetime(event.end_time)}")
            if event.description:
                desc = event.description[:50] + "..." if len(event.description) > 50 else event.description
                print(f"   Descrição: {desc}")
            if event.location:
                print(f"   Localização: {event.location}")
            if event.outlook_event_id:
                print(f"   Outlook ID: {event.outlook_event_id[:50]}...")
            print(f"   Criado em: {format_datetime(event.created_at)}")
            print(f"   Atualizado em: {format_datetime(event.updated_at)}")
            print("-" * 100)
        
    except Exception as e:
        print(f"❌ Erro: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    finally:
        db.close()


def list_events_by_user(user_identifier: str):
    """List events for a specific user."""
    db = next(get_db())
    
    try:
        # Try to find user
        user = None
        
        # Try as user_id first
        try:
            user_id = int(user_identifier)
            user = get_user_by_id(db, user_id)
        except ValueError:
            # Try as email
            user = get_user_by_email(db, user_identifier)
            if not user:
                # Try as whatsapp_id
                user = get_user_by_whatsapp_id(db, user_identifier)
        
        if not user:
            print(f"❌ Usuário não encontrado: {user_identifier}")
            sys.exit(1)
        
        events = get_events_by_user_id(db, user.id)
        
        print(f"👤 Usuário: {user.name or 'N/A'} (ID: {user.id})")
        print(f"   WhatsApp: {user.whatsapp_id}")
        if user.email:
            print(f"   Email: {user.email}")
        print(f"\n📅 Total de eventos: {len(events)}\n")
        print("=" * 100)
        
        if not events:
            print("📭 Nenhum evento encontrado para este usuário.")
            return
        
        for idx, event in enumerate(events, 1):
            print(f"\n📋 Evento #{idx} (ID: {event.id})")
            print(f"   Título: {event.title}")
            print(f"   Início: {format_datetime(event.start_time)}")
            print(f"   Fim: {format_datetime(event.end_time)}")
            if event.description:
                desc = event.description[:50] + "..." if len(event.description) > 50 else event.description
                print(f"   Descrição: {desc}")
            if event.location:
                print(f"   Localização: {event.location}")
            if event.outlook_event_id:
                print(f"   Outlook ID: {event.outlook_event_id[:50]}...")
            print(f"   Criado em: {format_datetime(event.created_at)}")
            print("-" * 100)
        
    except Exception as e:
        print(f"❌ Erro: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    finally:
        db.close()


def main():
    """Main function."""
    if len(sys.argv) > 1:
        # List events for specific user
        user_identifier = sys.argv[1]
        list_events_by_user(user_identifier)
    else:
        # List all events
        list_all_events()


if __name__ == "__main__":
    main()


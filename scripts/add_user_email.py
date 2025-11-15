#!/usr/bin/env python3
"""Script to add email to a user in the database."""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.database.connection import get_db
from src.repositories.user_repository import get_user_by_id, get_user_by_whatsapp_id, update_user


def main():
    """Add email to user."""
    if len(sys.argv) < 3:
        print("Usage: python scripts/add_user_email.py <user_id_or_whatsapp_id> <email>")
        print("Example: python scripts/add_user_email.py 1 tmp.fabio.saito@somosdobem.org.br")
        print("Or: python scripts/add_user_email.py 5511999999999 tmp.fabio.saito@somosdobem.org.br")
        sys.exit(1)
    
    identifier = sys.argv[1]
    email = sys.argv[2]
    
    db = next(get_db())
    
    try:
        # Try as user_id first (integer)
        try:
            user_id = int(identifier)
            user = get_user_by_id(db, user_id)
        except ValueError:
            # If not integer, try as whatsapp_id
            user = get_user_by_whatsapp_id(db, identifier)
            if not user:
                print(f"❌ User not found: {identifier}")
                sys.exit(1)
            user_id = user.id
        
        if not user:
            print(f"❌ User not found: {identifier}")
            sys.exit(1)
        
        # Update email
        updated_user = update_user(db, user_id, email=email)
        
        if updated_user:
            print(f"✅ Email '{email}' added to user ID {user_id}")
            print(f"   WhatsApp ID: {updated_user.whatsapp_id}")
            print(f"   Name: {updated_user.name or 'N/A'}")
            print(f"   Email: {updated_user.email}")
        else:
            print(f"❌ Failed to update user")
            sys.exit(1)
            
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        sys.exit(1)
    finally:
        db.close()


if __name__ == "__main__":
    main()


"""User repository with CRUD operations."""

from typing import Optional
from sqlalchemy.orm import Session

from src.database.models import User
from src.utils.errors import RepositoryError


def create_user(
    db: Session,
    whatsapp_id: str,
    phone_number: str,
    name: Optional[str] = None,
) -> User:
    """Create a new user.

    Args:
        db: Database session
        whatsapp_id: WhatsApp ID
        phone_number: Phone number
        name: User name (optional)

    Returns:
        Created User object

    Raises:
        RepositoryError: If creation fails
    """
    try:
        user = User(
            whatsapp_id=whatsapp_id,
            phone_number=phone_number,
            name=name,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user
    except Exception as e:
        db.rollback()
        raise RepositoryError(f"Failed to create user: {str(e)}")


def get_user_by_id(db: Session, user_id: int) -> Optional[User]:
    """Get user by ID.

    Args:
        db: Database session
        user_id: User ID

    Returns:
        User object or None if not found
    """
    return db.query(User).filter(User.id == user_id).first()


def get_user_by_whatsapp_id(db: Session, whatsapp_id: str) -> Optional[User]:
    """Get user by WhatsApp ID.

    Args:
        db: Database session
        whatsapp_id: WhatsApp ID

    Returns:
        User object or None if not found
    """
    return db.query(User).filter(User.whatsapp_id == whatsapp_id).first()


def get_user_by_email(db: Session, email: str) -> Optional[User]:
    """Get user by email.

    Args:
        db: Database session
        email: User email address

    Returns:
        User object or None if not found
    """
    return db.query(User).filter(User.email == email).first()


def update_user(
    db: Session,
    user_id: int,
    name: Optional[str] = None,
    phone_number: Optional[str] = None,
    email: Optional[str] = None,
) -> Optional[User]:
    """Update user.

    Args:
        db: Database session
        user_id: User ID
        name: New name (optional)
        phone_number: New phone number (optional)
        email: New email (optional)

    Returns:
        Updated User object or None if not found

    Raises:
        RepositoryError: If update fails
    """
    try:
        user = get_user_by_id(db, user_id)
        if not user:
            return None

        if name is not None:
            user.name = name
        if phone_number is not None:
            user.phone_number = phone_number
        if email is not None:
            user.email = email

        db.commit()
        db.refresh(user)
        return user
    except Exception as e:
        db.rollback()
        raise RepositoryError(f"Failed to update user: {str(e)}")


def delete_user(db: Session, user_id: int) -> bool:
    """Delete user.

    Args:
        db: Database session
        user_id: User ID

    Returns:
        True if deleted, False if not found

    Raises:
        RepositoryError: If deletion fails
    """
    try:
        user = get_user_by_id(db, user_id)
        if not user:
            return False

        db.delete(user)
        db.commit()
        return True
    except Exception as e:
        db.rollback()
        raise RepositoryError(f"Failed to delete user: {str(e)}")


"""Calendar connection repository with CRUD operations."""

from typing import Optional, List
from datetime import datetime
from sqlalchemy.orm import Session

from src.database.models import CalendarConnection
from src.utils.errors import RepositoryError


def create_calendar_connection(
    db: Session,
    user_id: int,
    provider: str,
    access_token: str,
    refresh_token: Optional[str] = None,
    expires_at: Optional[datetime] = None,
) -> CalendarConnection:
    """Create a new calendar connection.

    Args:
        db: Database session
        user_id: User ID
        provider: Calendar provider (e.g., 'outlook', 'google')
        access_token: OAuth access token
        refresh_token: OAuth refresh token (optional)
        expires_at: Token expiration time (optional)

    Returns:
        Created CalendarConnection object

    Raises:
        RepositoryError: If creation fails
    """
    try:
        connection = CalendarConnection(
            user_id=user_id,
            provider=provider,
            access_token=access_token,
            refresh_token=refresh_token,
            expires_at=expires_at,
        )
        db.add(connection)
        db.commit()
        db.refresh(connection)
        return connection
    except Exception as e:
        db.rollback()
        raise RepositoryError(f"Failed to create calendar connection: {str(e)}")


def get_calendar_connection_by_user_id(
    db: Session,
    user_id: int,
) -> List[CalendarConnection]:
    """Get all calendar connections for a user.

    Args:
        db: Database session
        user_id: User ID

    Returns:
        List of CalendarConnection objects
    """
    return db.query(CalendarConnection).filter(CalendarConnection.user_id == user_id).all()


def get_calendar_connection_by_user_and_provider(
    db: Session,
    user_id: int,
    provider: str,
) -> Optional[CalendarConnection]:
    """Get calendar connection by user ID and provider.

    Args:
        db: Database session
        user_id: User ID
        provider: Calendar provider

    Returns:
        CalendarConnection object or None if not found
    """
    return (
        db.query(CalendarConnection)
        .filter(
            CalendarConnection.user_id == user_id,
            CalendarConnection.provider == provider,
        )
        .first()
    )


def update_calendar_connection(
    db: Session,
    connection_id: int,
    access_token: Optional[str] = None,
    refresh_token: Optional[str] = None,
    expires_at: Optional[datetime] = None,
) -> Optional[CalendarConnection]:
    """Update calendar connection.

    Args:
        db: Database session
        connection_id: Connection ID
        access_token: New access token (optional)
        refresh_token: New refresh token (optional)
        expires_at: New expiration time (optional)

    Returns:
        Updated CalendarConnection object or None if not found

    Raises:
        RepositoryError: If update fails
    """
    try:
        connection = db.query(CalendarConnection).filter(CalendarConnection.id == connection_id).first()
        if not connection:
            return None

        if access_token is not None:
            connection.access_token = access_token
        if refresh_token is not None:
            connection.refresh_token = refresh_token
        if expires_at is not None:
            connection.expires_at = expires_at

        db.commit()
        db.refresh(connection)
        return connection
    except Exception as e:
        db.rollback()
        raise RepositoryError(f"Failed to update calendar connection: {str(e)}")


def delete_calendar_connection(db: Session, connection_id: int) -> bool:
    """Delete calendar connection.

    Args:
        db: Database session
        connection_id: Connection ID

    Returns:
        True if deleted, False if not found

    Raises:
        RepositoryError: If deletion fails
    """
    try:
        connection = (
            db.query(CalendarConnection).filter(CalendarConnection.id == connection_id).first()
        )
        if not connection:
            return False

        db.delete(connection)
        db.commit()
        return True
    except Exception as e:
        db.rollback()
        raise RepositoryError(f"Failed to delete calendar connection: {str(e)}")


"""Authentication routes for OAuth2."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional

from src.database.connection import get_db
from src.clients.outlook_calendar_client import OutlookCalendarClient
from src.repositories.user_repository import get_user_by_id
from src.repositories.calendar_repository import (
    create_calendar_connection,
    get_calendar_connection_by_user_and_provider,
    update_calendar_connection,
)
from src.utils.errors import CalendarServiceError, RepositoryError
from datetime import datetime, timezone, timedelta

router = APIRouter()


@router.get("/outlook/authorize")
async def authorize_outlook(
    user_id: int = Query(..., description="User ID"),
    db: Session = Depends(get_db),
):
    """Get Outlook OAuth authorization URL.

    Args:
        user_id: User ID
        db: Database session

    Returns:
        Authorization URL

    Raises:
        HTTPException: If user not found
    """
    user = get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    outlook_client = OutlookCalendarClient()
    state = f"user_{user_id}"
    auth_url = outlook_client.get_authorization_url(state=state)

    return {"authorization_url": auth_url, "state": state}


@router.get("/outlook/callback")
async def outlook_callback(
    code: str = Query(..., description="Authorization code"),
    state: str = Query(..., description="State parameter"),
    db: Session = Depends(get_db),
):
    """Handle Outlook OAuth callback.

    Args:
        code: Authorization code
        state: State parameter (should contain user_id)
        db: Database session

    Returns:
        Success message

    Raises:
        HTTPException: If callback processing fails
    """
    try:
        # Extract user_id from state
        if not state.startswith("user_"):
            raise HTTPException(status_code=400, detail="Invalid state parameter")

        user_id = int(state.split("_")[1])
        user = get_user_by_id(db, user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        # Exchange code for token
        outlook_client = OutlookCalendarClient()
        token_data = outlook_client.get_token_from_code(code)

        # Calculate expiration time
        expires_at = None
        if "expires_in" in token_data:
            expires_at = datetime.now(timezone.utc) + timedelta(seconds=token_data["expires_in"])

        # Save or update calendar connection
        existing_connection = get_calendar_connection_by_user_and_provider(
            db, user_id, "outlook"
        )

        if existing_connection:
            update_calendar_connection(
                db,
                existing_connection.id,
                access_token=token_data["access_token"],
                refresh_token=token_data.get("refresh_token"),
                expires_at=expires_at,
            )
        else:
            create_calendar_connection(
                db,
                user_id=user_id,
                provider="outlook",
                access_token=token_data["access_token"],
                refresh_token=token_data.get("refresh_token"),
                expires_at=expires_at,
            )

        return {"message": "Calendar connected successfully", "user_id": user_id}

    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid state parameter")
    except CalendarServiceError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except RepositoryError as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/outlook/refresh/{user_id}")
async def refresh_outlook_token(
    user_id: int,
    db: Session = Depends(get_db),
):
    """Refresh Outlook access token.

    Args:
        user_id: User ID
        db: Database session

    Returns:
        Success message

    Raises:
        HTTPException: If refresh fails
    """
    try:
        connection = get_calendar_connection_by_user_and_provider(db, user_id, "outlook")
        if not connection:
            raise HTTPException(status_code=404, detail="Calendar connection not found")

        if not connection.refresh_token:
            raise HTTPException(status_code=400, detail="No refresh token available")

        outlook_client = OutlookCalendarClient()
        token_data = outlook_client.refresh_access_token(connection.refresh_token)

        # Calculate expiration time
        expires_at = None
        if "expires_in" in token_data:
            expires_at = datetime.now(timezone.utc) + timedelta(seconds=token_data["expires_in"])

        update_calendar_connection(
            db,
            connection.id,
            access_token=token_data["access_token"],
            refresh_token=token_data.get("refresh_token"),
            expires_at=expires_at,
        )

        return {"message": "Token refreshed successfully"}

    except CalendarServiceError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except RepositoryError as e:
        raise HTTPException(status_code=500, detail=str(e))


"""Outlook Calendar client for Microsoft Graph API."""

from datetime import datetime
from typing import Dict, Any, Optional
from urllib.parse import urlencode
import httpx
from msal import ConfidentialClientApplication

from src.utils.config import get_settings
from src.utils.errors import CalendarServiceError


class OutlookCalendarClient:
    """Client for Microsoft Graph API (Outlook Calendar)."""

    def __init__(self) -> None:
        """Initialize Outlook Calendar client."""
        settings = get_settings()
        self.client_id = settings.microsoft_client_id
        self.client_secret = settings.microsoft_client_secret
        self.tenant_id = settings.microsoft_tenant_id
        self.redirect_uri = settings.microsoft_redirect_uri
        self.authority = f"https://login.microsoftonline.com/{self.tenant_id}"
        self.scope = ["https://graph.microsoft.com/Calendars.ReadWrite"]

        self.graph_client = httpx.AsyncClient(
            base_url="https://graph.microsoft.com/v1.0",
            timeout=30.0,
        )

    def get_authorization_url(self, state: str) -> str:
        """Get OAuth2 authorization URL.

        Args:
            state: State parameter for OAuth flow

        Returns:
            Authorization URL
        """
        app = ConfidentialClientApplication(
            client_id=self.client_id,
            client_credential=self.client_secret,
            authority=self.authority,
        )

        auth_url = app.get_authorization_request_url(
            scopes=self.scope,
            redirect_uri=self.redirect_uri,
            state=state,
        )

        return auth_url

    def get_token_from_code(self, code: str) -> Dict[str, Any]:
        """Exchange authorization code for access token.

        Args:
            code: Authorization code from OAuth callback

        Returns:
            Dictionary with access_token, refresh_token, expires_in, etc.

        Raises:
            CalendarServiceError: If token exchange fails
        """
        app = ConfidentialClientApplication(
            client_id=self.client_id,
            client_credential=self.client_secret,
            authority=self.authority,
        )

        try:
            result = app.acquire_token_by_authorization_code(
                code=code,
                scopes=self.scope,
                redirect_uri=self.redirect_uri,
            )

            if "error" in result:
                raise CalendarServiceError(f"Token exchange failed: {result.get('error_description', result.get('error'))}")

            return result

        except Exception as e:
            raise CalendarServiceError(f"Failed to get token from code: {str(e)}")

    def refresh_access_token(self, refresh_token: str) -> Dict[str, Any]:
        """Refresh access token using refresh token.

        Args:
            refresh_token: Refresh token

        Returns:
            Dictionary with new access_token, refresh_token, expires_in, etc.

        Raises:
            CalendarServiceError: If token refresh fails
        """
        app = ConfidentialClientApplication(
            client_id=self.client_id,
            client_credential=self.client_secret,
            authority=self.authority,
        )

        try:
            result = app.acquire_token_by_refresh_token(
                refresh_token=refresh_token,
                scopes=self.scope,
            )

            if "error" in result:
                raise CalendarServiceError(f"Token refresh failed: {result.get('error_description', result.get('error'))}")

            return result

        except Exception as e:
            raise CalendarServiceError(f"Failed to refresh token: {str(e)}")

    async def create_event(
        self,
        access_token: str,
        title: str,
        start_time: datetime,
        end_time: datetime,
        description: Optional[str] = None,
        location: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Create event in Outlook Calendar.

        Args:
            access_token: OAuth access token
            title: Event title
            start_time: Event start time
            end_time: Event end time
            description: Event description (optional)
            location: Event location (optional)

        Returns:
            Dictionary with created event data including 'id'

        Raises:
            CalendarServiceError: If event creation fails
        """
        event_data = {
            "subject": title,
            "start": {
                "dateTime": start_time.isoformat(),
                "timeZone": "UTC",
            },
            "end": {
                "dateTime": end_time.isoformat(),
                "timeZone": "UTC",
            },
        }

        if description:
            event_data["body"] = {
                "contentType": "text",
                "content": description,
            }

        if location:
            event_data["location"] = {
                "displayName": location,
            }

        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        }

        try:
            response = await self.graph_client.post(
                "/me/calendar/events",
                json=event_data,
                headers=headers,
            )
            response.raise_for_status()
            return response.json()

        except httpx.HTTPStatusError as e:
            raise CalendarServiceError(f"Failed to create event: {e.response.text}")
        except Exception as e:
            raise CalendarServiceError(f"Unexpected error creating event: {str(e)}")


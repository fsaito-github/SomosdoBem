"""Azure OpenAI client for processing natural language commands."""

import json
from typing import Dict, Any
from openai import AsyncAzureOpenAI, AuthenticationError, APIConnectionError

from src.utils.config import get_settings
from src.utils.errors import AIProcessingError
from src.utils.validators import validate_azure_openai_endpoint


class AzureOpenAIClient:
    """Client for Azure OpenAI Service."""

    def __init__(self) -> None:
        """Initialize Azure OpenAI client."""
        settings = get_settings()
        validate_azure_openai_endpoint(settings.azure_openai_endpoint)
        
        # Ensure endpoint ends with / for proper URL construction
        endpoint = settings.azure_openai_endpoint.rstrip("/")
        
        # Use AsyncAzureOpenAI with azure_endpoint and api_version directly
        # This is the correct way to use Azure OpenAI with the SDK
        self.client = AsyncAzureOpenAI(
            api_key=settings.azure_openai_api_key,
            azure_endpoint=endpoint,
            api_version=settings.azure_openai_api_version,
        )
        self.deployment_name = settings.azure_openai_deployment_name

    async def extract_event_info(self, message: str) -> Dict[str, Any]:
        """Extract event information from natural language message.

        Args:
            message: Natural language message from user

        Returns:
            Dictionary with extracted event information (title, date, time, description, etc.)

        Raises:
            AIProcessingError: If processing fails
        """
        from datetime import datetime, timedelta
        
        # Get current date for context
        today = datetime.now()
        tomorrow = today + timedelta(days=1)
        current_date_str = today.strftime("%Y-%m-%d")
        tomorrow_date_str = tomorrow.strftime("%Y-%m-%d")
        current_time_str = today.strftime("%H:%M")
        
        system_prompt = f"""You are a calendar assistant. Extract event information from user messages in Portuguese.

CRITICAL CONTEXT - USE THESE DATES:
- TODAY'S DATE: {current_date_str} ({today.strftime("%A, %B %d, %Y")})
- TOMORROW'S DATE: {tomorrow_date_str} ({tomorrow.strftime("%A, %B %d, %Y")})
- CURRENT TIME: {current_time_str}

Return a JSON object with the following fields:
- title: Event title (required)
- date: Event date in YYYY-MM-DD format (required) - MUST be calculated based on TODAY'S DATE: {current_date_str}
- time: Event time in HH:MM format (required)
- description: Event description (optional)
- location: Event location (optional)

IMPORTANT RULES FOR DATE CALCULATION:
- "amanhã" or "tomorrow" = {tomorrow_date_str} (NOT {current_date_str})
- "hoje" or "today" = {current_date_str}
- "depois de amanhã" or "day after tomorrow" = {(today + timedelta(days=2)).strftime("%Y-%m-%d")}
- Always use the CURRENT YEAR ({today.year}) - NEVER use past years like 2024
- For relative dates, ALWAYS calculate from TODAY'S DATE: {current_date_str}
- If the user says "amanhã" (tomorrow), the date MUST be {tomorrow_date_str}

EXAMPLES:
- "Lembreme de ir ao medico amanha as 10" → date: "{tomorrow_date_str}", time: "10:00"
- "Reunião hoje às 15h" → date: "{current_date_str}", time: "15:00"
"""

        try:
            response = await self.client.chat.completions.create(
                model=self.deployment_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": message},
                ],
                response_format={"type": "json_object"},
                temperature=0.3,
            )

            content = response.choices[0].message.content
            if not content:
                raise AIProcessingError("Empty response from AI service")

            event_info = json.loads(content)
            return event_info

        except json.JSONDecodeError as e:
            raise AIProcessingError(f"Failed to parse AI response: {str(e)}")
        except Exception as e:
            raise AIProcessingError(f"AI processing failed: {str(e)}")

    async def validate_endpoint(self) -> tuple[bool, str]:
        """Validate Azure OpenAI endpoint connectivity and credentials.

        Makes a minimal API call to verify the endpoint is accessible
        and credentials are valid.

        Returns:
            Tuple of (is_valid: bool, message: str)
        """
        from src.utils.config import get_settings
        
        settings = get_settings()
        try:
            response = await self.client.chat.completions.create(
                model=self.deployment_name,
                messages=[{"role": "user", "content": "test"}],
                max_tokens=5,
            )
            if response is not None:
                return True, "Endpoint is accessible and credentials are valid"
            return False, "Empty response from endpoint"
        except AuthenticationError as e:
            return False, f"Authentication failed: Invalid API key or credentials. {str(e)}"
        except APIConnectionError as e:
            return False, f"Connection failed: Unable to reach endpoint. {str(e)}"
        except Exception as e:
            error_msg = str(e)
            # Provide more specific error messages
            if "404" in error_msg or "not found" in error_msg.lower():
                return False, f"Resource not found (404): Check if deployment name '{self.deployment_name}' exists and API version '{settings.azure_openai_api_version}' is correct. Error: {error_msg}"
            return False, f"Validation error: {error_msg}"


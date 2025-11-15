"""Configuration utilities for loading environment variables."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Database
    database_url: str

    # Azure OpenAI
    azure_openai_endpoint: str
    azure_openai_api_key: str
    azure_openai_deployment_name: str
    azure_openai_api_version: str

    # Microsoft OAuth
    microsoft_client_id: str
    microsoft_client_secret: str
    microsoft_tenant_id: str
    microsoft_redirect_uri: str

    # WAHA
    waha_base_url: str
    waha_api_key: str

    # Power Automate
    power_automate_webhook_url: str
    power_automate_timezone: str = "America/Sao_Paulo"  # Default timezone

    # Power Platform / WhatsApp
    power_platform_whatsapp_group_id: str | None = None  # WhatsApp group ID for Power Platform notifications (e.g., 120363422582210706@g.us)
    power_platform_fallback_whatsapp_number: str | None = None  # Fallback WhatsApp number for Power Platform notifications (deprecated, use group_id)

    # Application
    app_secret_key: str
    app_env: str = "development"
    app_debug: bool = True

    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"  # Ignore extra fields from .env


_settings: Settings | None = None


def get_settings() -> Settings:
    """Get application settings (singleton)."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def get_database_url() -> str:
    """Get database URL from settings."""
    return get_settings().database_url


"""FastAPI main application."""

import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.routes import waha_webhook, events, auth, power_platform

# Configure logging
import os
from logging.handlers import RotatingFileHandler

# Create logs directory if it doesn't exist
os.makedirs("logs", exist_ok=True)

# Configure root logger
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Console handler
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)
console_format = logging.Formatter(
    '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
console_handler.setFormatter(console_format)

# File handler (rotating, max 10MB, keep 5 backups)
file_handler = RotatingFileHandler(
    'logs/somosdobem.log',
    maxBytes=10*1024*1024,  # 10MB
    backupCount=5
)
file_handler.setLevel(logging.INFO)
file_format = logging.Formatter(
    '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
file_handler.setFormatter(file_format)

# Add handlers
logger.addHandler(console_handler)
logger.addHandler(file_handler)

app = FastAPI(
    title="SomosdoBem - AI Calendar Assistant",
    description="AI-powered calendar assistant with WhatsApp integration",
    version="0.1.0",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(waha_webhook.router, prefix="/api/waha", tags=["WAHA"])
app.include_router(events.router, prefix="/api/events", tags=["Events"])
app.include_router(auth.router, prefix="/api/auth", tags=["Auth"])
app.include_router(power_platform.router, prefix="/api/power-platform", tags=["Power Platform"])


@app.get("/")
async def root():
    """Root endpoint."""
    return {"message": "SomosdoBem API", "version": "0.1.0"}


@app.get("/health")
async def health():
    """Health check endpoint."""
    from src.clients.azure_openai_client import AzureOpenAIClient
    from src.utils.config import get_settings
    from src.utils.validators import validate_azure_openai_endpoint
    from src.utils.errors import ValidationError

    health_status = {
        "status": "healthy",
        "services": {
            "api": "healthy",
            "azure_openai": "unknown",
        },
    }

    # Validate Azure OpenAI endpoint
    try:
        settings = get_settings()
        validate_azure_openai_endpoint(settings.azure_openai_endpoint)
        
        client = AzureOpenAIClient()
        is_valid, message = await client.validate_endpoint()
        
        if is_valid:
            health_status["services"]["azure_openai"] = "healthy"
        else:
            health_status["services"]["azure_openai"] = f"unhealthy: {message}"
            health_status["status"] = "degraded"
    except ValidationError as e:
        health_status["services"]["azure_openai"] = f"invalid_config: {str(e)}"
        health_status["status"] = "degraded"
    except Exception as e:
        health_status["services"]["azure_openai"] = f"error: {str(e)}"
        health_status["status"] = "degraded"

    return health_status


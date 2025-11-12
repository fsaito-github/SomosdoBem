# SomosdoBem - AI Calendar Assistant

AI-powered calendar assistant with WhatsApp integration.

## Overview

This MVP provides a functional calendar assistant that:
- Receives messages via WhatsApp (webhook) through WAHA
- Processes natural language commands using Azure OpenAI (GPT)
- Creates events in Microsoft Outlook/Office 365 Calendar via Power Automate
- Stores users and events in PostgreSQL database
- Sends confirmations and reminders via WhatsApp
- Provides REST API for managing events and users

## Tech Stack

- **Backend**: Python with FastAPI
- **Database**: PostgreSQL
- **AI/NLP**: Azure OpenAI Service (GPT)
- **Integrations**:
  - WAHA (WhatsApp HTTP API) via Docker
  - Microsoft Power Automate (Outlook Calendar integration)
  - Azure OpenAI Service

## Setup

### Prerequisites

- Python 3.10+
- PostgreSQL (via Docker or local installation)
- Docker (for WAHA server)
- Azure OpenAI Service account
- Microsoft Power Automate account with a configured flow (see [Power Automate Integration](docs/POWER_AUTOMATE_INTEGRATION.md))
- WAHA server running (WhatsApp HTTP API)

### Installation

1. Clone the repository
2. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -e ".[dev]"
   ```
4. Copy `.env.example` to `.env` and fill in your credentials
5. Set up the database:
   ```bash
   docker-compose up -d postgres
   alembic upgrade head
   ```
6. Run the application:
   ```bash
   uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000
   ```

7. Configure WAHA webhook to point to your API:
   - Webhook URL: `http://your-server:8000/api/waha/webhook`
   - See WAHA documentation for webhook configuration

## Environment Variables

See `.env.example` for all required environment variables.

**Required variables:**
- `DATABASE_URL`: PostgreSQL connection string
- `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_DEPLOYMENT_NAME`, `AZURE_OPENAI_API_VERSION`: Azure OpenAI credentials
- `WAHA_BASE_URL`, `WAHA_API_KEY`: WAHA server configuration
- `POWER_AUTOMATE_WEBHOOK_URL`: Power Automate webhook URL (see [Power Automate Integration](docs/POWER_AUTOMATE_INTEGRATION.md))
- `POWER_AUTOMATE_TIMEZONE`: Timezone for events (default: `America/Sao_Paulo`)
- `APP_SECRET_KEY`: Secret key for application security

**Optional variables:**
- `MICROSOFT_CLIENT_ID`, `MICROSOFT_CLIENT_SECRET`, `MICROSOFT_TENANT_ID`, `MICROSOFT_REDIRECT_URI`: Microsoft OAuth (for future direct Graph API integration)

## Project Structure

```
src/
├── api/           # FastAPI routes and main application
├── clients/       # External API clients (Azure OpenAI, Outlook, WAHA)
├── database/      # Database models and connection
├── repositories/  # Data access layer
├── services/      # Business logic
└── utils/         # Utility functions (validators, parsers, formatters)

tests/             # Tests
docs/              # Documentation (integration guides, validation plans)
```

## Development

Run tests:
```bash
pytest
```

## Documentation

- [Power Automate Integration Guide](docs/POWER_AUTOMATE_INTEGRATION.md) - How to set up Power Automate flow
- [Logs Guide](VER_LOGS.md) - How to check application logs
- [Validation Plan](docs/VALIDATION_PLAN.md) - Complete validation strategy
- [Fundamental Validations](docs/VALIDATION_PLAN_FUNDAMENTAL.md) - Critical validations implemented

## Architecture

```
WhatsApp → WAHA → SomosdoBem API → Azure OpenAI → Power Automate → Outlook Calendar
                ↓
         PostgreSQL Database
```

1. User sends WhatsApp message
2. WAHA receives message and sends webhook to SomosdoBem API
3. SomosdoBem processes message with Azure OpenAI to extract event information
4. **SomosdoBem validates extracted data** (format, values, constraints)
5. **SomosdoBem validates parsed datetimes** (timezone, start < end)
6. **SomosdoBem performs final validation** before creating event
7. SomosdoBem calls Power Automate webhook to create event
8. Power Automate creates event in Outlook Calendar
9. SomosdoBem saves event to database and sends confirmation via WhatsApp

## License

MIT


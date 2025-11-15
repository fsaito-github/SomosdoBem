"""Script to configure WAHA webhook URL."""

import asyncio
import sys
from src.clients.waha_client import WAHAClient
from src.utils.errors import WhatsAppServiceError


async def configure_webhook(webhook_url: str) -> None:
    """Configure WAHA webhook URL.
    
    Args:
        webhook_url: Webhook URL to receive messages (e.g., http://localhost:8000/api/waha/webhook)
    
    Raises:
        WhatsAppServiceError: If webhook setup fails
    """
    waha_client = WAHAClient()
    
    print(f"🔧 Configurando webhook no WAHA...")
    print(f"📡 URL do webhook: {webhook_url}")
    print(f"🌐 Base URL do WAHA: {waha_client.base_url}")
    
    try:
        result = await waha_client.set_webhook(webhook_url)
        print(f"✅ Webhook configurado com sucesso!")
        print(f"📋 Resposta: {result}")
    except WhatsAppServiceError as e:
        print(f"❌ Erro ao configurar webhook: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Erro inesperado: {e}")
        sys.exit(1)


def main() -> None:
    """Main function."""
    if len(sys.argv) < 2:
        print("Uso: python scripts/configure_waha_webhook.py <webhook_url>")
        print("\nExemplos:")
        print("  python scripts/configure_waha_webhook.py http://localhost:8000/api/waha/webhook")
        print("  python scripts/configure_waha_webhook.py https://abc123.ngrok.io/api/waha/webhook")
        sys.exit(1)
    
    webhook_url = sys.argv[1]
    asyncio.run(configure_webhook(webhook_url))


if __name__ == "__main__":
    main()


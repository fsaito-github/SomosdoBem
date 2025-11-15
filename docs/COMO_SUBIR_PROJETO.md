# Como Subir o Projeto e Configurar Webhook WAHA

Este guia explica como subir os endpoints do projeto e configurar o webhook no WAHA para receber mensagens do WhatsApp.

## 1. Subir os Endpoints do Projeto

### Pré-requisitos

- Python 3.10+ instalado
- PostgreSQL rodando (via Docker ou local)
- Variáveis de ambiente configuradas no arquivo `.env`

### Passos

1. **Ativar o ambiente virtual** (se ainda não estiver ativo):
   ```bash
   source venv/bin/activate  # Linux/Mac
   # ou
   venv\Scripts\activate  # Windows
   ```

2. **Garantir que o PostgreSQL está rodando**:
   ```bash
   docker-compose up -d postgres
   ```

3. **Aplicar migrações do banco de dados** (se necessário):
   ```bash
   alembic upgrade head
   ```

4. **Subir a aplicação FastAPI**:
   ```bash
   uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000
   ```

   Ou, se preferir rodar em produção (sem reload):
   ```bash
   uvicorn src.api.main:app --host 0.0.0.0 --port 8000
   ```

5. **Verificar se a API está rodando**:
   - Acesse: `http://localhost:8000/`
   - Deve retornar: `{"message": "SomosdoBem API", "version": "0.1.0"}`
   - Health check: `http://localhost:8000/health`

### Endpoints Disponíveis

- **Root**: `GET /` - Informações da API
- **Health**: `GET /health` - Status de saúde da API
- **WAHA Webhook**: `POST /api/waha/webhook` - Recebe mensagens do WhatsApp via WAHA
- **Events**: `GET /api/events` e `POST /api/events` - Gerenciar eventos
- **Power Platform**: `POST /api/power-platform/events` - Recebe eventos do Power Platform

## 2. Configurar Webhook no WAHA

O webhook precisa ser configurado no WAHA para que ele envie as mensagens recebidas do WhatsApp para a sua API.

### Opção 1: Usando a API do WAHA (Recomendado)

Você pode usar o método `set_webhook` do `WAHAClient` para configurar o webhook programaticamente.

**Criar um script de configuração** (exemplo):

```python
# scripts/configure_waha_webhook.py
import asyncio
from src.clients.waha_client import WAHAClient

async def configure_webhook():
    """Configure WAHA webhook URL."""
    waha_client = WAHAClient()
    
    # Substitua pela URL pública da sua API
    # Se estiver rodando localmente, use ngrok ou similar para expor a API
    webhook_url = "http://seu-servidor:8000/api/waha/webhook"
    
    # Se estiver usando ngrok localmente:
    # webhook_url = "https://seu-ngrok-url.ngrok.io/api/waha/webhook"
    
    try:
        result = await waha_client.set_webhook(webhook_url)
        print(f"✅ Webhook configurado com sucesso: {result}")
    except Exception as e:
        print(f"❌ Erro ao configurar webhook: {e}")

if __name__ == "__main__":
    asyncio.run(configure_webhook())
```

**Executar o script**:
```bash
python scripts/configure_waha_webhook.py
```

### Opção 2: Usando a Interface Web do WAHA

1. Acesse a interface web do WAHA (geralmente em `http://localhost:3000` ou a URL configurada)
2. Vá para a seção de **Webhooks** ou **Settings**
3. Configure o webhook URL: `http://seu-servidor:8000/api/waha/webhook`

### Opção 3: Usando cURL (API REST do WAHA)

```bash
curl -X POST "http://WAHA_BASE_URL/api/webhook" \
  -H "X-Api-Key: SUA_WAHA_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"url": "http://seu-servidor:8000/api/waha/webhook"}'
```

Substitua:
- `WAHA_BASE_URL`: URL base do seu servidor WAHA (ex: `http://localhost:3000`)
- `SUA_WAHA_API_KEY`: Sua chave de API do WAHA (configurada no `.env` como `WAHA_API_KEY`)
- `seu-servidor`: IP ou domínio onde sua API está rodando

## 3. Expor a API Publicamente (se necessário)

Se o WAHA estiver rodando em outro servidor ou na nuvem, você precisa expor sua API publicamente.

### Usando ngrok (para desenvolvimento/testes)

1. **Instalar ngrok**: https://ngrok.com/download

2. **Expor a porta 8000**:
   ```bash
   ngrok http 8000
   ```

3. **Copiar a URL HTTPS gerada** (ex: `https://abc123.ngrok.io`)

4. **Configurar o webhook no WAHA** com a URL:
   ```
   https://abc123.ngrok.io/api/waha/webhook
   ```

   **Nota**: A URL do ngrok muda a cada vez que você reinicia (na versão gratuita). Para uma URL fixa, use o plano pago do ngrok ou configure um túnel reverso permanente.

### Usando um servidor público

Se você já tem um servidor público:
- Configure o webhook com: `https://seu-dominio.com/api/waha/webhook`
- Certifique-se de que o servidor está acessível publicamente
- Configure HTTPS (recomendado para produção)

## 4. Verificar se o Webhook Está Funcionando

1. **Envie uma mensagem de teste no WhatsApp** para o número conectado ao WAHA

2. **Verifique os logs da aplicação**:
   ```bash
   tail -f logs/somosdobem.log
   ```

3. **Você deve ver logs como**:
   ```
   📥 Webhook recebido: {...}
   📱 Mensagem de 120363422582210706@g.us: Teste
   ✅ Mensagem permitida: grupo 120363422582210706@g.us está na lista permitida
   ```

4. **Verifique se a mensagem foi processada**:
   - Se tudo estiver funcionando, você verá logs de processamento da IA, criação de evento, etc.

## 5. Troubleshooting

### Webhook não está recebendo mensagens

1. **Verifique se a API está rodando**:
   ```bash
   curl http://localhost:8000/health
   ```

2. **Verifique se o webhook está configurado no WAHA**:
   - Use a interface web do WAHA ou faça uma requisição GET para verificar a configuração atual

3. **Verifique os logs do WAHA**:
   - Os logs do WAHA devem mostrar tentativas de envio do webhook

4. **Teste o endpoint manualmente**:
   ```bash
   curl -X POST http://localhost:8000/api/waha/webhook \
     -H "Content-Type: application/json" \
     -d '{"event": "message.any", "payload": {...}}'
   ```

### Erro de conexão

- Verifique se o firewall está permitindo conexões na porta 8000
- Se estiver usando ngrok, verifique se o túnel está ativo
- Verifique se a URL do webhook está correta (sem erros de digitação)

### Mensagens não estão sendo processadas

- Verifique se o número/grupo está na lista `ALLOWED_TEST_NUMBERS` ou `ALLOWED_TEST_GROUPS` em `src/api/routes/waha_webhook.py`
- Verifique os logs para ver se há erros de validação ou processamento

## 6. Configuração do Grupo WhatsApp

O grupo `120363422582210706@g.us` já está configurado no código para receber mensagens. As confirmações continuam sendo enviadas de forma privada para o participante que enviou a mensagem.

Para adicionar mais grupos, edite a constante `ALLOWED_TEST_GROUPS` em `src/api/routes/waha_webhook.py`.


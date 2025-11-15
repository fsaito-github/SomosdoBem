# Configuração do Ngrok para Endpoint do Power Platform

Este guia explica como usar ngrok para expor o endpoint do Power Platform localmente.

## Pré-requisitos

1. Instalar ngrok:
   - macOS: `brew install ngrok/ngrok/ngrok`
   - Ou baixar de: https://ngrok.com/download

2. Criar conta no ngrok (gratuita): https://dashboard.ngrok.com/signup

3. Autenticar ngrok:
   ```bash
   ngrok config add-authtoken YOUR_AUTH_TOKEN
   ```
   (Token disponível em: https://dashboard.ngrok.com/get-started/your-authtoken)

## Uso Básico

### 1. Iniciar a aplicação FastAPI

Em um terminal:
```bash
source venv/bin/activate
uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000
```

### 2. Iniciar ngrok

Em outro terminal:
```bash
ngrok http 8000
```

Ou usando o script helper:
```bash
./scripts/start_ngrok.sh
```

### 3. Obter a URL pública

O ngrok exibirá uma URL pública, por exemplo:
```
Forwarding  https://abc123.ngrok-free.app -> http://localhost:8000
```

### 4. Configurar no Power Platform

Use a URL do ngrok para configurar o webhook no Power Platform:
```
https://abc123.ngrok-free.app/api/power-platform/events
```

**Método HTTP**: `POST`

**Content-Type**: `application/json`

**Importante**: A URL do ngrok muda a cada vez que você reinicia o ngrok (na versão gratuita). Você precisará atualizar a configuração no Power Platform sempre que reiniciar.

## URL Estática (Ngrok Pro)

Para desenvolvimento contínuo, considere usar ngrok com URL estática (requer plano pago):

```bash
ngrok http 8000 --domain=seu-dominio.ngrok.app
```

## Script Helper

Um script helper está disponível em `scripts/start_ngrok.sh` para facilitar o uso.

## Troubleshooting

### Erro: "ngrok: command not found"
- Instale o ngrok seguindo os pré-requisitos acima

### Endpoint não recebe requisições
- Verifique se a aplicação está rodando na porta 8000
- Verifique se o ngrok está apontando para a porta correta
- Verifique os logs da aplicação: `tail -f logs/somosdobem.log`

### URL do ngrok mudou
- Atualize a configuração no Power Platform com a nova URL
- Considere usar ngrok com domínio estático (plano pago)

## Especificação do Endpoint

- **URL**: `/api/power-platform/events`
- **Método**: `POST`
- **Content-Type**: `application/json`
- **Autenticação**: Nenhuma (endpoint público por enquanto)

### Funcionalidades

1. **Identificação Automática de Usuário**: O endpoint identifica o usuário automaticamente pelo campo `organizer` (email) de cada evento. Se o email estiver cadastrado no banco de dados, o evento será associado a esse usuário.

2. **Criação Automática de Usuário**: Se o email do `organizer` não estiver cadastrado, o endpoint cria automaticamente um novo usuário com esse email.

3. **Detecção de Duplicatas**: O endpoint verifica se um evento já existe no banco de dados usando o campo `id` (Outlook event ID). Eventos duplicados não são salvos novamente.

4. **Conversão de Timezone**: Todos os horários recebidos em UTC são automaticamente convertidos para GMT-3 (America/Sao_Paulo) antes de serem salvos e exibidos nas notificações.

5. **Notificação Consolidada**: Todos os eventos processados são enviados em uma única mensagem WhatsApp consolidada, começando com "Bom dia! Aqui estão os eventos do dia de hoje!"

### Formato do Payload Esperado

O endpoint aceita dois formatos:

#### Formato 1: Array direto de eventos (formato do Power Platform)

```json
[
  {
    "subject": "Event Title",
    "start": "2025-11-13T15:00:00.0000000",
    "end": "2025-11-13T16:00:00.0000000",
    "startWithTimeZone": "2025-11-13T15:00:00+00:00",
    "endWithTimeZone": "2025-11-13T16:00:00+00:00",
    "body": "Optional description",
    "location": "Optional location",
    "id": "Outlook event ID",
    "organizer": "user@example.com",
    "timeZone": "UTC"
  }
]
```

**Identificação do usuário**: O endpoint identifica o usuário automaticamente pelo email do campo `organizer` de cada evento. Se o email estiver cadastrado no banco de dados, não é necessário fornecer `user_id`. Caso contrário, você pode fornecer `user_id` como query parameter:
```
POST /api/power-platform/events?user_id=1
```

#### Formato 2: Objeto com user_id e events (formato original)

```json
{
  "user_id": 1,
  "events": [
    {
      "title": "Event Title",
      "start_time": "2024-01-15T10:00:00",
      "end_time": "2024-01-15T11:00:00",
      "description": "Optional description",
      "location": "Optional location",
      "outlook_event_id": "Optional Outlook event ID"
    }
  ]
}
```

### Campos Obrigatórios

- **Identificação do usuário**: 
  - **Opção 1 (Recomendada)**: Cadastre o email do usuário no banco de dados. O endpoint identificará automaticamente pelo campo `organizer` de cada evento.
  - **Opção 2**: Forneça `user_id` como query parameter: `?user_id=1`

**Para Formato 1 (Array direto)**:
- `subject` (string): Título do evento
- `start` ou `startWithTimeZone` (string): Data/hora de início em formato ISO
- `end` ou `endWithTimeZone` (string): Data/hora de fim em formato ISO

**Para Formato 2 (Objeto)**:
- `events` (array): Lista de eventos
  - `title` (string): Título do evento
  - `start_time` (string): Data/hora de início em formato ISO
  - `end_time` (string): Data/hora de fim em formato ISO

### Campos Opcionais

**Formato 1**:
- `body` (string): Descrição do evento
- `location` (string): Localização do evento
- `id` (string): ID do evento no Outlook
- `organizer` (string): Email do organizador
- `timeZone` (string): Timezone do evento

**Formato 2**:
- `description` (string): Descrição do evento
- `location` (string): Localização do evento
- `outlook_event_id` (string): ID do evento no Outlook

## Testando o Endpoint

Após configurar o ngrok, você pode testar o endpoint:

#### Exemplo 1: Array direto (formato Power Platform) - Identificação automática por email

```bash
curl -X POST "https://sua-url-ngrok.ngrok-free.app/api/power-platform/events" \
  -H "Content-Type: application/json" \
  -d '[
    {
      "subject": "Test Event",
      "start": "2025-11-13T15:00:00.0000000",
      "end": "2025-11-13T16:00:00.0000000",
      "startWithTimeZone": "2025-11-13T15:00:00+00:00",
      "endWithTimeZone": "2025-11-13T16:00:00+00:00",
      "organizer": "tmp.fabio.saito@somosdobem.org.br",
      "id": "AAMkADdkNzYwNDdlLWU5YmItNGIxMy1iMGU2LTI2OTllYjdkNWEyYwBGAAAAAACCgirB5kCWSLWvY839EGL9BwDKoM_KyN6hQbG51sExKRckAAAAAAENAADKoM_KyN6hQbG51sExKRckAAAJpE1CAAA="
    }
  ]'
```

**Nota**: O endpoint identifica o usuário automaticamente pelo campo `organizer` (email). Certifique-se de que o email está cadastrado no banco de dados na tabela `users`.

#### Exemplo 1b: Array direto com user_id explícito (alternativa)

```bash
curl -X POST "https://sua-url-ngrok.ngrok-free.app/api/power-platform/events?user_id=1" \
  -H "Content-Type: application/json" \
  -d '[
    {
      "subject": "Test Event",
      "start": "2025-11-13T15:00:00.0000000",
      "end": "2025-11-13T16:00:00.0000000"
    }
  ]'
```

#### Exemplo 2: Objeto com user_id

```bash
curl -X POST https://sua-url-ngrok.ngrok-free.app/api/power-platform/events \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": 1,
    "events": [
      {
        "title": "Test Event",
        "start_time": "2024-01-15T10:00:00",
        "end_time": "2024-01-15T11:00:00"
      }
    ]
  }'
```

### Resposta de Sucesso

```json
{
  "status": "success",
  "message": "Processed 1 events successfully",
  "user_id": 1,
  "events_received": 1,
  "events_saved": 1,
  "saved_event_ids": [123],
  "notifications_sent": 1,
  "errors": null
}
```

**Campos da resposta**:
- `status`: Status do processamento ("success" ou "error")
- `message`: Mensagem descritiva
- `user_id`: ID do usuário identificado/criado
- `events_received`: Número de eventos recebidos no payload
- `events_saved`: Número de eventos salvos no banco de dados (pode ser menor se houver duplicatas)
- `saved_event_ids`: Lista de IDs dos eventos salvos
- `notifications_sent`: Número de eventos incluídos na notificação WhatsApp
- `errors`: Lista de erros (se houver)

### Resposta de Erro

```json
{
  "status": "error",
  "message": "user_id is required"
}
```


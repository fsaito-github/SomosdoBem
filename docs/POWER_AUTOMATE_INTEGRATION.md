# Integração com Microsoft Power Automate

Este documento descreve como integrar o projeto SomosdoBem com o Microsoft Power Automate.

## Arquitetura

**SomosdoBem é o orquestrador**: O sistema SomosdoBem chama o webhook do Power Automate, que então cria o evento no Outlook Calendar.

### Fluxo de Integração

```
WhatsApp → SomosdoBem → Power Automate Webhook → Outlook Calendar
```

1. Usuário envia mensagem via WhatsApp
2. SomosdoBem processa a mensagem com IA
3. SomosdoBem chama o webhook do Power Automate
4. Power Automate cria o evento no Outlook Calendar
5. Power Automate retorna o ID do evento criado
6. SomosdoBem salva o evento no banco de dados

## Configuração do Power Automate

### 1. Criar Flow no Power Automate

1. Acesse [Power Automate](https://flow.microsoft.com/)
2. Crie um novo **Automated cloud flow**
3. Nome: "Criar Evento no Outlook"
4. Trigger: **When an HTTP request is received**

### 2. Configurar o Trigger HTTP

O trigger deve aceitar o seguinte JSON schema:

```json
{
  "Calendar id": "string (opcional)",
  "Subject": "string",
  "Start time": "2024-01-15T10:00:00",
  "End time": "2024-01-15T11:00:00",
  "Time zone": "America/Sao_Paulo",
  "Description": "string (opcional)",
  "Location": "string (opcional)"
}
```

**Exemplo de configuração no Power Automate:**
- Use o JSON schema acima no campo "Request Body JSON Schema" do trigger

### 3. Adicionar Ação: Criar Evento no Outlook

1. Adicione a ação **Create event (V3)** do Outlook Calendar
2. Configure os campos:
   - **Calendar**: Use `triggerBody()?['Calendar id']` se fornecido, caso contrário use o calendário padrão
   - **Subject**: `triggerBody()?['Subject']`
   - **Start time**: `triggerBody()?['Start time']`
   - **End time**: `triggerBody()?['End time']`
   - **Time zone**: `triggerBody()?['Time zone']`
   - **Body**: `triggerBody()?['Description']`
   - **Location**: `triggerBody()?['Location']`

### 4. Adicionar Resposta HTTP

1. Adicione a ação **Respond to a Power Automate flow**
2. Configure:
   - **Status Code**: 200 (ou 202 para execução assíncrona)
   - **Body**: 
   ```json
   {
     "id": "@{body('Create_event_(V3)')?['Id']}",
     "status": "success"
   }
   ```

**Nota:** O sistema aceita tanto respostas `200 OK` quanto `202 Accepted`. Se usar `202`, o corpo da resposta pode estar vazio, mas é recomendado incluir o `id` do evento criado para que o sistema possa salvá-lo no banco de dados.

### 5. Copiar URL do Webhook

Após salvar o flow, copie a URL do webhook do trigger HTTP. Esta URL deve ser configurada no `.env` como `POWER_AUTOMATE_WEBHOOK_URL`.

---

## Configuração no SomosdoBem

### Variáveis de Ambiente

Adicione no arquivo `.env`:

```env
POWER_AUTOMATE_WEBHOOK_URL=https://prod-xx.westus.logic.azure.com:443/workflows/xxx/triggers/manual/paths/invoke?api-version=2016-10-01&sp=%2Ftriggers%2Fmanual%2Frun&sv=1.0&sig=xxx
POWER_AUTOMATE_TIMEZONE=America/Sao_Paulo
```

**Nota:** `POWER_AUTOMATE_TIMEZONE` é opcional e usa `America/Sao_Paulo` como padrão. Use timezones no formato IANA (ex: "America/Sao_Paulo", "UTC", "America/New_York").

---

## Payload Enviado pelo SomosdoBem

O sistema envia o seguinte payload para o Power Automate:

```json
{
  "Subject": "Reunião de Equipe",
  "Start time": "2024-01-15T10:00:00",
  "End time": "2024-01-15T11:00:00",
  "Time zone": "America/Sao_Paulo",
  "Description": "Discussão de projetos",
  "Location": "Sala de Reuniões A"
}
```

**Campos obrigatórios:**
- `Subject`: Título do evento
- `Start time`: Data/hora de início (formato ISO 8601)
- `End time`: Data/hora de fim (formato ISO 8601)
- `Time zone`: Timezone no formato IANA (ex: "America/Sao_Paulo", "UTC")

**Campos opcionais:**
- `Calendar id`: ID do calendário (se não fornecido, usa o calendário padrão)
- `Description`: Descrição do evento
- `Location`: Localização do evento

---

## Resposta Esperada do Power Automate

O Power Automate deve retornar:

```json
{
  "id": "AAMkAGI2...",
  "status": "success"
}
```

**Status Codes aceitos:**
- `200 OK`: Resposta padrão com o ID do evento
- `202 Accepted`: Resposta assíncrona (aceita mesmo com corpo vazio, mas recomendado incluir o `id`)

**Campos aceitos para o ID do evento:**
O sistema tenta extrair o ID do evento dos seguintes campos (nessa ordem):
- `id`
- `eventId`
- `event_id`
- `outlookEventId`
- `outlook_event_id`

O campo `id` é o ID do evento criado no Outlook, que será salvo no banco de dados.

---

## Troubleshooting

### Erro: "Failed to trigger Power Automate flow"

- Verifique se a URL do webhook está correta no `.env`
- Verifique se o flow está ativo no Power Automate
- Verifique os logs do Power Automate para ver erros específicos

### Evento não é criado no Outlook

- Verifique se o Power Automate tem permissões para criar eventos no Outlook
- Verifique se o usuário está autenticado corretamente no Power Automate
- Verifique os logs do Power Automate

---

## Notas Importantes

1. **Autenticação**: O Power Automate usa a autenticação do usuário que criou o flow. Certifique-se de que esse usuário tem permissões para criar eventos no Outlook.

2. **Timezone**: As datas são enviadas em formato ISO 8601 **sem informação de timezone** (ex: `2024-01-15T10:00:00`). O Power Automate usa o campo `Time zone` separado para interpretar corretamente o horário. O sistema converte automaticamente as datas para o timezone especificado antes de enviar.

3. **Retry**: O sistema não implementa retry automático. Se o Power Automate falhar, o erro será retornado ao usuário.

4. **Múltiplos Usuários**: Se você precisa criar eventos para diferentes usuários, considere passar o `user_email` no payload e configurar o Power Automate para usar esse email ao criar o evento.

---

## Recursos Adicionais

- [Power Automate HTTP Connector](https://learn.microsoft.com/en-us/connectors/connectors-native-http/)
- [Power Automate Webhooks](https://learn.microsoft.com/en-us/power-automate/guidance/planning/webhooks)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)

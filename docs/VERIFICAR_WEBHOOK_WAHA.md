# Verificação de Conectividade WAHA → Webhook

## ✅ Resultado dos Testes

### 1. Conectividade do Container
O container do WAHA **consegue acessar** o endpoint do webhook:

```bash
# Teste de conectividade - SUCESSO
docker exec waha curl http://host.docker.internal:8000/health
# Retorna: {"status":"healthy","services":{"api":"healthy","azure_openai":"healthy"}}

# Teste do endpoint webhook - SUCESSO
docker exec waha curl -X POST http://host.docker.internal:8000/api/waha/webhook \
  -H "Content-Type: application/json" \
  -d '{"test": "connection"}'
# Retorna: {"status":"ignored","reason":"No text or media content"}
```

**✅ Conclusão**: A conectividade de rede está funcionando corretamente!

### 2. Configuração do Webhook no WAHA

O WAHA está exigindo autenticação (API Key) para configurar o webhook. 

**URL do Webhook que deve ser configurada:**
```
http://host.docker.internal:8000/api/waha/webhook
```

**Importante**: 
- No Mac/Windows Docker, use `host.docker.internal` para acessar o host
- No Linux, pode ser necessário usar o IP do gateway Docker (ex: `172.17.0.1`)

## 🔧 Como Configurar o Webhook

### Opção 1: Via Interface Web do WAHA (Recomendado)

1. Acesse a interface web do WAHA:
   ```
   http://localhost:3000
   ```

2. Faça login (se necessário):
   - Username: `admin` (ou conforme configurado no `waha.env`)
   - Password: `admin123` (ou conforme configurado no `waha.env`)

3. Vá para a seção de **Webhooks** ou **Settings**

4. Configure o webhook URL:
   ```
   http://host.docker.internal:8000/api/waha/webhook
   ```

### Opção 2: Via API REST (requer API Key configurada)

Primeiro, configure a API Key no arquivo `waha.env`:

```bash
WAHA_API_KEY=sua-chave-aqui
```

Depois, reinicie o container:
```bash
cd waha
docker-compose restart
```

Então, configure o webhook:
```bash
curl -X POST "http://localhost:3000/api/webhook" \
  -H "X-Api-Key: sua-chave-aqui" \
  -H "Content-Type: application/json" \
  -d '{"url": "http://host.docker.internal:8000/api/waha/webhook"}'
```

### Opção 3: Usando o Script do Projeto

```bash
# Ative o ambiente virtual
source venv/bin/activate

# Configure o webhook
python scripts/configure_waha_webhook.py http://host.docker.internal:8000/api/waha/webhook
```

**Nota**: O script usa a API key do arquivo `.env` do projeto principal. Certifique-se de que a mesma key está configurada no `waha.env`.

## 🧪 Testar se o Webhook Está Funcionando

1. **Envie uma mensagem de teste no WhatsApp** para o número conectado ao WAHA

2. **Verifique os logs da aplicação**:
   ```bash
   tail -f logs/somosdobem.log
   ```

3. **Você deve ver logs como**:
   ```
   📥 Webhook recebido: {...}
   📱 Mensagem de 120363422582210706@g.us: Sua mensagem
   ✅ Mensagem permitida: grupo 120363422582210706@g.us está na lista permitida
   ```

4. **Verifique os logs do WAHA**:
   ```bash
   docker logs waha --tail 50
   ```

   Procure por logs de webhook sendo enviado:
   ```
   [INFO] Sending webhook to http://host.docker.internal:8000/api/waha/webhook
   ```

## 🔍 Troubleshooting

### Erro: "Unauthorized" ao configurar webhook

**Causa**: API Key não configurada ou incorreta no WAHA.

**Solução**:
1. Verifique se `WAHA_API_KEY` está configurada no `waha.env`
2. Reinicie o container: `docker-compose restart` (na pasta `waha/`)
3. Use a mesma API key no arquivo `.env` do projeto principal

### Webhook não recebe mensagens

1. **Verifique se o webhook está configurado**:
   ```bash
   curl -X GET "http://localhost:3000/api/webhook" \
     -H "X-Api-Key: sua-api-key"
   ```

2. **Verifique se a API está rodando**:
   ```bash
   curl http://localhost:8000/health
   ```

3. **Teste a conectividade do container**:
   ```bash
   docker exec waha curl http://host.docker.internal:8000/health
   ```

4. **Verifique os logs do WAHA** para ver se há erros ao enviar webhook:
   ```bash
   docker logs waha | grep -i webhook
   ```

### Mensagens não chegam ao webhook

- Verifique se o grupo/número está na lista `ALLOWED_TEST_NUMBERS` ou `ALLOWED_TEST_GROUPS`
- Verifique os logs da aplicação para ver se há erros de processamento
- Verifique se o formato da mensagem do WAHA está correto

## 📝 Resumo

✅ **Conectividade**: Container WAHA consegue acessar a API  
✅ **Endpoint**: `/api/waha/webhook` está funcionando  
⚠️ **Configuração**: Webhook precisa ser configurado no WAHA (via interface web ou API)  
🔑 **Autenticação**: API Key precisa estar configurada no `waha.env`

**Próximo passo**: Configure o webhook no WAHA usando uma das opções acima.


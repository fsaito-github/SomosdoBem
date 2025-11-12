# 📋 Guia de Verificação de Logs

## 1. Logs da API FastAPI

### Opção A: Ver logs em arquivo (recomendado)
```bash
# Ver logs completos
tail -f logs/somosdobem.log

# Ver últimas 50 linhas
tail -n 50 logs/somosdobem.log

# Buscar por webhook
grep -i "webhook" logs/somosdobem.log

# Buscar por erro
grep -i "error\|erro" logs/somosdobem.log
```

### Opção B: Ver logs do processo (se rodando em background)
```bash
# Encontrar PID do processo
ps aux | grep "uvicorn src.api.main"

# Ver saída do processo (se houver redirecionamento)
# Ou verificar stderr/stdout do processo
```

### Opção C: Rodar API em foreground para ver logs
```bash
cd /Users/fabiosaito/SomosdoBem
source venv/bin/activate
uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000
```

## 2. Logs do WAHA

### Ver logs em tempo real
```bash
# Todos os logs
docker logs waha -f

# Apenas webhooks
docker logs waha -f | grep -i "webhook"

# Apenas erros
docker logs waha -f | grep -i "error"

# Últimas 100 linhas
docker logs waha --tail 100
```

### Filtrar logs específicos
```bash
# Tentativas de envio de webhook
docker logs waha -f | grep -E "Sending POST|Error sending|webhook"

# Mensagens recebidas
docker logs waha -f | grep -i "message"

# Status da sessão
docker logs waha -f | grep -i "session\|status"
```

## 3. Logs Combinados (WAHA + API)

### Ver ambos simultaneamente
```bash
# Terminal 1: Logs do WAHA
docker logs waha -f

# Terminal 2: Logs da API
tail -f logs/somosdobem.log
```

## 4. Testar e Ver Logs

### Testar webhook e ver logs
```bash
# Terminal 1: Monitorar logs da API
tail -f logs/somosdobem.log

# Terminal 2: Enviar requisição de teste
curl -X POST http://localhost:8000/api/waha/webhook \
  -H 'Content-Type: application/json' \
  -d '{
    "payload": {
      "from": "5511999999999",
      "body": "Lembre-me de ir ao médico amanhã às 10h",
      "to": "5511888888888",
      "fromMe": false,
      "hasMedia": false
    }
  }'
```

## 5. Comandos Úteis

### Verificar se API está rodando
```bash
# Ver processo
ps aux | grep uvicorn

# Ver porta
lsof -i :8000

# Testar health
curl http://localhost:8000/health
```

### Limpar logs antigos
```bash
# Limpar arquivo de log (cuidado!)
> logs/somosdobem.log

# Ou remover logs antigos
rm logs/somosdobem.log.*
```

### Buscar padrões específicos
```bash
# Buscar por número de telefone
grep "5511999999999" logs/somosdobem.log

# Buscar por evento criado
grep "Evento criado" logs/somosdobem.log

# Buscar por Power Automate
grep "Power Automate" logs/somosdobem.log
```

## 6. Estrutura dos Logs

Os logs seguem este formato:
```
2025-11-12 10:30:45 - src.api.routes.waha_webhook - INFO - 📥 Webhook recebido: {...}
2025-11-12 10:30:45 - src.api.routes.waha_webhook - INFO - 📱 Mensagem de 5511999999999: Lembre-me...
2025-11-12 10:30:45 - src.api.routes.waha_webhook - INFO - ✅ Mensagem aprovada para processamento: 5511999999999
2025-11-12 10:30:45 - src.api.routes.waha_webhook - INFO - 🤖 Processando mensagem com IA...
2025-11-12 10:30:46 - src.api.routes.waha_webhook - INFO - ✅ IA extraiu: {...}
2025-11-12 10:30:46 - src.api.routes.waha_webhook - INFO - 📅 Parseando data e hora: date=2025-11-13, time=10:00
2025-11-12 10:30:46 - src.api.routes.waha_webhook - INFO - ✅ Data/hora parseadas: start=2025-11-13 10:00:00-03:00
2025-11-12 10:30:46 - src.api.routes.waha_webhook - INFO - 🔄 Chamando Power Automate para criar evento...
2025-11-12 10:30:47 - src.api.routes.waha_webhook - INFO - ✅ Power Automate respondeu: {...}
2025-11-12 10:30:47 - src.api.routes.waha_webhook - INFO - 💾 Salvando evento no banco de dados...
2025-11-12 10:30:47 - src.api.routes.waha_webhook - INFO - ✅ Evento salvo no banco: ID 1, Outlook ID: AAMkAGI2...
2025-11-12 10:30:47 - src.api.routes.waha_webhook - INFO - 📤 Enviando mensagem de confirmação para 5511999999999...
2025-11-12 10:30:47 - src.api.routes.waha_webhook - INFO - ✅ Mensagem de confirmação enviada com sucesso
2025-11-12 10:30:47 - src.api.routes.waha_webhook - INFO - ✅ Webhook processado com sucesso. Event ID: AAMkAGI2..., DB Event ID: 1
```


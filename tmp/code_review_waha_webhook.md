# Code Review: waha_webhook.py

## Resumo
Análise do arquivo `src/api/routes/waha_webhook.py` focando em oportunidades de otimização e simplificação.

---

## 🔴 Problemas Críticos

### 1. Criação Repetida de WAHAClient (Alto Impacto)
**Localização**: Linhas 171, 184, 212, 225, 249, 276, 322

**Problema**: `WAHAClient()` é instanciado 7 vezes no mesmo handler. Cada instância cria um novo `httpx.AsyncClient`, consumindo recursos desnecessariamente.

**Impacto**: 
- Desperdício de recursos (criação de clientes HTTP)
- Potencial problema de conexões não fechadas
- Código mais lento

**Solução**: Criar uma única instância no início da função e reutilizá-la.

```python
# No início da função, após extrair from_number
waha_client = WAHAClient()
```

---

### 2. Código Duplicado para Envio de Mensagens de Erro (Alto Impacto)
**Localização**: Padrão repetido nas linhas 170-176, 183-189, 211-217, 224-230, 248-254, 275-281

**Problema**: O mesmo bloco de código é repetido 6 vezes:
```python
error_message = format_error_message("ai")
waha_client = WAHAClient()
try:
    await send_whatsapp_message(waha_client, from_number, error_message)
except Exception:
    logger.error(f"❌ Falha ao enviar mensagem de erro via WhatsApp")
```

**Impacto**: 
- Violação do princípio DRY
- Dificulta manutenção
- Aumenta chance de bugs

**Solução**: Extrair para função auxiliar:
```python
async def _send_error_message(
    waha_client: WAHAClient,
    from_number: str,
    error_type: str,
) -> None:
    """Send error message to user via WhatsApp."""
    error_message = format_error_message(error_type)
    try:
        await send_whatsapp_message(waha_client, from_number, error_message)
    except Exception:
        logger.error(f"❌ Falha ao enviar mensagem de erro via WhatsApp")
```

---

### 3. Extração Repetida de description e location (Médio Impacto)
**Localização**: Linhas 234-235, 288-289, 310-311

**Problema**: A mesma lógica de extração é repetida 3 vezes:
```python
description = event_info.get("description", "").strip() if event_info.get("description") else None
location = event_info.get("location", "").strip() if event_info.get("location") else None
```

**Solução**: Extrair uma vez após validação e reutilizar:
```python
def _extract_optional_field(event_info: Dict[str, Any], field: str) -> Optional[str]:
    """Extract and clean optional field from event_info."""
    value = event_info.get(field)
    return value.strip() if value else None

# Usar uma vez após validação
description = _extract_optional_field(event_info, "description")
location = _extract_optional_field(event_info, "location")
```

---

## 🟡 Problemas de Design

### 4. Modelo WAHAWebhookMessage Não Utilizado
**Localização**: Linhas 30-40

**Problema**: O modelo Pydantic `WAHAWebhookMessage` é definido mas nunca usado. A função recebe `Dict[str, Any]` diretamente.

**Solução**: 
- Opção A: Usar o modelo para validação automática
- Opção B: Remover se não for necessário

**Recomendação**: Usar o modelo para validação e type safety.

---

### 5. Import Dentro de Função
**Localização**: Linha 198

**Problema**: `from src.utils.config import get_settings` é importado dentro da função.

**Solução**: Mover para o topo do arquivo com os outros imports.

---

### 6. Lógica Complexa de Validação de Número Permitido
**Localização**: Linhas 119-124

**Problema**: Loop com múltiplas condições pode ser simplificado.

**Solução**: Usar `any()` com generator expression:
```python
is_allowed = any(
    from_number == allowed 
    or from_number.endswith(f"@{allowed}") 
    or from_number.startswith(f"{allowed}@")
    for allowed in ALLOWED_TEST_NUMBERS
)
```

---

### 7. Lógica Complexa de Extração de from_number para Grupos
**Localização**: Linhas 93-101

**Problema**: Lógica aninhada difícil de ler:
```python
if participant:
    from_number = participant.split("@")[0] if "@" in participant else participant
elif author:
    from_number = author.split(":")[0].split("@")[0] if ":" in author else author.split("@")[0] if "@" in author else author
```

**Solução**: Extrair para função auxiliar:
```python
def _extract_sender_from_group(payload: Dict[str, Any]) -> Optional[str]:
    """Extract sender number from group message payload."""
    participant = payload.get("participant", "")
    author = payload.get("author", "")
    
    if participant:
        return participant.split("@")[0]
    if author:
        # Handle format: "number:number@c.us" or "number@c.us"
        parts = author.split(":")[0] if ":" in author else author
        return parts.split("@")[0]
    return None
```

---

## 🟢 Melhorias de Código

### 8. Tratamento de Exceções Mais Específico
**Localização**: Múltiplos blocos try/except genéricos

**Problema**: `except Exception` captura tudo, dificultando debugging.

**Solução**: Capturar exceções específicas quando possível, ou pelo menos logar o tipo da exceção.

---

### 9. Constante ALLOWED_TEST_NUMBERS como Configuração
**Localização**: Linhas 113-116

**Problema**: Números hardcoded no código.

**Solução**: Mover para configuração (settings) ou variável de ambiente.

---

### 10. Validação de WhatsApp ID Pode Ser Simplificada
**Localização**: Linhas 133-145

**Problema**: Lógica condicional pode ser simplificada:
```python
if "@" in from_number:
    numeric_part = from_number.split("@")[0]
    validate_whatsapp_id(numeric_part)
else:
    validate_whatsapp_id(from_number)
```

**Solução**:
```python
numeric_part = from_number.split("@")[0] if "@" in from_number else from_number
validate_whatsapp_id(numeric_part)
```

---

### 11. Verificação de Bot Message Pode Ser Extraída
**Localização**: Linhas 72-78

**Problema**: Lógica de detecção de mensagem do bot pode ser reutilizada.

**Solução**: Extrair para função:
```python
def _is_bot_message(text: str) -> bool:
    """Check if message is from bot (confirmation or error)."""
    if not text:
        return False
    bot_indicators = [
        "✅",
        "*Evento criado",
        "Evento criado com sucesso",
        "Desculpe, não consegui",
        "Desculpe, ocorreu um erro",
    ]
    return any(text.startswith(indicator) or indicator in text for indicator in bot_indicators)
```

---

## 📊 Métricas de Complexidade

- **Linhas de código**: 337
- **Complexidade ciclomática**: Alta (múltiplos níveis de aninhamento)
- **Duplicação de código**: ~40 linhas duplicadas
- **Instâncias de cliente criadas**: 7 (deveria ser 1)

---

## 🎯 Priorização de Refatoração

### Alta Prioridade (Fazer Primeiro)
1. ✅ Criar WAHAClient uma única vez
2. ✅ Extrair função para envio de mensagens de erro
3. ✅ Extrair função para campos opcionais (description/location)

### Média Prioridade
4. ✅ Simplificar lógica de validação de número permitido
5. ✅ Extrair função para extração de sender em grupos
6. ✅ Mover import para topo do arquivo
7. ✅ Usar modelo WAHAWebhookMessage ou removê-lo

### Baixa Prioridade (Melhorias)
8. ✅ Mover ALLOWED_TEST_NUMBERS para configuração
9. ✅ Melhorar tratamento de exceções
10. ✅ Extrair função para detecção de bot message

---

## 📝 Resumo de Impacto Esperado

Após as refatorações de alta prioridade:
- **Redução de código**: ~50 linhas
- **Melhoria de performance**: Redução de criação de clientes HTTP
- **Melhoria de manutenibilidade**: Código mais limpo e DRY
- **Redução de bugs**: Menos duplicação = menos pontos de falha


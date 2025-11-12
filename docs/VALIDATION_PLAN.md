# 📋 Plano de Validações para Criação de Eventos

## Objetivo
Garantir que apenas eventos com informações completas e corretas sejam criados no sistema, evitando dados inválidos, incompletos ou inconsistentes.

---

## 1. Validações Pré-Processamento (Antes da IA)

### 1.1 Validação da Mensagem de Entrada
- ✅ **Mensagem não vazia**: Verificar se há conteúdo de texto
- ✅ **Tamanho mínimo**: Mensagem deve ter pelo menos 3 caracteres (ex: "hoje 10h")
- ✅ **Tamanho máximo**: Mensagem não deve exceder 1000 caracteres
- ✅ **Caracteres válidos**: Verificar se não contém apenas espaços ou caracteres especiais inválidos
- ✅ **Mensagens de bot**: Ignorar mensagens de confirmação/erro do próprio bot

**Localização**: `src/api/routes/waha_webhook.py` (após extração do texto)

---

## 2. Validações Pós-IA (Dados Extraídos)

### 2.1 Validação de Presença de Campos Obrigatórios
- ✅ **Title**: Deve existir e não estar vazio após trim
- ✅ **Date**: Deve existir e não estar vazio após trim
- ✅ **Time**: Deve existir e não estar vazio após trim

### 2.2 Validação de Formato de Campos
- ✅ **Title**:
  - Não pode ser apenas espaços
  - Tamanho mínimo: 2 caracteres
  - Tamanho máximo: 255 caracteres
  - Não pode conter apenas números ou caracteres especiais
  - Deve ter pelo menos uma letra ou palavra significativa

- ✅ **Date**:
  - Formato esperado: `YYYY-MM-DD`
  - Validar formato com regex: `^\d{4}-\d{2}-\d{2}$`
  - Validar valores (mês 01-12, dia válido para o mês)
  - Não pode ser data muito antiga (ex: antes de 2020)
  - Não pode ser data muito futura (ex: mais de 5 anos no futuro)

- ✅ **Time**:
  - Formato esperado: `HH:MM`
  - Validar formato com regex: `^\d{2}:\d{2}$`
  - Hora: 00-23
  - Minuto: 00-59

### 2.3 Validação de Campos Opcionais
- ✅ **Description**:
  - Se presente, tamanho máximo: 10000 caracteres
  - Não pode ser apenas espaços

- ✅ **Location**:
  - Se presente, tamanho máximo: 255 caracteres
  - Não pode ser apenas espaços

**Localização**: `src/api/routes/waha_webhook.py` (após extração da IA)

---

## 3. Validações de Data e Hora (Após Parsing)

### 3.1 Validação de Datetime Parsed
- ✅ **Start time**: Deve ser um datetime válido com timezone
- ✅ **End time**: Deve ser um datetime válido com timezone
- ✅ **Start < End**: Hora de início deve ser anterior à hora de fim
- ✅ **Duração mínima**: Evento deve ter pelo menos 15 minutos de duração
- ✅ **Duração máxima**: Evento não deve exceder 24 horas
- ✅ **Data no passado**: 
  - Permitir eventos no passado? (configurável)
  - Se não permitir, rejeitar eventos com start_time < now()
  - Se permitir, avisar mas permitir (ex: "lembrete de evento passado")

### 3.2 Validações de Lógica de Negócio
- ✅ **Horário comercial**: 
  - Opcional: Validar se está dentro de horário comercial (ex: 08:00-20:00)
  - Se fora, avisar mas permitir

- ✅ **Fins de semana**: 
  - Opcional: Validar se é fim de semana
  - Se for, avisar mas permitir

**Localização**: `src/api/routes/waha_webhook.py` (após parsing de data/hora)

---

## 4. Validações Antes de Chamar Power Automate

### 4.1 Validação Final dos Dados
- ✅ **Usar `validate_event_data()`**: Chamar função existente em `src/utils/validators.py`
- ✅ **Verificar timezone**: Garantir que start_time e end_time têm timezone configurado
- ✅ **Verificar valores None**: Garantir que campos obrigatórios não são None

### 4.2 Validação de Conectividade
- ✅ **Power Automate URL**: Verificar se `POWER_AUTOMATE_WEBHOOK_URL` está configurado
- ✅ **Timeout**: Configurar timeout apropriado (30s)

**Localização**: `src/api/routes/waha_webhook.py` (antes de chamar Power Automate)

---

## 5. Validações de Resposta do Power Automate

### 5.1 Validação de Status Code
- ✅ **200 OK**: Resposta bem-sucedida
- ✅ **202 Accepted**: Resposta assíncrona (aceita)
- ✅ **4xx/5xx**: Tratar como erro

### 5.2 Validação de Resposta JSON
- ✅ **Estrutura válida**: Verificar se resposta é JSON válido
- ✅ **Event ID**: Se presente, validar formato (não vazio, tamanho razoável)
- ✅ **Status**: Verificar campo `status` se presente

**Localização**: `src/clients/power_automate_client.py`

---

## 6. Validações Antes de Salvar no Banco

### 6.1 Validação de Dados para DB
- ✅ **User ID**: Deve existir e ser válido
- ✅ **Title**: Re-validar (não pode ser None ou vazio)
- ✅ **Start/End time**: Re-validar (não podem ser None)
- ✅ **Outlook Event ID**: Se presente, validar formato

### 6.2 Validação de Constraints do Banco
- ✅ **Foreign Key**: User ID deve existir na tabela users
- ✅ **Unique constraints**: Verificar se não viola constraints únicas (se houver)

**Localização**: `src/repositories/event_repository.py` e `src/api/routes/waha_webhook.py`

---

## 7. Tratamento de Erros e Mensagens ao Usuário

### 7.1 Mensagens de Erro Específicas
- ✅ **Mensagem muito curta**: "Por favor, forneça mais detalhes sobre o evento"
- ✅ **Dados faltando**: "Não consegui identificar [título/data/hora]. Por favor, tente novamente"
- ✅ **Data inválida**: "A data informada não é válida. Use formato: 'amanhã às 10h' ou '15/12 às 14h'"
- ✅ **Hora inválida**: "A hora informada não é válida. Use formato: '10h', '14:30', etc."
- ✅ **Data no passado**: "A data informada já passou. Deseja criar um lembrete mesmo assim?"
- ✅ **Duração inválida**: "O evento deve ter entre 15 minutos e 24 horas de duração"
- ✅ **Erro Power Automate**: "Não consegui criar o evento no calendário. Tente novamente mais tarde"

### 7.2 Logs Detalhados
- ✅ **Log de cada validação**: Registrar qual validação falhou
- ✅ **Log de dados extraídos**: Registrar dados antes e depois da validação
- ✅ **Log de erros**: Registrar stack trace completo para debugging

**Localização**: `src/utils/message_formatter.py` e `src/api/routes/waha_webhook.py`

---

## 8. Implementação Sugerida

### 8.1 Criar Função de Validação Completa
```python
# src/utils/event_validator.py (novo arquivo)
def validate_extracted_event_info(event_info: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
    """
    Valida dados extraídos pela IA antes de processar.
    
    Returns:
        Tuple[bool, Optional[str]]: (is_valid, error_message)
    """
    # Implementar todas as validações da seção 2
    pass

def validate_parsed_datetime(start_time: datetime, end_time: datetime) -> Tuple[bool, Optional[str]]:
    """
    Valida datetimes parseados.
    
    Returns:
        Tuple[bool, Optional[str]]: (is_valid, error_message)
    """
    # Implementar todas as validações da seção 3
    pass
```

### 8.2 Atualizar Webhook Handler
- Adicionar validação pré-IA (seção 1)
- Melhorar validação pós-IA (seção 2)
- Adicionar validação após parsing (seção 3)
- Usar `validate_event_data()` antes de Power Automate (seção 4)
- Melhorar tratamento de erros (seção 7)

### 8.3 Atualizar Message Formatter
- Adicionar mensagens de erro específicas (seção 7.1)

---

## 9. Ordem de Execução das Validações

```
1. Validação da mensagem de entrada (pré-IA)
   ↓
2. Processamento pela IA
   ↓
3. Validação de campos extraídos (pós-IA)
   ↓
4. Parsing de data/hora
   ↓
5. Validação de datetimes parseados
   ↓
6. Validação final com validate_event_data()
   ↓
7. Chamada ao Power Automate
   ↓
8. Validação da resposta do Power Automate
   ↓
9. Validação antes de salvar no banco
   ↓
10. Salvar no banco
```

---

## 10. Configurações Opcionais

### 10.1 Variáveis de Ambiente
- `ALLOW_PAST_EVENTS`: Permitir eventos no passado (default: false)
- `MIN_EVENT_DURATION_MINUTES`: Duração mínima em minutos (default: 15)
- `MAX_EVENT_DURATION_HOURS`: Duração máxima em horas (default: 24)
- `VALIDATE_BUSINESS_HOURS`: Validar horário comercial (default: false)
- `BUSINESS_HOURS_START`: Início horário comercial (default: "08:00")
- `BUSINESS_HOURS_END`: Fim horário comercial (default: "20:00")

---

## 11. Testes Sugeridos

### 11.1 Testes Unitários
- Testar cada função de validação isoladamente
- Testar casos de borda (datas inválidas, horas inválidas, etc.)
- Testar mensagens muito curtas/longas

### 11.2 Testes de Integração
- Testar fluxo completo com dados válidos
- Testar fluxo completo com dados inválidos
- Testar diferentes formatos de mensagem

---

## 12. Priorização de Implementação

### Fase 1 (Crítico - Implementar Primeiro)
1. ✅ Validação de campos obrigatórios pós-IA (2.1)
2. ✅ Validação de formato de data/hora (2.2)
3. ✅ Validação Start < End (3.1)
4. ✅ Usar `validate_event_data()` antes de Power Automate (4.1)

### Fase 2 (Importante)
5. ✅ Validação de tamanho de mensagem (1.1)
6. ✅ Validação de título (2.2 - title)
7. ✅ Validação de duração mínima/máxima (3.1)
8. ✅ Mensagens de erro específicas (7.1)

### Fase 3 (Melhorias)
9. ⚠️ Validação de data no passado (3.1)
10. ⚠️ Validação de horário comercial (3.2)
11. ⚠️ Configurações opcionais (10.1)

---

## 13. Checklist de Implementação

- [x] Criar `src/utils/event_validator.py` com funções de validação ✅
- [ ] Adicionar validação pré-IA no webhook handler (Fase 2)
- [x] Melhorar validação pós-IA no webhook handler ✅
- [x] Adicionar validação após parsing de datetime ✅
- [x] Integrar `validate_event_data()` antes de Power Automate ✅
- [ ] Adicionar mensagens de erro específicas no message_formatter (Fase 2)
- [x] Adicionar logs detalhados em cada etapa ✅
- [ ] Criar testes unitários para validações (Pendente)
- [ ] Criar testes de integração para fluxo completo (Pendente)
- [x] Documentar configurações opcionais no README ✅

**Status**: Fase 1 (Fundamentais) - ✅ COMPLETA | Fase 2 (Importantes) - ⚠️ Pendente

---

## 14. Exemplos de Casos de Teste

### Casos Válidos
- ✅ "Reunião amanhã às 10h"
- ✅ "Consulta médica dia 15/12 às 14:30"
- ✅ "Evento hoje às 15h com descrição e localização"

### Casos Inválidos
- ❌ "Rs" (muito curto, sem informações)
- ❌ "Reunião" (sem data/hora)
- ❌ "Amanhã" (sem hora)
- ❌ "10h" (sem título/data)
- ❌ "Evento em 2020-01-01 às 10:00" (data muito antiga)
- ❌ "Evento em 2030-01-01 às 10:00" (data muito futura)
- ❌ "Evento amanhã às 25:00" (hora inválida)
- ❌ "Evento amanhã às 10h até 09h" (end < start)

---

**Última atualização**: 2025-11-12
**Status**: Plano criado, aguardando implementação


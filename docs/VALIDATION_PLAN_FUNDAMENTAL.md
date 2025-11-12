# 🔴 Validações Fundamentais vs Importantes vs Opcionais

## 🚨 FUNDAMENTAIS (Críticas - Implementar Primeiro)

Estas validações são **absolutamente necessárias** para evitar:
- Erros de integridade de dados
- Falhas no sistema (ex: chamadas a APIs com dados inválidos)
- Dados inconsistentes no banco de dados
- Eventos inválidos criados no Outlook

---

### 1. ✅ Validação de Presença de Campos Obrigatórios (JÁ IMPLEMENTADO)
**Status**: ✅ Implementado em `waha_webhook.py` (linhas 174-188)

- **Title**: Deve existir e não estar vazio após trim
- **Date**: Deve existir e não estar vazio após trim  
- **Time**: Deve existir e não estar vazio após trim

**Por que é fundamental**: Sem esses campos, não é possível criar um evento válido.

---

### 2. ✅ Validação de Formato de Data (CRÍTICO)
**Status**: ✅ **IMPLEMENTADO** em `src/utils/event_validator.py` → `validate_date_format()`

- **Formato**: `YYYY-MM-DD` (regex: `^\d{4}-\d{2}-\d{2}$`)
- **Valores válidos**: 
  - Mês: 01-12
  - Dia: válido para o mês (ex: não pode ser 31/02)
  - Ano: razoável (2020 até 5 anos no futuro)

**Por que é fundamental**: Data inválida causa erro no parsing e pode quebrar o sistema.

**Implementação**: Valida formato com regex, valores com `datetime.strptime()`, e range de anos.

---

### 3. ✅ Validação de Formato de Hora (CRÍTICO)
**Status**: ✅ **IMPLEMENTADO** em `src/utils/event_validator.py` → `validate_time_format()`

- **Formato**: `HH:MM` (regex: `^\d{2}:\d{2}$`)
- **Valores válidos**:
  - Hora: 00-23
  - Minuto: 00-59

**Por que é fundamental**: Hora inválida causa erro no parsing e pode quebrar o sistema.

**Implementação**: Valida formato com regex e valores (hora 00-23, minuto 00-59).

---

### 4. ✅ Validação Start < End (CRÍTICO)
**Status**: ✅ **IMPLEMENTADO** em `src/api/routes/waha_webhook.py` (linhas 237-254)

- **Regra**: `start_time < end_time`
- **Por que é fundamental**: Evento com end < start é logicamente inválido e pode causar erro no Power Automate/Outlook.

**Implementação**: Chamada de `validate_event_data()` antes de Power Automate + validação em `validate_parsed_datetime()`.

---

### 5. ✅ Validação de Título (CRÍTICO)
**Status**: ✅ **IMPLEMENTADO** em `src/utils/event_validator.py` → `validate_title()`

- **Tamanho mínimo**: 2 caracteres (não pode ser apenas 1 letra)
- **Tamanho máximo**: 255 caracteres (limite do banco de dados)
- **Não pode ser apenas espaços**: Após trim, deve ter conteúdo
- **Deve ter pelo menos uma letra**: Não pode ser apenas números ou caracteres especiais

**Por que é fundamental**: 
- Título vazio ou muito longo pode causar erro no banco de dados
- Título inválido pode causar erro no Power Automate

**Implementação**: Valida tamanho, conteúdo e presença de letras.

---

### 6. ✅ Validação de Datetime Parsed (CRÍTICO)
**Status**: ✅ **IMPLEMENTADO** em `src/utils/event_validator.py` → `validate_parsed_datetime()`

- **Start time**: Deve ser datetime válido com timezone
- **End time**: Deve ser datetime válido com timezone
- **Não pode ser None**: Ambos devem existir após parsing
- **Start < End**: Valida que início é anterior ao fim

**Por que é fundamental**: Datetime None ou inválido causará erro ao chamar Power Automate.

**Implementação**: Valida presença, timezone e relação start < end.

---

### 7. ✅ Usar `validate_event_data()` Antes de Power Automate (CRÍTICO)
**Status**: ✅ **IMPLEMENTADO** em `src/api/routes/waha_webhook.py` (linhas 237-254)

- **Ação**: Chamar `validate_event_data(title, start_time, end_time, description)` antes de chamar Power Automate
- **Por que é fundamental**: Esta função já valida:
  - Título não vazio
  - Título <= 255 caracteres
  - Start < End
  - Description <= 10000 caracteres

**Implementação**: Chamada obrigatória antes de qualquer chamada ao Power Automate.

---

## 📋 IMPORTANTES (Devem ser implementadas, mas não bloqueiam funcionamento básico)

### 8. ⚠️ Validação de Tamanho de Mensagem
- **Tamanho mínimo**: 3 caracteres (evita processar mensagens muito curtas como "Rs")
- **Tamanho máximo**: 1000 caracteres (evita processar mensagens muito longas)

**Por que é importante**: Evita processar mensagens que claramente não são comandos de evento.

---

### 9. ⚠️ Validação de Duração Mínima
- **Regra**: Evento deve ter pelo menos 15 minutos de duração

**Por que é importante**: Eventos muito curtos podem ser erros de interpretação.

---

### 10. ⚠️ Validação de Duração Máxima
- **Regra**: Evento não deve exceder 24 horas

**Por que é importante**: Eventos muito longos podem ser erros de interpretação.

---

### 11. ⚠️ Validação de Campos Opcionais (se presentes)
- **Description**: Se presente, <= 10000 caracteres, não apenas espaços
- **Location**: Se presente, <= 255 caracteres, não apenas espaços

**Por que é importante**: Evita erros no banco de dados se campos opcionais forem inválidos.

---

## 💡 OPCIONAIS (Melhorias, podem ser implementadas depois)

### 12. ⚪ Validação de Data no Passado
- **Regra**: Opcional - rejeitar ou avisar sobre eventos no passado

**Por que é opcional**: Pode ser útil criar lembretes de eventos passados.

---

### 13. ⚪ Validação de Horário Comercial
- **Regra**: Opcional - avisar se evento está fora do horário comercial

**Por que é opcional**: Eventos podem ser criados fora do horário comercial.

---

### 14. ⚪ Validação de Fins de Semana
- **Regra**: Opcional - avisar se evento é em fim de semana

**Por que é opcional**: Eventos podem ser criados em fins de semana.

---

### 15. ⚪ Validação de Range de Data
- **Regra**: Opcional - rejeitar datas muito antigas (antes de 2020) ou muito futuras (mais de 5 anos)

**Por que é opcional**: Pode ser útil criar eventos para datas distantes.

---

## 📊 Resumo

### 🔴 FUNDAMENTAIS (7 validações)
1. ✅ Presença de campos obrigatórios (IMPLEMENTADO)
2. ✅ Formato de data (IMPLEMENTADO)
3. ✅ Formato de hora (IMPLEMENTADO)
4. ✅ Start < End (IMPLEMENTADO)
5. ✅ Validação de título (IMPLEMENTADO)
6. ✅ Datetime parsed válido (IMPLEMENTADO)
7. ✅ Usar `validate_event_data()` antes de Power Automate (IMPLEMENTADO)

**Status Geral**: ✅ **TODAS AS VALIDAÇÕES FUNDAMENTAIS FORAM IMPLEMENTADAS**

### 📋 IMPORTANTES (4 validações)
8. ⚠️ Tamanho de mensagem
9. ⚠️ Duração mínima
10. ⚠️ Duração máxima
11. ⚠️ Campos opcionais (se presentes)

### 💡 OPCIONAIS (4 validações)
12. ⚪ Data no passado
13. ⚪ Horário comercial
14. ⚪ Fins de semana
15. ⚪ Range de data

---

## 🎯 Status de Implementação

### ✅ Fase 1 - FUNDAMENTAIS (TODAS IMPLEMENTADAS)
1. ✅ Validação de formato de data (regex + valores válidos) - `validate_date_format()`
2. ✅ Validação de formato de hora (regex + valores válidos) - `validate_time_format()`
3. ✅ Validação de título (tamanho min/max, não apenas espaços) - `validate_title()`
4. ✅ **Chamada de `validate_event_data()` antes de Power Automate** - Implementado
5. ✅ Validação de datetimes parseados (None, timezone, start < end) - `validate_parsed_datetime()`

**Arquivos criados/modificados**:
- `src/utils/event_validator.py` (NOVO) - Funções de validação
- `src/api/routes/waha_webhook.py` (ATUALIZADO) - Integração das validações

### Fase 2 - IMPORTANTES (Implementar depois)
6. ⚠️ Validação de tamanho de mensagem
7. ⚠️ Validação de duração mínima/máxima
8. ⚠️ Validação de campos opcionais

### Fase 3 - OPCIONAIS (Implementar quando necessário)
9. ⚪ Validações de lógica de negócio (horário comercial, fins de semana, etc.)

---

## 🔧 Implementação Sugerida

### Criar função de validação de formato
```python
# src/utils/event_validator.py (novo arquivo)
def validate_date_format(date_str: str) -> bool:
    """Valida formato YYYY-MM-DD e valores."""
    import re
    from datetime import datetime
    
    if not re.match(r'^\d{4}-\d{2}-\d{2}$', date_str):
        return False
    
    try:
        datetime.strptime(date_str, '%Y-%m-%d')
        return True
    except ValueError:
        return False

def validate_time_format(time_str: str) -> bool:
    """Valida formato HH:MM e valores."""
    import re
    
    if not re.match(r'^\d{2}:\d{2}$', time_str):
        return False
    
    hour, minute = map(int, time_str.split(':'))
    return 0 <= hour <= 23 and 0 <= minute <= 59

def validate_title(title: str) -> bool:
    """Valida título do evento."""
    if not title or not title.strip():
        return False
    
    title = title.strip()
    if len(title) < 2 or len(title) > 255:
        return False
    
    # Deve ter pelo menos uma letra
    if not any(c.isalpha() for c in title):
        return False
    
    return True
```

### Atualizar webhook handler
```python
# src/api/routes/waha_webhook.py
# Após extração da IA:
1. Validar formato de data
2. Validar formato de hora
3. Validar título
4. Fazer parsing
5. Validar datetimes não são None
6. Chamar validate_event_data() antes de Power Automate
```

---

**Última atualização**: 2025-11-12


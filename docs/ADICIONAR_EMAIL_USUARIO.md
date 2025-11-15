# Como Adicionar Email ao Usuário

Para que o endpoint do Power Platform identifique automaticamente o usuário pelo email do `organizer`, você precisa cadastrar o email no banco de dados.

## Opção 1: Usando o Script (Recomendado)

```bash
# Se você souber o user_id
python scripts/add_user_email.py 1 tmp.fabio.saito@somosdobem.org.br

# Se você souber apenas o WhatsApp ID
python scripts/add_user_email.py 5511999999999 tmp.fabio.saito@somosdobem.org.br
```

## Opção 2: Via SQL Direto

Conecte-se ao banco de dados PostgreSQL e execute:

```sql
-- Atualizar por user_id
UPDATE users SET email = 'tmp.fabio.saito@somosdobem.org.br' WHERE id = 1;

-- Ou atualizar por whatsapp_id
UPDATE users SET email = 'tmp.fabio.saito@somosdobem.org.br' WHERE whatsapp_id = '5511999999999';
```

## Opção 3: Verificar Usuários Existentes

Para ver quais usuários existem no banco:

```sql
SELECT id, whatsapp_id, name, phone_number, email FROM users;
```

## Verificação

Após adicionar o email, você pode testar novamente. O endpoint identificará automaticamente o usuário pelo email `tmp.fabio.saito@somosdobem.org.br` que vem no campo `organizer` dos eventos.


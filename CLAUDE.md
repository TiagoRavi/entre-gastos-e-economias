# Entre Gastos e Economias

App de finanças pessoais (multiusuário): contas, transações, transferências,
categorias, orçamentos mensais, dashboard de indicadores e um assistente
financeiro com a API da OpenAI. Código, comentários, commits e mensagens ao
usuário em **português**.

## Stack

- **Backend:** Python 3.11, FastAPI, SQLAlchemy (sync), Alembic, PostgreSQL 15,
  JWT (python-jose), passlib/bcrypt. Driver `psycopg` (v3).
- **Frontend:** `frontend/` — React 19, Vite 7, TypeScript, axios,
  react-router 7, Recharts.
- **Infra:** Docker Compose: `api` (porta 8006), `postgres` (5433),
  `backup` (`pg_dump` de hora em hora em `backups/`).

## Comandos

```bash
# Subir tudo (o entrypoint roda `alembic upgrade head` e depois o uvicorn)
docker compose up -d --build

# Testes do backend (banco finance_test, NÃO usa o .env)
docker compose -f docker-compose.yml -f docker-compose.test.yml --profile test run --rm --build tests

# Um teste específico
docker compose -f docker-compose.yml -f docker-compose.test.yml --profile test run --rm --build tests \
  sh -c "pip install -q --user -r requirements-dev.txt -c requirements.lock.txt && python -m pytest tests/test_rules.py -q"

# Frontend
cd frontend && npm run dev     # http://localhost:5173
cd frontend && npm run lint
cd frontend && npm run build   # tsc -b && vite build
```

**Sempre use `--build` nos testes:** o container de teste monta só `tests/`;
o código de `app/` vem da imagem. Sem rebuild, os testes rodam contra o código
antigo e o resultado é enganoso.

Mudou código do backend e quer ver no app? `docker compose up -d --build api`
(o entrypoint aplica migrations pendentes no banco real: faça backup antes).

Não há lint nem formatter configurado no backend. No frontend, `npm run lint`
deve terminar com 0 erros e `npm run build` deve passar (1 aviso de
dependência de hook, no AuthContext, é conhecido). Não há testes automatizados de frontend.

## CI

`.github/workflows/ci.yml` roda em todo PR e em push na `main`: pytest com
Postgres descartável (`finance_test`, sem `.env`, sem chave da OpenAI) e, no
frontend, `npm ci`, lint e build. Dependência nova no Python vai para
`requirements.txt` e `requirements.lock.txt`; no frontend, sempre com
`package-lock.json` atualizado (o CI usa `npm ci`).

## Arquitetura do backend

```
app/api/v1/*_routes.py   rotas finas, prefixo /api/v1 (registradas em app/api/router.py)
app/services/            regras de negócio e checagem de dono (HTTPException)
app/repositories/        consultas; hoje cada função faz o próprio commit
app/models/              SQLAlchemy (BaseModel: id, created_at, updated_at)
app/schemas/             Pydantic (entrada/saída)
app/domain/indicators/   cálculos puros do dashboard
app/core/                config, database, dependencies (get_db, get_current_user),
                         security (JWT), rate_limit (login), clock (fuso)
migrations/              Alembic (baseline 8c1249e2fe90 → 3a9f1c7d2b64 transfer_id
                         → 5d2e8a41c9f7 accounts.archived_at)
```

Padrão de rota: `Depends(get_db)` + `Depends(get_current_user)` e passa
`current_user.id` ao service. **Toda consulta filtra por `user_id`**, e o
service confere `obj.user_id == user_id` antes de alterar/excluir
(`tests/test_isolation.py` cobre isso: mantenha em qualquer rota nova).

## Regras de negócio (confirmadas pelo dono do projeto)

- **Dinheiro é `Decimal`/`Numeric(12,2)`**, nunca float — nem no backend
  (schemas incluídos, também para percentuais derivados de dinheiro) nem no
  frontend.
- **Regra de negócio fica no backend.** O frontend só exibe o que a API devolve
  pronto (totais, situação, limites, mês padrão); validações são impostas pela
  API, mesmo que a tela as espelhe para não oferecer opção inválida.
- **Sinal:** receita (`income`) é gravada positiva; despesa (`expense`)
  negativa. Saldo = soma direta dos valores. **Quem aplica o sinal é o
  backend** (`transaction_service._valor_com_sinal`): o cliente manda o valor
  positivo (despesa já negativa ainda é aceita; receita negativa é recusada).
- **Categoria da transação** precisa ser do mesmo tipo (receita/despesa) da
  transação, ao criar e ao editar.
- **R1:** só transações `confirmed` com data **até hoje** contam no saldo e nos
  indicadores/orçamento. `pending` e lançamentos futuros só entram em previsão.
  Aplicada em `account_service` (saldo), `indicator_service._load_all_transactions`
  (todos os indicadores e o assistente) e `budget_repository.get_budget_spending`
  (`until=hoje_local()`). A API aceita confirmada com data futura: ela aparece
  na lista e entra nos números quando o dia chega (decisão de 2026-12-06).
- **R2:** transferência = par de transações (expense na origem, income no
  destino) ligado pelo mesmo `transfer_id` (UUID). Nasce `confirmed`, não conta
  como receita nem despesa, e é editada (`PUT /transfers/{id}`) e excluída
  sempre em par. Não identificar transferência por texto da descrição.
- **"Hoje" é o dia em São Paulo:** use `app.core.clock.hoje_local()`, nunca
  `date.today()`/`utcnow()` (o container roda em UTC). No frontend use
  `shared/utils/date.ts` (`todayLocal`, `currentMonthLocal`), nunca
  `toISOString()`.
- **Mês** nos indicadores e orçamentos vem como `AAAA-MM` e é validado
  (`_resolve_month`); sem mês = mês atual em São Paulo.
- **Intervalo**: `/indicators/balance`, `/expenses-by-category` e
  `/income-by-category` aceitam `start_month` + `end_month` (inclusive,
  `_resolve_period`); 422 se faltar um, se vier junto com `month` ou se
  estiver invertido. Nesses três, `monthly` = o período pedido e a resposta
  traz `start_month`/`end_month` (e `month` = o último). O dashboard tem os
  modos Mês, Intervalo e Desde o início; o card de orçamentos mostra o
  último mês do intervalo.
- **Orçamento** é por categoria **de despesa** + mês (único por mês).
  Gasto = despesas `confirmed` da categoria no mês, sem transferências.
  Situação (`budget_service.budget_status`): `exceeded` se gasto > limite,
  `attention` a partir de 70% do limite, senão `ok`. `GET /budgets/summary`
  devolve `{month, month_status, items, totals}` já calculado.
- **Economia (orçamento):** quando o mês **fecha** (`month_status = closed`,
  pelo dia em São Paulo), a sobra de cada orçamento vira economia
  (`savings` = limite − gasto, negativa se estourou) e a economia do mês é o
  **saldo líquido** (sobras − estouros). Mês atual/futuro: `savings = null`,
  porque a sobra ainda pode ser gasta. Ex.: aluguel orçado 1000, pago 900 →
  100 de economia para alocar/investir.
- **Excluir conta:** com transações → **arquivada** (`accounts.archived_at`):
  some das listas, não recebe lançamentos/transferências novos, mas o histórico
  e as transferências ficam intactos e o que já está nela pode ser editado.
  Sem transações → apagada de verdade. Toda consulta de contas "ativas" deve
  filtrar `archived_at IS NULL`. Arquivadas: `GET /accounts/archived`;
  reativar: `POST /accounts/{id}/unarchive`.
- **Conta:** tipo só `bank`/`cash`/`credit_card`/`savings`
  (`app/constants/account_types.py`); nome 1–100 caracteres, **único entre as
  contas ativas** (arquivada não ocupa o nome; reativar exige nome livre).
  Editar (`PUT /accounts/{id}`) muda só nome e tipo: o saldo inicial não muda
  porque alteraria todo o histórico. Total dos saldos: `GET /accounts/summary`.
- **Excluir categoria:** as transações ficam "Sem categoria"
  (`category_id = NULL`) e os orçamentos da categoria são apagados.
- **Categoria:** tipo só `income`/`expense`; nome sem espaços nas pontas,
  1–100 caracteres e **único por usuário + tipo** (sem diferenciar
  maiúsculas). Editar (`PUT /categories/{id}`) troca **só o nome**; o tipo não
  muda porque afetaria transações e orçamentos. Unicidade é checada no
  service (não há índice único no banco).
- **Nunca** usar `cascade="all, delete-orphan"` de conta/categoria para
  transações: exclusão nunca pode apagar histórico financeiro.
- A API serializa `Decimal` como **string** (`"1115.45"`); rotas sem
  `response_model` (ex.: `/indicators/*`) convertem com `_decimais_como_texto`,
  senão o FastAPI mandaria número JSON (float). No frontend, formate a string
  direto com `formatBRL` (`shared/utils/money.ts`), sem `Number()`; valores
  digitados viram texto com `parseBRLInput`. Única exceção: gráficos Recharts
  usam número só para desenhar a barra; o que aparece vem da string.
- **Navegação**: páginas do menu em
  `shared/components/navigation/navItems.ts` (barra lateral e título da
  topbar); visual em `shared/styles/navigation.css`, posição e gaveta
  (< 1024px) em `layout.css`. `/profile` e `/settings` não existem: no menu
  do usuário aparecem desabilitados ("em breve").
- **Login/cadastro** (`features/auth`): erros mostrados na tela com
  `apiErrorMessage` (mensagens da API em pt-BR). O interceptor de
  `api/client.ts` redireciona todo 401 para `/login`, exceto o do próprio
  `/auth/login` (senha errada). Após cadastrar, entra direto no Dashboard.
- **CSS**: todo CSS importado vai para um bundle só e vale no app inteiro.
  Nunca use seletores globais (`*`, `body`, `button`) em CSS de página;
  globais ficam em `shared/styles/base.css`.

## Banco e migrações

- Schema muda **só via Alembic**; não usar `Base.metadata.create_all`.
  `tests/test_migracoes.py` compara modelos x banco: model e migration
  precisam andar juntos.
- Alterações de schema: **perguntar antes**. Antes de migrar dados reais, fazer
  backup (`backups/`) e testar a restauração em banco separado.
- `migrations_antigas/` é a cadeia anterior ao baseline: não usar.

## Testes

- `tests/conftest.py` **recusa rodar** se `DATABASE_URL` não apontar para um
  banco terminado em `_test` (os testes fazem TRUNCATE). Não contorne isso.
- O schema de teste é criado pelas migrations reais (`alembic upgrade head`).
- Regra decidida e ainda não cumprida → teste com `@pytest.mark.xfail(strict)`
  (`xfail_strict = true` no `pytest.ini`).
- Helpers em `tests/helpers.py` (`make_account`, `make_tx`, `transfer`, ...).

## Segurança e privacidade

- **Assistente (OpenAI, `/chat/completions` via httpx, sem SDK):** só saem do
  sistema a pergunta e o resumo de `assistant_service.build_financial_context`
  (totais do dashboard, despesas/receitas por categoria do mês atual e do
  anterior, e saldo atual das contas ativas). Nunca enviar `user_id`, e-mail,
  descrições ou transações individuais sem perguntar. Erros da OpenAI
  viram 502/503 com mensagem para o usuário; corpo da resposta e chave não vão
  ao navegador nem ao log. Config: `OPENAI_API_KEY` (sem ela → 503),
  `OPENAI_MODEL` (padrão `gpt-4o-mini`), `OPENAI_BASE_URL`,
  `OPENAI_TIMEOUT_SECONDS`. Nos testes a OpenAI é simulada
  (`tests/test_assistente.py`): nenhum teste pode chamar a API de verdade.
- Nunca ler, exibir ou commitar `.env`, `backups/`, `*.sql` nem
  `projeto/lote*.txt` (dumps/contexto com dados reais). O `.dockerignore` já os
  exclui do build.
- Config por variáveis de ambiente (`app/core/config.py`): `SECRET_KEY` é
  validada em produção (`APP_ENV=production`), `CORS_ORIGINS` não aceita `*`,
  `REGISTRATION_OPEN` liga/desliga cadastro, limites de login configuráveis.
- O rate limit de login é em memória (vale para 1 processo).

## Fluxo de trabalho

- Com o Vite rodando, **não troque de branch na pasta principal** (arquivos que
  somem e voltam deixam o HMR com módulos duplicados: tela branca com
  "useAuth must be used within AuthProvider"). Para mexer em outra branch use
  `git worktree`. Se acontecer, reinicie o Vite e dê Ctrl+Shift+R.
- Mudou o `.env`? `docker compose up -d --force-recreate api` (o Docker só lê o
  `.env` ao criar o container).

- Branch principal: `main`; desenvolvimento em `develop`. Trabalhe em branch
  separada a partir de `develop`, com commits pequenos e descritivos em
  português. Não fazer push nem PR sem pedido.
- Siga os padrões existentes; não trocar biblioteca nem refatorar o que não foi
  pedido.
- Plano de longo prazo (fases de segurança, regras, refatoração e importação de
  extratos OFX/CSV) em `projeto/tree-futura.txt`.

## Problemas conhecidos (análise de 2026-12-06)

Prioridade aproximada; remova o item quando for corrigido.

1. `domain/indicators/projection_indicator.py` faz média por transação × 30 e
   conta pendentes. Falta definir a regra da projeção (endpoint não usado pelo
   frontend, assim como `savings-rate`).
2. Sem handler global: e-mail duplicado concorrente e textos longos em
   campos ainda não validados viram 500.
3. Indicadores carregam todas as transações do usuário em memória (N+1 na
   categoria); `transactions` sem índice em `user_id`/`account_id`/`date`.
4. Código morto: `services/report_service.py`, `get_db_session()`,
   componentes `features/transactions/components/TransactionModal.tsx` e
   `TransactionItem.tsx` (a tela usa `TransactionFormModal`/`TransferFormModal`).
   A URL da API está fixa em `frontend/src/api/client.ts`.
5. Assistente sem limite de chamadas por usuário (cada pergunta custa uma
   chamada paga à OpenAI) e sem histórico: cada pergunta é respondida isolada.

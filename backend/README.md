# Backend — Analisador de Contratos

API FastAPI do projeto. Consulte o [README da raiz](../README.md) para a visão geral, rotas e fluxo completo.

## Executar localmente

Requisitos: Python 3.15+ e [uv](https://docs.astral.sh/uv/).

```powershell
Copy-Item .env.example .env
uv sync
uv run alembic upgrade head
uv run uvicorn backend.app:app --reload --port 8000
```

A API fica em `http://localhost:8000`; a documentação interativa está em `/docs` no ambiente de desenvolvimento. PostgreSQL e arquivos PDF são armazenados exclusivamente no Supabase.

## Configurar Supabase

No projeto Supabase, crie um bucket privado para os PDFs e configure `backend/.env`:

```dotenv
DATABASE_URL=postgresql+asyncpg://postgres:<URL_ENCODED_DB_PASSWORD>@db.zxfpmqwlwoypviakdzsy.supabase.co:5432/postgres?ssl=require
SUPABASE_URL=https://zxfpmqwlwoypviakdzsy.supabase.co
SUPABASE_SERVICE_ROLE_KEY=<SERVICE_ROLE_KEY>
SUPABASE_STORAGE_BUCKET=contract-pdfs
```

O Supabase é obrigatório. Substitua os placeholders da URL do banco e da chave `service_role` antes de iniciar a API; a aplicação recusa iniciar com placeholders e não recua para armazenamento local.

O usuário e o banco do host informado são `postgres`. Codifique caracteres especiais da senha na URL e guarde a chave `service_role` somente no servidor. O host direto pode exigir conectividade IPv6; se o ambiente não oferecer IPv6, use a URL do **Session pooler** do painel Supabase. As alterações do schema são aplicadas por Alembic, não durante o startup da API. O bucket permanece privado e os PDFs são acessados pelo backend.

O backend usa SQLAlchemy assíncrono com `asyncpg` e TLS; não use o `create_engine` síncrono nem instale `psycopg2` para esta aplicação.

## Deploy de produção no Railway

1. Crie um serviço apontando o **Root Directory** para `backend`; Railway detectará o `Dockerfile`.
2. Configure as variáveis do serviço no painel Railway (não no repositório):
   - `APP_ENV=production`
   - `SECRET_KEY`: valor aleatório com pelo menos 32 caracteres.
   - `CORS_ORIGINS`: origem HTTPS exata do frontend publicado.
   - `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY` e `SUPABASE_STORAGE_BUCKET`.
   - `GEMINI_API_KEY` se a análise com Gemini estiver habilitada.
3. Defina o **Pre-deploy Command** como `uv run alembic upgrade head`.
4. Configure o health check em `/health/ready`. O container usa a variável `PORT` injetada pelo Railway e executa Uvicorn sem reload, como usuário não-root.
5. Mantenha a API na mesma região do projeto Supabase e comece com uma réplica. O job atual é executado em `BackgroundTasks`; antes de escalar ou depender de processamento sem perda, mova-o para um worker/fila durável.

Em produção, `/docs` e `/openapi.json` ficam desativados, `SECRET_KEY` fraca e origens CORS não HTTPS são rejeitadas. O startup valida acesso ao banco e não cria/atualiza schema automaticamente.

## Testes

```powershell
uv run pytest
```

Os testes de banco e Storage remoto exigem um projeto Supabase isolado e ficam desativados por padrão. Para executá-los, defina `RUN_SUPABASE_INTEGRATION_TESTS=1` após configurar as credenciais de teste.

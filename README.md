# Analisador de Contratos e Conformidade

Aplicação full-stack para apoio à revisão contratual em português, criada como projeto integrador da Sprint 8. O sistema recebe contratos em PDF, extrai o conteúdo por página, aplica pseudonimização básica, recupera referências jurídicas e utiliza o Gemini para produzir apontamentos estruturados de riscos.

> **Aviso:** esta ferramenta oferece uma análise assistiva. Os resultados não substituem avaliação jurídica profissional e exigem revisão humana, especialmente em casos de risco alto ou crítico.

## Índice

- [Funcionalidades](#funcionalidades)
- [Arquitetura](#arquitetura)
- [Tecnologias](#tecnologias)
- [Estrutura do projeto](#estrutura-do-projeto)
- [Pré-requisitos](#pré-requisitos)
- [Configuração](#configuração)
- [Executando o projeto](#executando-o-projeto)
- [Fluxo principal](#fluxo-principal)
- [API](#api)
- [Testes](#testes)
- [Segurança e privacidade](#segurança-e-privacidade)
- [Limitações conhecidas](#limitações-conhecidas)
- [Próximos passos](#próximos-passos)

## Funcionalidades

### Backend

- Registro, autenticação JWT e gerenciamento de usuário ativo.
- Organizações, usuários membros e papéis de proprietário, administrador e membro.
- Isolamento de recursos por organização (*tenant isolation*).
- Criação e gerenciamento de contratos.
- Upload seguro de documentos PDF.
- Validação de extensão, tipo, tamanho, páginas e criptografia.
- Cálculo de SHA-256 e armazenamento segregado por organização e contrato.
- Persistência configurável em PostgreSQL no Supabase.
- Armazenamento configurável de PDFs em bucket privado do Supabase Storage.
- Extração de texto preservando o número da página.
- Pseudonimização básica de CPF, CNPJ, e-mail, telefone e endereços.
- Ingestão e publicação de documentos da base jurídica.
- Recuperação lexical com jurisdição e vigência.
- Fila persistente de jobs e processamento assíncrono em segundo plano.
- Integração com Gemini para geração estruturada de apontamentos.
- Relatório com cláusulas, riscos, confiança, referências e revisão humana.

### Frontend

- Next.js App Router com React e TypeScript.
- Telas de cadastro e login.
- Workspace protegido por token JWT.
- TanStack Query para comunicação e estado de dados.
- TanStack Form e Zod para formulários e validação.
- PDF.js para visualização de documentos.
- Interface construída com componentes acessíveis e Tailwind CSS.

## Arquitetura

```text
Navegador
  -> Next.js / React
  -> FastAPI REST
  -> SQLAlchemy assíncrono
  -> PostgreSQL no Supabase
  -> Supabase Storage privado
  -> Worker em BackgroundTasks
  -> Pseudonimização
  -> Recuperação jurídica lexical
  -> Gemini
  -> Persistência do relatório
```

O projeto é um monorepo com duas aplicações independentes:

- `frontend/`: interface web.
- `backend/`: API, modelos, serviços, rotas e processamento.

## Tecnologias

### Frontend

- Next.js 16
- React 19
- TypeScript
- Tailwind CSS 4
- TanStack Query
- TanStack Form
- Zod
- PDF.js
- Biome

### Backend

- Python 3.15 ou superior
- FastAPI
- Uvicorn
- FastAPI Users
- SQLAlchemy assíncrono
- Pydantic Settings
- Alembic
- PostgreSQL do Supabase com asyncpg e TLS
- Supabase Storage via REST API
- pypdf
- google-genai
- pytest
- uv

## Estrutura do projeto

```text
.
├── backend/
│   ├── src/backend/
│   │   ├── api/             # Dependências e regras de acesso
│   │   ├── core/            # Configuração e segurança
│   │   ├── db/              # Engine e sessão assíncrona
│   │   ├── integrations/    # Integração com Gemini
│   │   ├── models/          # Entidades SQLAlchemy
│   │   ├── modules/         # RAG e pseudonimização
│   │   ├── routes/          # Rotas REST
│   │   ├── schemas/         # Schemas Pydantic
│   │   └── workers/         # Processamento assíncrono
│   ├── tests/               # Testes automatizados
│   ├── pyproject.toml
│   └── .env.example
├── frontend/
│   ├── app/                 # Rotas e layouts do App Router
│   ├── components/          # Componentes e visualizador de PDF
│   ├── lib/                 # Cliente da API
│   └── package.json
├── PLAN.md                  # Planejamento e evolução do projeto
└── README.md
```

## Pré-requisitos

- Python 3.15+
- uv
- Node.js 20+
- npm
- Conta Supabase (obrigatória para persistir dados e arquivos)
- Conta Google Cloud ou chave de API do Gemini, caso queira ativar a análise por IA

## Configuração

### 1. Clonar o repositório

```powershell
git clone https://github.com/ricardo-henrique/desafio-sprint8-IA.git
cd desafio-sprint8-IA
```

### 2. Configurar o backend

No Windows PowerShell:

```powershell
cd backend
Copy-Item .env.example .env
uv sync
```

O backend usa exclusivamente PostgreSQL e Supabase Storage. Configure `backend/.env` com as credenciais do projeto:

```dotenv
APP_ENV=development
SECRET_KEY=troque-esta-chave-em-ambientes-reais
DATABASE_URL=postgresql+asyncpg://postgres:<URL_ENCODED_DB_PASSWORD>@db.zxfpmqwlwoypviakdzsy.supabase.co:5432/postgres?ssl=require
CORS_ORIGINS=http://localhost:3000
SUPABASE_URL=https://zxfpmqwlwoypviakdzsy.supabase.co
SUPABASE_SERVICE_ROLE_KEY=<SUPABASE_SERVICE_ROLE_KEY>
SUPABASE_STORAGE_BUCKET=contract-pdfs
SUPABASE_STORAGE_TIMEOUT_SECONDS=30
DATABASE_POOL_SIZE=5
DATABASE_POOL_TIMEOUT_SECONDS=30
MAX_DOCUMENT_SIZE_MB=25
MAX_DOCUMENT_PAGES=500
GEMINI_API_KEY=
GEMINI_MODEL=gemini-3.6-flash
GEMINI_TIMEOUT_SECONDS=60
GEMINI_MAX_OUTPUT_TOKENS=3000
```

| Variável | Descrição |
|---|---|
| `APP_ENV` | Ambiente de execução. |
| `SECRET_KEY` | Chave usada pela autenticação. Deve ser alterada em produção. |
| `DATABASE_URL` | URL PostgreSQL do Supabase usando `postgresql+asyncpg` e TLS. |
| `CORS_ORIGINS` | Origens permitidas, separadas por vírgula. |
| `SUPABASE_URL` | URL do projeto Supabase. |
| `SUPABASE_SERVICE_ROLE_KEY` | Chave de servidor usada pelo backend para acessar Storage privado. |
| `SUPABASE_STORAGE_BUCKET` | Nome do bucket de PDFs (padrão: `contract-pdfs`). |
| `SUPABASE_STORAGE_TIMEOUT_SECONDS` | Timeout de chamadas ao Storage. |
| `DATABASE_POOL_SIZE` | Limite de conexões PostgreSQL por instância. |
| `DATABASE_POOL_TIMEOUT_SECONDS` | Tempo máximo para obter conexão do pool. |
| `MAX_DOCUMENT_SIZE_MB` | Limite máximo do arquivo em MB. |
| `MAX_DOCUMENT_PAGES` | Limite máximo de páginas. |
| `GEMINI_API_KEY` | Chave da API Gemini. |
| `GEMINI_MODEL` | Modelo usado nas análises. |
| `GEMINI_TIMEOUT_SECONDS` | Timeout da chamada ao provedor. |
| `GEMINI_MAX_OUTPUT_TOKENS` | Limite aproximado de tokens de saída. |

Substitua os placeholders de banco e Storage antes de iniciar. Nunca versione `.env` nem compartilhe as chaves do Supabase ou Gemini.

### Usar Supabase para banco e PDFs

1. Crie um projeto Supabase e um bucket **privado** chamado `contract-pdfs` (ou escolha outro nome em `SUPABASE_STORAGE_BUCKET`).
2. No painel do projeto, obtenha a URL e a chave `service_role` nas configurações de API.
3. Configure a connection string assíncrona com os dados do projeto. Substitua a senha pela versão percent-encoded e adicione a chave `service_role` apenas ao `.env` local.

```dotenv
DATABASE_URL=postgresql+asyncpg://postgres:<URL_ENCODED_DB_PASSWORD>@db.zxfpmqwlwoypviakdzsy.supabase.co:5432/postgres?ssl=require
SUPABASE_URL=https://zxfpmqwlwoypviakdzsy.supabase.co
SUPABASE_SERVICE_ROLE_KEY=<SERVICE_ROLE_KEY>
SUPABASE_STORAGE_BUCKET=contract-pdfs
```

O backend usa a conexão PostgreSQL configurada em `DATABASE_URL` para persistir os dados. O schema é versionado com Alembic e aplicado pelo comando de pre-deploy. O adaptador de Storage envia e baixa PDFs por meio da API privada do Supabase; não torna o bucket público nem expõe a chave ao frontend.

O Supabase é o único backend de persistência. Se as credenciais não forem configuradas, o backend falha explicitamente; não existe fallback para armazenamento local.

O host direto do PostgreSQL pode exigir conectividade IPv6. Se o ambiente de execução não oferecer IPv6, use o host e a porta da connection string do **Session pooler** mostrada no painel Supabase.

Mantenha `SUPABASE_SERVICE_ROLE_KEY` apenas no backend, fora do controle de versão. A chave de serviço tem privilégios elevados e não deve ser usada no navegador.

### Deploy do backend no Railway

Configure um serviço Railway com **Root Directory** `backend`; o `Dockerfile` define a imagem e o comando de produção. No painel do serviço, configure `APP_ENV=production`, um `SECRET_KEY` aleatório de pelo menos 32 caracteres, `CORS_ORIGINS` com a origem HTTPS do frontend e as variáveis Supabase/Gemini necessárias. Use o **Pre-deploy Command** `uv run alembic upgrade head` e health check em `/health/ready`. Railway injeta `PORT`; não fixe uma porta no painel. Não versione segredos nem copie o `.env` para a imagem.

### 3. Configurar o frontend

Em outro terminal:

```powershell
cd frontend
npm ci
```

Por padrão, o frontend utiliza `http://localhost:8000`. Para usar outra URL da API:

```dotenv
NEXT_PUBLIC_API_URL=http://localhost:8000
```

Crie `frontend/.env.local` com essa variável, quando necessário.

## Executando o projeto

### Backend

Na pasta `backend`:

```powershell
uv run uvicorn backend.app:app --reload --host 0.0.0.0 --port 8000
```

Também é possível executar o entry point configurado:

```powershell
uv run backend
```

Ao iniciar, o backend:

- cria as tabelas ainda ausentes no banco configurado;
- publica a API em `http://localhost:8000`;
- disponibiliza Swagger em `http://localhost:8000/docs`;
- disponibiliza ReDoc em `http://localhost:8000/redoc`;
- expõe o health check em `http://localhost:8000/health/live`.

### Frontend

Na pasta `frontend`:

```powershell
npm run dev
```

Acesse `http://localhost:3000`.

## Fluxo principal

1. O usuário se registra e entra no sistema.
2. O usuário cria uma organização.
3. Um contrato é criado dentro da organização.
4. O usuário envia um PDF.
5. O backend valida o arquivo e calcula seu SHA-256.
6. O PDF é armazenado em diretório separado por organização e contrato.
7. O texto é extraído por página.
8. O usuário inicia uma análise.
9. A análise cria um job persistente.
10. O worker pseudonimiza dados sensíveis e recupera referências jurídicas.
11. O Gemini gera uma resposta estruturada ou um estado inconclusivo.
12. Cláusulas e riscos são persistidos no banco.
13. O frontend consulta o status, os jobs e o relatório.

Sem `GEMINI_API_KEY`, a aplicação pode manter o fluxo local, mas não realizará a chamada ao modelo.

## API

A URL base é `/api/v1`.

### Autenticação

| Método | Rota | Descrição |
|---|---|---|
| `POST` | `/api/v1/auth/register` | Registrar usuário |
| `POST` | `/api/v1/auth/login` | Obter token JWT |
| `POST` | `/api/v1/auth/logout` | Encerrar sessão no cliente |
| `GET` | `/api/v1/users/me` | Consultar usuário autenticado |

### Organizações e contratos

| Método | Rota | Descrição |
|---|---|---|
| `GET` | `/api/v1/organizations` | Listar organizações |
| `POST` | `/api/v1/organizations` | Criar organização |
| `GET` | `/api/v1/organizations/{organization_id}` | Consultar organização |
| `GET` | `/api/v1/organizations/{organization_id}/contracts` | Listar contratos |
| `POST` | `/api/v1/organizations/{organization_id}/contracts` | Criar contrato |
| `GET` | `/api/v1/organizations/{organization_id}/contracts/{contract_id}` | Consultar contrato |
| `DELETE` | `/api/v1/organizations/{organization_id}/contracts/{contract_id}` | Remover contrato |

### Documentos

| Método | Rota | Descrição |
|---|---|---|
| `POST` | `/api/v1/organizations/{organization_id}/contracts/{contract_id}/documents` | Enviar PDF |
| `GET` | `/api/v1/organizations/{organization_id}/contracts/{contract_id}/documents` | Listar documentos |
| `GET` | `/api/v1/organizations/{organization_id}/contracts/{contract_id}/documents/{document_id}` | Consultar documento |
| `GET` | `/api/v1/organizations/{organization_id}/contracts/{contract_id}/documents/{document_id}/content` | Baixar PDF |
| `POST` | `/api/v1/organizations/{organization_id}/contracts/{contract_id}/documents/{document_id}/extract` | Extrair texto |
| `GET` | `/api/v1/organizations/{organization_id}/contracts/{contract_id}/documents/{document_id}/pages` | Consultar páginas |

### Análises

| Método | Rota | Descrição |
|---|---|---|
| `POST` | `/api/v1/organizations/{organization_id}/contracts/{contract_id}/analyses` | Criar análise |
| `GET` | `/api/v1/organizations/{organization_id}/contracts/{contract_id}/analyses/{analysis_id}` | Consultar análise |
| `GET` | `/api/v1/organizations/{organization_id}/contracts/{contract_id}/analyses/{analysis_id}/jobs` | Consultar jobs |
| `GET` | `/api/v1/organizations/{organization_id}/contracts/{contract_id}/analyses/{analysis_id}/report` | Consultar relatório |

### Base jurídica

| Método | Rota | Descrição |
|---|---|---|
| `POST` | `/api/v1/knowledge/documents` | Ingerir documento jurídico |
| `POST` | `/api/v1/knowledge/documents/{document_id}/publish` | Publicar documento |
| `POST` | `/api/v1/knowledge/search` | Buscar conteúdo publicado |

A documentação interativa completa está disponível em `/docs`.

## Testes

Na pasta `backend`, os testes unitários não exigem acesso ao Supabase. Testes que gravam no banco ou no Storage remoto ficam desativados por padrão; habilite-os somente com um projeto Supabase isolado:

```powershell
uv run pytest
$env:RUN_SUPABASE_INTEGRATION_TESTS = "1"
uv run pytest
```

Para executar apenas um arquivo:

```powershell
uv run pytest tests/test_auth.py
```

A suíte cobre autenticação, upload de PDF, anonimização, recuperação de conhecimento e isolamento entre organizações.

No frontend:

```powershell
npm run lint
npm run build
```

Comandos úteis:

| Comando | Descrição |
|---|---|
| `npm run dev` | Servidor de desenvolvimento |
| `npm run build` | Build de produção |
| `npm run start` | Servidor da build de produção |
| `npm run lint` | Verificação do Biome |
| `npm run format` | Formatação automática |

## Segurança e privacidade

Controles implementados ou planejados:

- Autenticação por bearer token.
- Resposta `404` para recursos fora do tenant.
- Verificação de membership e permissões por organização.
- CORS configurável.
- Validação por magic bytes, tamanho e limite de páginas.
- Chave da IA mantida fora do código-fonte.
- Pseudonimização antes de processamento assistivo.
- Contrato tratado como conteúdo não confiável no prompt.
- Saída JSON validada por Pydantic.
- Referências limitadas ao conjunto recuperado.
- Nenhuma conclusão jurídica vinculada a uma referência inexistente.

Cuidados para ambiente real:

- use HTTPS;
- configure uma `SECRET_KEY` forte e exclusiva;
- não utilize a chave padrão;
- use PostgreSQL e storage externo;
- adote retenção, expurgo e auditoria;
- limite logs e traces para impedir vazamento de PII;
- execute testes de isolamento cross-tenant;
- mantenha revisão jurídica humana em todas as decisões relevantes.

## Limitações conhecidas

- O backend exige credenciais válidas do Supabase e não oferece persistência local.
- PDFs digitalizados podem não produzir texto utilizável.
- A pseudonimização atual usa padrões e não substitui NER ou criptografia reversível.
- A recuperação jurídica atual é lexical.
- A análise usa `FastAPI BackgroundTasks`; em produção, o processamento deve migrar para uma fila externa.
- Não há rate limiting, audit log assinado ou antivirus ainda.
- O backend depende da disponibilidade e das credenciais do projeto Supabase configurado.
- Documentos jurídicos precisam ser ingeridos e publicados pela API por usuário superusuário.
- Os resultados são assistivos e podem conter imprecisões.

## Próximos passos

- Provisionar e validar PostgreSQL gerenciado no ambiente de produção.
- Configurar retenção e políticas operacionais do bucket Supabase; avaliar S3 compatível como alternativa.
- Adicionar OCR para PDFs escaneados.
- Introduzir embeddings e busca híbrida.
- Cifrar e gerenciar mapeamentos reversíveis de PII.
- Separar o worker em fila gerenciada.
- Criar telas dedicadas de contratos e análises.
- Destacar cláusulas diretamente no PDF.
- Exportar relatórios em PDF ou DOCX.
- Adicionar métricas, auditoria, retenção e monitoramento.
- Executar testes adversariais de prompt injection e vazamento cross-tenant.

## Licença

Definir a licença do projeto antes de distribuir ou publicar o repositório publicamente.

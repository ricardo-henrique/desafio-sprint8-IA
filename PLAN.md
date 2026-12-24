# Plano do Projeto - Analisador de Contratos e Conformidade

## Status atual

O projeto está em desenvolvimento ativo em monorepo com Next.js no frontend e FastAPI no backend.

Implementado até agora:

- Estrutura inicial do monorepo.
- FastAPI com documentação, CORS e health checks.
- FastAPI Users com registro, login, JWT e usuário ativo.
- Configuração por ambiente com Pydantic Settings.
- SQLAlchemy assíncrono com PostgreSQL gerenciado pelo Supabase.
- Organizações, memberships e papéis.
- Contratos vinculados a organizações e usuários.
- Isolamento por tenant em organizações e contratos.
- Upload seguro de PDFs.
- Validação de tipo, tamanho, páginas e conteúdo PDF.
- Hash SHA-256 e armazenamento de PDFs em bucket privado do Supabase por tenant.
- Extração textual por página com pypdf.
- Pseudonimização básica de CPF, CNPJ, email, telefone e endereço.
- Base jurídica com documentos, versões e chunks.
- Publicação separada da ingestão jurídica.
- Recuperação lexical com filtro de jurisdição e vigência.
- Adapter Gemini com saída JSON estruturada.
- Prompt protegido contra prompt injection direto.
- Modelos de análise, cláusula e risco.
- Fila persistente de processamento.
- Worker assíncrono de análise.
- Endpoint de status de jobs.
- Endpoint de relatório estruturado.
- Frontend Next.js com TanStack Query, Zod, PDF.js e autenticação.
- Separação de `/login`, `/register` e workspace em `/`.
- Route groups `(auth)` e `(workspace)` no Next.js.

## 1. Objetivo

Construir uma aplicação SaaS de apoio à análise contratual que:

- Recebe contratos em PDF.
- Extrai texto e preserva páginas.
- Identifica cláusulas e riscos.
- Recupera referências jurídicas verificáveis.
- Usa Gemini com contexto limitado e anonimizado.
- Apresenta relatório assistivo com revisão humana obrigatória.
- Não substitui avaliação profissional de advogado.

O MVP inicial trabalha com o ordenamento jurídico brasileiro em português.

## 2. Arquitetura geral

```text
Browser
  -> Next.js App Router
  -> FastAPI API
  -> PostgreSQL no Supabase
  -> Supabase Storage privado
  -> Fila persistente de jobs
  -> Worker de análise
  -> Pseudonimização
  -> Recuperação jurídica
  -> Gemini
  -> Persistência e relatório
```

### Frontend

- Next.js App Router.
- React 19.
- TypeScript.
- Tailwind CSS.
- TanStack Query.
- TanStack Form.
- Zod.
- PDF.js.
- Rotas `(auth)` e `(workspace)`.

### Backend

- Python.
- FastAPI.
- Uvicorn.
- FastAPI Users.
- SQLAlchemy assíncrono.
- Alembic.
- Pydantic Settings.
- pypdf.
- google-genai.
- uv.

## 3. Estrutura planejada do monorepo

```text
/
├── frontend/
│   ├── app/
│   │   ├── (auth)/
│   │   ├── (workspace)/
│   │   ├── layout.tsx
│   │   └── globals.css
│   ├── components/
│   │   ├── auth/
│   │   ├── ui/
│   │   └── pdf-viewer.tsx
│   ├── lib/
│   └── package.json
├── backend/
│   ├── src/backend/
│   │   ├── api/
│   │   ├── core/
│   │   ├── db/
│   │   ├── integrations/
│   │   ├── models/
│   │   ├── modules/
│   │   ├── routes/
│   │   ├── schemas/
│   │   └── workers/
│   ├── tests/
│   └── pyproject.toml
├── docs/
├── PLAN.md
└── README.md
```

## 4. Modelagem de dados

Entidades principais:

- `User`.
- `Organization`.
- `Membership`.
- `Contract`.
- `Document`.
- `DocumentPage`.
- `ContractAnalysis`.
- `ContractClause`.
- `ClauseRisk`.
- `KnowledgeDocument`.
- `KnowledgeVersion`.
- `KnowledgeChunk`.
- `ProcessingJob`.
- `AuditLog` futuro.
- `PseudonymMapping` futuro.

Requisitos de persistência:

- UUID como identificador externo.
- `organization_id` em toda entidade sensível.
- Índices por organização, contrato, análise e status.
- Integridade referencial com cascata controlada.
- Soft delete para contratos e documentos quando necessário.
- Versionamento para normas jurídicas e análises.

## 5. Pipeline de documentos

1. Usuário cria organização e contrato.
2. Usuário envia PDF.
3. Backend valida extensão, magic bytes, tamanho e criptografia.
4. Backend valida limite de páginas.
5. PDF é armazenado com chave segregada por tenant.
6. SHA-256 é persistido.
7. Texto é extraído por página.
8. Páginas sem texto são marcadas como `ocr_required`.
9. O usuário inicia a análise.
10. Uma análise e um job são persistidos.
11. Worker processa pseudonimização e recuperação.
12. Gemini recebe somente contexto necessário e anonimizado.
13. Resposta é validada por Pydantic e referências.
14. Cláusulas e riscos são persistidos com página e localização.
15. Frontend consulta análise, job e relatório por polling.

## 6. Pipeline RAG

### Ingestão jurídica

- Documentos começam em `draft`.
- Somente superusuários podem importar e publicar.
- Versões exigem jurisdição, órgão emissor, tipo, identificador, URL oficial e vigência.
- Cada chunk mantém checksum, índice, categoria e status de embedding.
- Conteúdo publicado é a única fonte disponível para recuperação.

### Recuperação atual

- Busca lexical normalizada.
- Filtro por jurisdição.
- Filtro por data de vigência.
- Filtro por conteúdo publicado.
- Limite configurável de resultados.

### Evolução planejada

- Embeddings locais ou Gemini.
- Busca vetorial por pgvector ou provedor separado.
- Busca híbrida lexical e semântica.
- Reranking.
- OCR para páginas digitalizadas.
- Chunking por artigo, inciso e tabela.
- Metadados de vigência mais granulares.

## 7. Pseudonimização

A proteção atual substitui:

- CPF.
- CNPJ.
- E-mail.
- Telefones.
- Endereços reconhecíveis por padrões.

Principais próximos aprimoramentos:

- Presídio ou NER jurídico para nomes e documentos adicionais.
- Mapeamento reversível cifrado por organização.
- Chave por tenant.
- TTL e expurgo do mapeamento.
- Detecção de dados bancários e financeiros sensíveis.
- Revisão humana antes de envio externo quando aplicável.

O identificador deve ser consistente dentro de uma análise e não vazado em logs ou respostas públicas.

## 8. Segurança

Controles já considerados:

- JWT bearer.
- Isolamento por organization membership.
- Respostas `404` para recursos de outros tenants.
- CORS restrito.
- PDF validado por magic bytes e limite de tamanho.
- Chave Gemini fora do repositório.
- Contrato tratado como dado não confiável no prompt.
- Delimitação de conteúdo contratual no prompt.
- Saída JSON validada.
- Referências filtradas pelo conjunto recuperado.
- Nenhuma conclusão fundamentada sem referência disponível.

Próximos controles:

- Rate limiting.
- CSRF quando usar cookies.
- Refresh token seguro ou sessões menores.
- Gestão de segredo via secret manager.
- Antivirus ou sandbox para PDFs.
- TLS obrigatório.
- Criptografia de objetos em repouso.
- Audit log assinado ou append-only.
- DLP nos logs e traces.
- Testes adversariais contra prompt injection.
- Testes cross-tenant em toda API.
- Proteção contra SSRF em URLs legais.

## 9. Integração Gemini

Configuração atual:

- Modelo configurável por ambiente.
- Timeout configurável.
- Limite de tokens configurável.
- Resposta JSON com Pydantic.
- Execução segura sem chave: resultado inconclusivo.
- Tentativa de geração estruturada.
- Rejeição de referências fora do conjunto recuperado.

Regras obrigatórias:

- Não inventar artigo, jurisprudência ou URL.
- Não concluir abusividade automaticamente.
- Indicar inconclusivo quando não houver evidência.
- Exigir revisão humana em risco alto/crítico ou baixa confiança.
- Diferenciar indício de conclusão jurídica.
- Manter disclaimer assistivo.

Próximos controles:

- Circuit breaker.
- Retry com backoff.
- Cache por conteúdo anonimizado e prompt versionado.
- Métricas de latência, custo e tokens.
- Timeout real aplicado ao SDK.
- Avaliação de retenção do provedor.
- Circuito de fallback sem chamada externa.

## 10. API planejada

### Autenticação

- `POST /api/v1/auth/register`.
- `POST /api/v1/auth/login`.
- `POST /api/v1/auth/logout`.
- `GET /api/v1/users/me`.

### Organizações

- `GET /api/v1/organizations`.
- `POST /api/v1/organizations`.
- `GET /api/v1/organizations/{organization_id}`.

### Contratos

- `GET /api/v1/organizations/{organization_id}/contracts`.
- `POST /api/v1/organizations/{organization_id}/contracts`.
- `GET /api/v1/organizations/{organization_id}/contracts/{contract_id}`.
- `DELETE /api/v1/organizations/{organization_id}/contracts/{contract_id}`.

### Documentos

- `POST /organizations/{organization_id}/contracts/{contract_id}/documents`.
- `GET /organizations/{organization_id}/contracts/{contract_id}/documents`.
- `GET /organizations/{organization_id}/contracts/{contract_id}/documents/{document_id}`.
- `GET /organizations/{organization_id}/contracts/{contract_id}/documents/{document_id}/content`.
- `POST /organizations/{organization_id}/contracts/{contract_id}/documents/{document_id}/extract`.
- `GET /organizations/{organization_id}/contracts/{contract_id}/documents/{document_id}/pages`.

### Análises

- `POST /organizations/{organization_id}/contracts/{contract_id}/analyses`.
- `GET /organizations/{organization_id}/contracts/{contract_id}/analyses/{analysis_id}`.
- `GET /organizations/{organization_id}/contracts/{contract_id}/analyses/{analysis_id}/jobs`.
- `GET /organizations/{organization_id}/contracts/{contract_id}/analyses/{analysis_id}/report`.

### Base jurídica

- `POST /api/v1/knowledge/documents`.
- `POST /api/v1/knowledge/documents/{document_id}/publish`.
- `POST /api/v1/knowledge/search`.

## 11. Frontend planejado

Rotas existentes:

- `/login`.
- `/register`.
- `/` protegido por token.

Evolução:

- `/organizations`.
- `/contracts`.
- `/contracts/[contractId]`.
- `/contracts/[contractId]/analysis/[analysisId]`.
- `/knowledge` para administração futura.

Experiência planejada:

- Upload com feedback de validação.
- Extração por página.
- PDF.js com navegação.
- Vinculação de apontamento à página.
- Status de job por polling/SSE.
- Lista de riscos por severidade.
- Fundamentalização normativa expandível.
- Sugestões de revisão editáveis.
- Estados vazio, carregando, parcial, falha e inconclusivo.
- Interface responsiva e acessível.

## 12. Modelagem inicial de riscos

Estados:

- Identificado.
- Indício.
- Inconclusivo.
- Necessidade de revisão humana.

Severidades:

- Baixa.
- Moderada.
- Alta.
- Crítica.

Cada apontamento deverá conter:

- Identificador da cláusula.
- Texto da cláusula.
- Página.
- Categoria jurídica.
- Descrição.
- Severidade.
- Confiança.
- Referências verificáveis.
- Sugestão de revisão.
- Estado de revisão humana.

## 13. Plano de testes

### Backend

- Registro e login.
- JWT e usuário ativo.
- Isolamento cross-tenant.
- Organização, contrato e membership.
- Upload PDF válido.
- Rejeição de arquivo falso.
- Limites de tamanho e páginas.
- Extração textual.
- Pseudonimização.
- Publicação jurídica.
- Vigência normativa.
- Recuperação publicada.
- JSON do Gemini inválido.
- Referência não recuperada.
- Reporte estruturado.
- Retry de jobs.

### Segurança

- Prompt injection direto e indireto.
- Vazamento cross-tenant.
- Exposição de PII em logs.
- Upload malicioso.
- Secret leakage.
- SRRF em fontes jurídicas.
- Expurgo e retenção.

### Frontend

- Login e registro.
- Redirecionamento sem token.
- Criação de organização e contrato.
- Upload e extração.
- Polling de análise.
- Relatório vazio e com apontamentos.
- Responsividade e acessibilidade.
- Navegação por teclado.

## 14. Observabilidade

Registrar:

- Request ID.
- Job ID.
- Tenant ID.
- Status e latency.
- Tentativas de retry.
- Custo e tokens.
- Falha do modelo.
- Validade das referências.
- Taxa de inconclusivos.
- Taxa de alucinação.

Logs não podem conter:

- Texto integral do contrato.
- PII.
- Prompt completo.
- API keys.
- Tokens de sessão.

## 15. Roadmap

### Fase 1 - Fundação

Status: concluída.

- Monorepo.
- Backend FastAPI.
- Frontend Next.js.
- Autenticação.
- Organizações e contratos.
- Banco inicial.

### Fase 2 - Documentos

Status: concluída.

- Upload PDF.
- Validação.
- Armazenamento.
- Extração por página.
- Visualização PDF.

### Fase 3 - Segurança e RAG

Status: parcialmente concluída.

- Pseudonimização básica.
- Base jurídica versionada.
- Publicação e vigência.
- Recuperação lexical.
- Adapter Gemini seguro.

Próximos itens:

- Mapeamento reversível cifrado.
- Embeddings.
- Busca híbrida.
- OCR.
- Reranking.

### Fase 4 - Processamento assíncrono

Status: concluída em formato inicial.

- Jobs persistentes.
- Worker em background.
- Status e retries.
- Endpoint de relatório.

Próximos itens:

- Worker externo separado.
- Fila gerenciada.
- Cancelamento e reexecução.
- Backoff e DLQ.

### Fase 5 - Relatórios e UX

Status: parcialmente concluída.

- Relatório estruturado.
- Painel de apontamentos.
- Página e referências.
- Estados de análise.

Próximos itens:

- Tela dedicada por contrato.
- Tela dedicada por análise.
- Destaque visual no PDF.
- Exportação PDF/DOCX.
- Histórico de análises.
- Revisão humana.

### Fase 6 - Produção

Status: parcialmente iniciada; PostgreSQL e Supabase Storage estão disponíveis como opções, mas a implantação e o hardening de produção ainda não foram feitos.

- Provisionar e validar PostgreSQL gerenciado no ambiente de produção.
- Provisionar bucket privado do Supabase Storage e configurar retenção e políticas operacionais.
- Fila gerenciada.
- pgvector ou vector store separado.
- Deploy frontend/backend.
- CI/CD.
- Backup e restore.
- LGPD, retenção e auditoria.
- Pentest.
- Monitoramento e alertas.
- Avaliação jurídica assistiva.

## 16. Decisões pendentes

Antes da produção, decidir:

- PostgreSQL gerenciado via Supabase versus infraestrutura própria.
- pgvector versus vector store separado.
- Redis/Celery versus fila gerenciada.
- Supabase Storage versus S3 compatível.
- Proveniente e versão estável do Gemini.
- Estratégia de OCR.
- Estratégia de embeddings.
- Modelo de PII/NER.
- Tempo de retenção de documentos e mapeamentos.
- Modelo de revisão humana.
- Modelo de auditoria e exportação LGPD.

## 17. Critérios de go-live

Não iniciar produção até:

- Testes cross-tenant aprovados.
- Pseudonimização revisada por casos reais.
- Base jurídica publicada com fontes verificáveis.
- Prompt injection coberto por regressão.
- Nenhuma resposta criada sem referência válida.
- Backup e restore testados.
- Retenção e expurgo automatizados.
- Observabilidade sem PII.
- Pentest concluído.
- UX com disclaimer profissional inequívoco.

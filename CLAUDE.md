# CLAUDE.md

Guia técnico para desenvolvimento no projeto **Gestão POP**. Para visão geral pública, ver `README.md`. Para histórico de mudanças, ver `CHANGELOG.md`.

## Projeto

Sistema de Gestão de POPs (Procedimentos Operacionais Padrão) da **Magna Proteção Automotiva**. Permite que admins solicitem o mapeamento de processos via link público, que destinatários preencham um wizard de 8 seções com autosave, e que o sistema gere documentos Word formatados a partir dos dados.

Arquitetura monorepo: React frontend + FastAPI backend + SQLite.

## Stack

**Backend**
- FastAPI 0.115 + Python 3.12
- SQLite (WAL mode + foreign keys ativos)
- python-jose (JWT) + bcrypt
- python-docx (geração Word) + reportlab + httpx
- Uvicorn com `--reload`

**Frontend**
- React 18 + Vite 5 + TypeScript
- Tailwind CSS + shadcn/ui (Radix primitives) + lucide-react
- TanStack Query (cache de servidor)
- Axios (cliente HTTP) + react-router-dom v6

## Como rodar

### Dev local (Windows do Juan)

```bash
# Backend (porta 8001, so escuta em 127.0.0.1)
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8001

# Frontend (porta 5175, proxy /api -> 8001)
cd frontend
npm install
npm run dev
```

CORS aceita por padrão `http://localhost:5173`, `http://localhost:5176` e
`http://localhost:3000`. Pra customizar, definir `CORS_ORIGINS` no `.env`.

### Produção (VM rede interna)

Em VM, o backend precisa escutar em `0.0.0.0` (não em `127.0.0.1`) pra aceitar
conexões de outras máquinas. O frontend é buildado (`npm run build`) e servido
por um reverse proxy (Nginx) que também roteia `/api`, `/uploads` e `/saida`
pro backend.

```bash
# 1. Configurar variaveis de ambiente
cp backend/.env.example backend/.env
# editar backend/.env e definir SECRET_KEY (gerar aleatorio), CORS_ORIGINS,
# DB_PATH (ver instrucoes dentro do arquivo)

# 2. Buildar frontend
cd frontend
npm install
npm run build       # gera frontend/dist/

# 3. Subir backend (atras de Nginx, sem --reload)
cd ../backend
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8001
```

Ver plano de deploy completo (Docker, systemd, Nginx) em
`C:\Users\Juan.Pablo\.claude\plans\concurrent-roaming-pearl.md`.

### Variáveis de ambiente

Documentadas em `backend/.env.example`. Resumo:

| Variável | Default | Quando definir |
|---|---|---|
| `DB_PATH` | `{backend}/dados/gestao_pop.db` | Sempre em produção |
| `SECRET_KEY` | `magna-pop-secret-key-change-in-production` | **Sempre em produção** |
| `CORS_ORIGINS` | `localhost:5173,5176,3000` | Quando frontend rodar em outro host |
| `MIRO_ACCESS_TOKEN` | vazio | Pra usar integração Miro |

## Login padrão

- Admin: `admin@magna.com` / `admin123`

Criado automaticamente em `init_db()` no startup do backend.

## Estrutura

```
gestao-pop/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app + lifespan + StaticFiles /uploads
│   │   ├── config.py            # SECRET_KEY, CORS, paths, MIRO_ACCESS_TOKEN
│   │   ├── database.py          # SQLite: 8 tabelas + helpers + migrations idempotentes
│   │   ├── auth.py              # criar_token_acesso, decodificar_token (JWT)
│   │   ├── dependencies.py      # get_current_user, require_admin/validador/interno, valid_token
│   │   ├── models.py            # Pydantic schemas (request/response)
│   │   ├── routers/
│   │   │   ├── auth.py          # POST /login, GET /me
│   │   │   ├── departamentos.py # CRUD departamentos
│   │   │   ├── usuarios.py      # CRUD + PATCH editar + PATCH /senha (reset admin)
│   │   │   ├── processos.py     # listar/obter/atualizar status + edit dados + rascunho
│   │   │   ├── solicitacoes.py  # criar solicitação + listar tokens + revogar-claim (deprecado)
│   │   │   ├── formulario.py    # GET/PATCH/POST do formulário público (sem auth)
│   │   │   ├── documentos.py    # gerar Word, fluxograma Mermaid, download
│   │   │   ├── calendario.py    # listar revisões
│   │   │   ├── notificacoes.py  # listar pendentes
│   │   │   └── miro.py          # criar board no Miro a partir do processo
│   │   └── services/
│   │       ├── gerar_pop.py     # Geração Word a partir de template Magna
│   │       ├── mermaid_generator.py # syntax Mermaid + HTML
│   │       ├── miro_service.py  # Cliente Miro REST
│   │       └── bpmn_generator.py # PDF BPMN via reportlab (legado)
│   ├── templates/
│   │   └── template_pop.docx    # Template oficial com logo + tabela de metadados
│   ├── dados/                   # SQLite (gitignored)
│   ├── uploads/                 # Imagens das etapas (gitignored)
│   ├── saida/                   # Word gerados (gitignored)
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   │   └── client.ts        # Axios global + JWT interceptor + 401 redirect
│   │   ├── lib/
│   │   │   ├── api-helpers.ts   # Funções tipadas para todos os endpoints
│   │   │   ├── formClient.ts    # Cliente Axios dedicado ao formulário público
│   │   │   └── utils.ts
│   │   ├── hooks/
│   │   │   ├── useDebouncedEffect.ts # Hook genérico de debounce (autosave)
│   │   │   ├── use-toast.ts
│   │   │   └── use-mobile.tsx
│   │   ├── contexts/
│   │   │   └── AuthContext.tsx  # Login + isVisualizadorExterno helper
│   │   ├── components/
│   │   │   ├── AppLayout.tsx    # Layout autenticado + guard de rotas por perfil
│   │   │   ├── AppSidebar.tsx   # Navegação lateral filtrada por perfil
│   │   │   ├── ui/              # shadcn/ui (Button, Dialog, Popover, etc.)
│   │   │   └── wizard/
│   │   │       ├── types.ts            # ProcessoDados, Etapa, Ramificacao, SubEtapa
│   │   │       ├── helpers.ts          # emptyProcessoDados, hidratarDados, sectionValidators
│   │   │       ├── fieldMetadata.ts    # FIELD_META: copy de cada campo (label/helper/ajuda)
│   │   │       ├── FieldWithHelp.tsx   # Wrapper Label + Popover ajuda + Input/Textarea
│   │   │       ├── EtapaEditor.tsx     # Renderização de UMA etapa com ramificações/imagens
│   │   │       ├── FormWizard.tsx      # Shell: stepper + section atual + footer
│   │   │       ├── WizardStepper.tsx   # Stepper horizontal (mobile fallback textual)
│   │   │       ├── WizardFooter.tsx    # Voltar/Avançar/Enviar (botão único condicional)
│   │   │       └── sections/           # 8 seções: Processo, Identificação, Objetivo,
│   │   │                               # PassoAPasso, Responsáveis, Exceções,
│   │   │                               # Melhorias, Revisão
│   │   └── pages/
│   │       ├── Login.tsx
│   │       ├── Dashboard.tsx
│   │       ├── Processos.tsx        # Lista + modal Ver + modal Editar (admin) com FormWizard
│   │       ├── Solicitacoes.tsx
│   │       ├── Calendario.tsx
│   │       ├── Usuarios.tsx         # CRUD + dialog Editar/Reset senha
│   │       ├── FormularioPublico.tsx # Wizard sem auth + autosave + submit
│   │       ├── FluxogramaEditor.tsx
│   │       └── NotFound.tsx
│   ├── vite.config.ts            # proxy /api → :8001
│   └── package.json
├── CLAUDE.md                    # este arquivo
├── README.md                    # visão geral pública
├── CHANGELOG.md                 # histórico de mudanças
└── .gitignore                   # exclui .env, *.db, venv/, node_modules/, uploads/, saida/
```

## Banco de dados (8 tabelas)

| Tabela | Descrição |
|---|---|
| `departamentos` | nome, sigla, ativo |
| `usuarios` | nome, email, senha_hash, perfil, ativo, **`origem`** (NULL ou `'formulario'`) |
| `processos` | nome, codigo, departamento_id, status, dados (JSON), versao, criado_por, preenchido_por, aprovado_por, data_revisao, arquivo_word/fluxograma |
| `form_tokens` | token (UUID), processo_id, tipo (`novo`\|`revisao`), criado_por, **`usuario_vinculado_id`** (deprecado), usado, expira_em |
| **`form_rascunhos`** | (NOVA) token PK, processo_id, dados (JSON), atualizado_em — guarda o rascunho do formulário em andamento |
| `revisao_calendario` | processo_id, data_revisao, notificado, completado |
| `notificacoes` | tipo, processo_id, usuario_id, mensagem, enviado |
| `historico_processos` | processo_id, acao, usuario_id (NULL para `submit_audit`), dados_snapshot, detalhes |

`init_db()` em `database.py` cria tabelas + popula departamentos iniciais + cria admin padrão + roda migrations idempotentes (`PRAGMA table_info` para detectar colunas faltantes).

## Permissões (3 perfis)

- **`admin`** — acesso completo, CRUD de usuários, edição direta de processos, reset de senhas
- **`validador`** — aprovar/reprovar/revisar processos, ver calendário e notificações
- **`visualizador`** — apenas leitura
- **Visualizador "externo"** — usuário com `perfil='visualizador'` AND `origem='formulario'`. Foi criado pelo fluxo antigo de claim/login do formulário público (deprecado). Continua podendo logar mas tem acesso restrito:
  - Sidebar reduzida a só **Processos**
  - `/processos` filtra automaticamente para `status='aprovado'`
  - Rotas administrativas (calendário, notificações, solicitações, miro, contagem, vencendo, histórico) retornam **403**
  - Documentos (Word/Mermaid/download) só funcionam para processos **aprovados**

Helper backend: `eh_visualizador_externo(user)` em `app/dependencies.py`.
Helper frontend: `isVisualizadorExterno(user)` em `contexts/AuthContext.tsx`.

## Fluxo do formulário público

1. Admin loga e cria solicitação em `/solicitacoes` → backend gera `processo` (status=`rascunho`) + `form_token`
2. Admin copia o link `http://localhost:5176/formulario/{token}` e envia para o destinatário
3. Destinatário abre o link → frontend chama `GET /api/formulario/{token}/status` → vai direto para o wizard (sem cadastro/login)
4. Wizard de **8 seções** (Processo, Identificação, Objetivo, Passo a Passo, Responsáveis, Exceções, Melhorias, Revisão)
5. A cada mudança, autosave debounced (1.5s) → `PATCH /api/formulario/{token}/rascunho` → upsert em `form_rascunhos`
6. Posição do stepper persistida em `sessionStorage[wizard-step-{token}]` (volta exatamente onde parou ao reabrir)
7. Imagens de etapas vão direto para `POST /api/formulario/{token}/upload` → salvas em `backend/uploads/{processo_id}/`
8. Submissão final → `POST /api/formulario/{token}` → copia `form_rascunhos.dados` → `processos.dados`, status vira `pendente`, `form_tokens.usado=1`, deleta o rascunho, registra `historico_processos.acao='submit_audit'` com IP+nome+UA

**Sem autenticação no formulário público** — qualquer pessoa que tenha o link consegue preencher. O nome do preenchedor é coletado dentro do form (campo `preenchidoPor` na Sec 2). Audit registra IP/nome/user-agent no submit como rastreabilidade mínima.

## API endpoints

Todos sob `/api`. JWT no header `Authorization: Bearer {token}` quando exigido.

### Auth e usuários
- `POST /auth/login` — autentica, retorna JWT + user
- `GET /auth/me` — dados do usuário logado
- `GET /usuarios` — lista (admin)
- `POST /usuarios` — cria (admin)
- `PATCH /usuarios/{id}` — edita nome/perfil/ativo (admin)
- `PATCH /usuarios/{id}/senha` — redefine senha (admin)

### Departamentos
- `GET /departamentos` — lista
- `GET /departamentos/{id}`
- `POST /departamentos` (admin)
- `DELETE /departamentos/{id}` (admin)

### Processos
- `GET /processos[?status=]` — lista (filtra automático para `aprovado` se externo)
- `GET /processos/{id}` — detalhes (403 se externo e não-aprovado)
- `GET /processos/contagem` (require_interno)
- `GET /processos/vencendo[?dias=]` (require_interno)
- `GET /processos/{id}/historico` (require_interno)
- `GET /processos/{id}/rascunho` (validador) — visão admin do rascunho em andamento
- `PATCH /processos/{id}/status` (validador)
- `PATCH /processos/{id}/dados` (admin) — edição direta dos dados JSON

### Solicitações
- `POST /solicitacoes` — cria processo + token (admin)
- `GET /solicitacoes/tokens` — lista tokens com info de rascunho (admin)
- `POST /solicitacoes/tokens/{token}/revogar-claim` — deprecado, mantido para compat

### Formulário público (sem auth)
- `GET /formulario/{token}/status` → `{estado, nome_processo, tem_acesso_criado}`
- `GET /formulario/{token}` → dados do processo + rascunho
- `PATCH /formulario/{token}/rascunho` → autosave
- `POST /formulario/{token}` → submissão final + audit
- `POST /formulario/{token}/upload` → imagem de etapa
- `POST /formulario/{token}/claim` → **410 Gone** (deprecado)

### Documentos
- `POST /documentos/{id}/word` — gera Word (admin/validador/aprovado-externo)
- `POST /documentos/{id}/fluxograma` — gera Mermaid HTML
- `GET /documentos/{id}/mermaid-html`
- `GET /documentos/{id}/download/{tipo}` — baixa Word
- `POST /miro/{id}/create-board` (require_interno)

### Outras
- `GET /calendario/revisoes` (require_interno)
- `GET /calendario/proximas` (require_interno)
- `GET /notificacoes` (require_interno)

## Geração de Word — 12 seções

`backend/app/services/gerar_pop.py` → `_adicionar_secoes(doc, dados)` adiciona seções condicionalmente (`_add_section_if` só renderiza heading se houver pelo menos um campo com conteúdo, evitando seções vazias em processos legados):

1. **Objetivo** — `objetivo`
2. **Setor / Departamento** — `setor` (fallback `departamento_nome`)
3. **Identificação do Executante** — `cargo`, `tempoExecucao`, `sucessividade`
4. **Resultado Esperado do Processo** — `gatilho`, `resultadoFinal`, `areasImpactadas`, `participantes`
5. **Frequência** + **Responsável** — `frequencia`, `responsavel`
6. **Aprovação e Controle** — `substituto`, `aprovador`, `notificados`, `regrasNormas`
7. **Ferramentas Utilizadas** — `ferramentas[]` (bullets)
8. **Passo a Passo Detalhado** — `etapas[]` com título, descrição, ferramenta, **tempo médio**, **imagem embutida**, suporte a ramificações com sub-etapas
9. **Indicadores e Impacto** — `volumeMensal`, `prazosLegais`, `consequenciasNaoExecucao`
10. **Exceções e Tratativas** — `errosComuns` (Situação), `solucoes` (Tratativa), `situacoesCriticas`
11. **Melhorias Sugeridas** — `oQueMudaria`, `automatizaveis`, `informacoesValidar`, `feedbackAdicional`
12. **Observações** — `observacoes`

Helpers do gerador:
- `_g(dados, *keys)` — pega o primeiro valor não vazio (fallback camelCase ↔ snake_case)
- `_add_section_if(doc, titulo, [(label, valor)])` — só renderiza se houver conteúdo
- `_inserir_imagem_etapa(doc, imagem_url)` — resolve `/uploads/...` para path absoluto, faz `add_picture` centralizado, fallback texto se faltar/formato inválido

## Cores e fontes

- **Primária**: HSL(355, 78%, 45%) — vermelho/crimson Magna
- **Sucesso**: verde
- **Fontes**: Inter (corpo) + Space Grotesk (headings)

## Convenções

- Backend usa **snake_case** em JSON do banco (`nome_processo`, `data_revisao`) e nos campos legados de payload
- Frontend usa **camelCase** no estado TypeScript (`nomeProcesso`, `dataRevisao`)
- `hidratarDados()` em `wizard/helpers.ts` faz fallback entre os dois ao carregar do servidor
- `handleSubmit()` constrói payload mantendo snake_case para campos legados e camelCase para campos novos (o backend grava JSON sem schema fixo)

## Segurança

- JWT com expiração de 24h
- Senhas com bcrypt (cost padrão)
- Admin não pode desativar a si mesmo nem remover seu próprio perfil de admin
- `require_interno` bloqueia visualizador externo em endpoints administrativos
- `_garantir_acesso` em documentos.py bloqueia externo de baixar Word/Mermaid de processos não-aprovados
- Audit `submit_audit` registra IP + nome + user-agent no submit do formulário público

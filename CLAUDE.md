# CLAUDE.md

## Projeto

Sistema de Gestao de POPs (Procedimentos Operacionais Padrao) para a Magna Protecao Automotiva.
Arquitetura monorepo: React frontend + FastAPI backend.

## Stack

- **Backend**: FastAPI + Python 3.12 + SQLite (WAL mode)
- **Frontend**: React 18 + Vite + TypeScript + Tailwind CSS + shadcn/ui
- **Auth**: JWT (python-jose) + bcrypt
- **Docs**: python-docx (Word) + reportlab (BPMN PDF) + Mermaid.js

## Como rodar

```bash
# Backend (porta 8000)
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Frontend (porta 5173, proxy /api -> 8000)
cd frontend
npm install
npm run dev
```

## Login padrao

- Admin: `admin@magna.com` / `admin123`

## Estrutura

```
gestao-pop/
├── backend/
│   ├── app/
│   │   ├── main.py          # FastAPI app
│   │   ├── config.py        # Settings
│   │   ├── database.py      # SQLite: 7 tabelas
│   │   ├── auth.py          # JWT
│   │   ├── dependencies.py  # Auth guards
│   │   ├── models.py        # Pydantic schemas
│   │   ├── routers/         # 9 routers (auth, processos, etc.)
│   │   └── services/        # gerar_pop, bpmn_generator, mermaid_generator
│   ├── templates/            # template_pop.docx
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/client.ts     # Axios + JWT
│   │   ├── contexts/         # AuthContext
│   │   ├── lib/api-helpers.ts # REST API calls
│   │   ├── components/       # shadcn/ui + AppSidebar
│   │   └── pages/            # 7 paginas
│   └── package.json
└── CLAUDE.md
```

## API Endpoints

- `POST /api/auth/login` — autenticacao
- `GET /api/departamentos` — listar departamentos
- `GET/POST /api/usuarios` — CRUD usuarios (admin)
- `GET/PATCH /api/processos` — CRUD processos
- `POST /api/solicitacoes` — criar solicitacao + token
- `GET/POST /api/formulario/:token` — formulario publico
- `POST /api/documentos/:id/word|fluxograma` — gerar documentos
- `GET /api/calendario/revisoes|proximas` — calendario
- `GET /api/notificacoes` — notificacoes

## Banco de dados (7 tabelas)

departamentos, usuarios, processos, form_tokens, revisao_calendario, notificacoes, historico_processos

## Cores

Primaria: HSL(355, 78%, 45%) — vermelho/crimson
Fontes: Inter (corpo) + Space Grotesk (headings)

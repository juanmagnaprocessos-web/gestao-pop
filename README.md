# Gestão POP — Magna Proteção Automotiva

Sistema interno para mapeamento, gestão e padronização de **Procedimentos Operacionais Padrão (POPs)** da Magna Proteção Automotiva.

Permite que administradores criem solicitações de mapeamento e enviem links para colaboradores preencherem um formulário guiado de 8 seções. Os dados são salvos automaticamente, validados internamente, e geram documentos Word formatados a partir do template oficial da empresa.

---

## ✨ Principais features

- 📝 **Wizard de 8 seções** — formulário multi-step com stepper navegável (Processo, Identificação, Objetivo, Passo a Passo, Responsáveis, Exceções, Melhorias, Revisão)
- 💾 **Rascunho persistente** — autosave debounced; o usuário pode fechar a aba e voltar exatamente onde parou
- 🔓 **Acesso público via link** — destinatário não precisa criar conta; o admin gera o link e envia
- 📄 **Geração de Word** — documento gerado automaticamente em 12 seções a partir do template oficial Magna, com imagens das etapas embutidas
- 🎯 **Edição administrativa** — admin pode editar qualquer campo de um processo já enviado, com navegação livre pelas seções
- 👥 **Controle de acesso por perfil** — admin / validador / visualizador, com restrição extra para visualizadores externos (só veem processos aprovados)
- 🔑 **Reset de senha pelo admin** — sem fluxo de email; admin define a senha temporária diretamente
- 📊 **Fluxograma interativo** — geração automática de Mermaid + integração com Miro para boards
- 🔍 **Auditoria mínima** — IP + nome + user-agent registrados em `historico_processos` no momento do submit

---

## 🛠 Stack

| Camada | Tecnologias |
|---|---|
| Backend | FastAPI 0.115 · Python 3.12 · SQLite (WAL) · python-jose · bcrypt · python-docx · reportlab |
| Frontend | React 18 · Vite 5 · TypeScript · Tailwind CSS · shadcn/ui · TanStack Query · Axios |
| Documentos | python-docx (Word) · Mermaid.js (fluxograma) · Miro REST API |

---

## 🚀 Quick start

```bash
# 1. Clone
git clone https://github.com/juanmagnaprocessos-web/gestao-pop.git
cd gestao-pop

# 2. Backend (porta 8001)
cd backend
python -m venv venv
venv\Scripts\activate            # Windows
# source venv/bin/activate       # Linux/Mac
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8001

# 3. Frontend (porta 5176, em outro terminal)
cd frontend
npm install
npm run dev
```

Abra `http://localhost:5176` e logue com:
- **Email**: `admin@magna.com`
- **Senha**: `admin123`

---

## 📁 Estrutura de alto nível

```
gestao-pop/
├── backend/                 # FastAPI + SQLite
│   ├── app/
│   │   ├── routers/         # 10 routers REST
│   │   ├── services/        # gerar_pop, mermaid, miro
│   │   ├── database.py      # 8 tabelas + migrations
│   │   └── ...
│   └── templates/           # template_pop.docx oficial
├── frontend/                # React + Vite
│   └── src/
│       ├── components/wizard/  # Wizard de 8 seções
│       ├── pages/              # 9 telas
│       └── lib/                # Clientes Axios + helpers
├── CLAUDE.md                # Documentação técnica completa
├── CHANGELOG.md             # Histórico de mudanças
└── README.md                # você está aqui
```

---

## 📚 Documentação

- 📖 **[CLAUDE.md](./CLAUDE.md)** — referência técnica completa: arquitetura, banco de dados, todos os endpoints, fluxos, permissões, convenções
- 📝 **[CHANGELOG.md](./CHANGELOG.md)** — histórico de versões no formato Keep a Changelog

---

## 🔒 Licença e uso

Projeto interno. Propriedade da **Magna Proteção Automotiva**. Não distribuir.

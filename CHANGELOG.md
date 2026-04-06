# Changelog

Todas as mudanças notáveis deste projeto serão documentadas neste arquivo. Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/).

## [Não publicado]

### Conhecidos (a corrigir)

- Bugs identificados em testes finais durante a sessão de 2026-04-06 — pendentes para próxima sessão.

---

## [2026-04-06]

Sessão longa de evolução do formulário público de POP, controle de acesso, edição administrativa e ferramentas de auditoria.

### Adicionado

- **Rascunho persistente do formulário público** — nova tabela `form_rascunhos` (token PK, dados JSON, atualizado_em). Autosave debounced a cada 1.5s via `PATCH /api/formulario/{token}/rascunho` com `AbortController` cancelando requests em voo.
- **Wizard multi-step de 8 seções** no formulário — Processo, Identificação, Objetivo, Passo a Passo, Responsáveis, Exceções, Melhorias, Revisão. Stepper horizontal navegável (mobile fallback textual). Posição persistida em `sessionStorage[wizard-step-{token}]`.
- **Helper de ajuda contextual `FieldWithHelp`** — popover por campo com label, helper text e explicação detalhada. Toda a copy centralizada em `wizard/fieldMetadata.ts`.
- **Campo "Tempo médio"** dentro de cada Etapa — input livre tipo "5 minutos". Renderizado no Word.
- **Edição administrativa de processos** — botão "Editar" no `Processos.tsx` (admin-only). Modal abre com `FormWizard mode="admin"` (validação permissiva, navegação livre) + campo Data de Revisão separado fora do wizard. Endpoint backend `PATCH /api/processos/{id}/dados`.
- **Edição de usuário e reset de senha pelo admin** — dialog Editar Usuário em `Usuarios.tsx` com nome/perfil/ativo + seção colapsada para redefinir senha. Endpoints `PATCH /api/usuarios/{id}` e `PATCH /api/usuarios/{id}/senha`. Proteções: admin não pode desativar a si mesmo nem remover seu próprio perfil; senha mínimo 6 chars.
- **Restrição de acesso para visualizador externo** — usuário com `perfil='visualizador'` AND `origem='formulario'` (criado pelo claim antigo). Sidebar reduzida a só Processos, rotas administrativas redirecionam, `/processos` filtra automaticamente para `status='aprovado'`. Backend: helper `eh_visualizador_externo` + dependency `require_interno`. Frontend: `isVisualizadorExterno` em `AuthContext`.
- **12 seções no Word** reorganizadas em `gerar_pop.py` — Objetivo, Setor/Departamento, Identificação do Executante, Resultado Esperado do Processo, Frequência, Responsável, **Aprovação e Controle**, Ferramentas, Passo a Passo Detalhado, **Indicadores e Impacto** (volume + prazos críticos + impacto em caso de falha), **Exceções e Tratativas** (situação + tratativa + situações críticas), Melhorias Sugeridas, Observações.
- **Imagens das etapas embutidas no Word** — `_inserir_imagem_etapa` resolve `/uploads/...` para path absoluto, faz `add_picture` centralizado, fallback texto para arquivos faltantes ou formatos não suportados.
- **Helper `_add_section_if`** no gerador de Word — só renderiza heading se houver pelo menos um campo com conteúdo (processos antigos não geram seções vazias).
- **Audit do submit** — `submit_audit` em `historico_processos` com IP + nome declarado + user-agent. Único rastro de quem preencheu, dado que o formulário é público.
- **Endpoint `GET /api/processos/{id}/rascunho`** (validador) — visão admin do rascunho em andamento.
- **Endpoint `POST /api/solicitacoes/tokens/{token}/revogar-claim`** — implementado mas marcado como deprecado depois da remoção do auth.
- **Cliente Axios dedicado `formClient.ts`** — separado do client global para evitar contaminação do `AuthContext` quando o fluxo de auth do formulário existia.
- **Hook `useDebouncedEffect.ts`** — hook genérico para autosave.
- **CORS** agora aceita `localhost:5176` (porta atual do Vite após fallback automático).

### Mudado

- **Formulário público não exige mais cadastro/login** — qualquer pessoa que tenha o link consegue acessar e preencher. Backend usa nova dependency `valid_token` no lugar de `require_token_owner`. Frontend `FormularioPublico.tsx` reescrito para pular direto da fase `loading` para `preenchendo`, sem telas intermediárias de "Criar acesso" / "Login" / "Sem permissão".
- **Switch "É ponto de decisão?"** movido do final da etapa para o **header** da etapa, ao lado do nome "Etapa N". Acentuação corrigida.
- **Stepper do wizard** — todos os 8 botões agora são clicáveis a qualquer momento (navegação livre). Validação acontece apenas ao tentar enviar.
- **Modal admin de edição** cresce para `max-w-4xl` com `flex flex-col` para acomodar o stepper sem quebrar layout.
- **Sidebar do AppLayout** filtra itens por perfil — visualizador externo só vê "Processos".
- **AuthContext** expõe `user.origem` e helper `isVisualizadorExterno`.
- **`Login.tsx`** redireciona externos direto para `/processos` em vez de `/dashboard`.
- **`listar_tokens` no backend** faz LEFT JOIN com `form_rascunhos` para incluir `rascunho_atualizado_em` e info de usuário vinculado (legado).
- **`gerar_pop.py`** converte cada etapa para incluir `tempo_medio` no Word (atividade e ramificação).
- **`Inches`** importado de `docx.shared` em `gerar_pop.py` para suportar `add_picture`.
- **CORS limpo** — só `5173`, `5176`, `3000` (removido `5174`/`5175` que pertenciam a outros processos na máquina).

### Removido

- **`frontend/src/components/ProcessoFormBody.tsx`** — substituído pelo wizard `frontend/src/components/wizard/`.
- **Telas de "Criar acesso", "Login do formulário" e "Acesso negado"** do `FormularioPublico.tsx`.
- **Funções `handleClaim`, `handleLogin`** e estados `auth*` do `FormularioPublico.tsx`.
- **Endpoint `POST /api/formulario/{token}/claim`** — agora retorna **410 Gone** com mensagem "Endpoint descontinuado — formulário público não exige mais cadastro".
- **Verificação de JWT** dos endpoints do formulário público (GET, PATCH rascunho, POST submit, POST upload).
- **Card "Revisão" antigo** com resumo dentro do `ProcessoFormBody` (substituído pela seção 8 do wizard).

### Corrigido

- 🐛 **Tela branca no admin ao clicar Editar processo** — `import { Input }` faltando em `frontend/src/pages/Processos.tsx`. Causa raiz identificada via red team agent.
- 🐛 **Imagens das etapas não apareciam no Word** — `gerar_pop.py` ignorava `imagem_url` na seção de atividade. Implementado `_inserir_imagem_etapa` com `doc.add_picture(width=Inches(5.5))` centralizado.
- 🐛 **Bug do `tipo=None`** em etapas legadas — `etapa.get("tipo", "atividade")` retornava `None` quando a chave existia com valor `null`. Workaround: defensive check em `_normalizar_dados`.
- 🐛 **Reset de senha** sem validação — agora exige mínimo 6 caracteres (422).
- 🐛 **Admin podia desativar a si mesmo** — agora bloqueado (400) para evitar lock-out.
- 🐛 **Admin podia remover o próprio perfil de admin** — agora bloqueado (400).
- 🐛 **Audit não distinguia submit do claim** — agora há dois tipos de evento: `claim_formulario` (legado) e `submit_audit` (atual).
- 🐛 **WatchFiles do uvicorn** com falhas intermitentes em mudanças no `gerar_pop.py` — resolvido com restart manual quando necessário.

### Segurança

- **Audit no submit do formulário público** com IP + nome declarado + user-agent — única rastreabilidade dado que o fluxo é sem auth.
- **Visualizador externo** restrito a endpoints administrativos via `require_interno`.
- **Documentos** (Word/Mermaid/download) só são gerados/baixados por externo se `processo.status='aprovado'`.
- **Admin não pode comprometer sua própria conta** (desativar/remover perfil de admin).
- **Senhas com bcrypt** (cost padrão), JWT com expiração de 24h.

### Documentação

- **`CLAUDE.md`** atualizado para refletir a arquitetura real (8 tabelas, wizard, 12 seções Word, fluxo sem auth, ACL de visualizador externo, todos os endpoints novos).
- **`README.md`** novo na raiz — visão geral pública para o GitHub.
- **`CHANGELOG.md`** novo na raiz — formato Keep a Changelog.

---

## [Initial]

- `5fe53a2 feat: Sistema de Gestão de POPs - Magna Proteção Automotiva` — commit inicial do projeto

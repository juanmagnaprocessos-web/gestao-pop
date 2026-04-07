"""
Banco de dados SQLite para o sistema de gestao de POPs.
Adaptado do gerador-pop original para uso com FastAPI.
"""

import sqlite3
import bcrypt
import json
from datetime import datetime, timedelta
from pathlib import Path
from uuid import uuid4

from app.config import DB_PATH

DEPARTAMENTOS_INICIAIS = [
    ("RH/DP", "RH"),
    ("Treinamento", "TR"),
    ("Sinistro", "SI"),
    ("Backoffice", "BO"),
    ("Dados", "DA"),
    ("Processos", "PR"),
    ("Financeiro", "FI"),
    ("Marketing", "MK"),
    ("Juridico", "JU"),
]


def _agora() -> str:
    return datetime.now().strftime("%Y-%m-%dT%H:%M:%S")


def get_db() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def _hash_senha(senha: str) -> str:
    return bcrypt.hashpw(senha.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def _verificar_senha(senha: str, senha_hash: str) -> bool:
    try:
        return bcrypt.checkpw(senha.encode("utf-8"), senha_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def _criar_tabelas(conn: sqlite3.Connection):
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS departamentos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT UNIQUE NOT NULL,
            sigla TEXT UNIQUE NOT NULL CHECK(length(sigla) >= 2 AND length(sigla) <= 3),
            ativo INTEGER DEFAULT 1,
            criado_em TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            senha_hash TEXT NOT NULL,
            perfil TEXT NOT NULL DEFAULT 'validador'
                CHECK(perfil IN ('admin', 'validador', 'visualizador')),
            ativo INTEGER DEFAULT 1,
            criado_em TEXT NOT NULL,
            atualizado_em TEXT
        );

        CREATE TABLE IF NOT EXISTS processos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            codigo TEXT NOT NULL,
            departamento_id INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'rascunho'
                CHECK(status IN ('rascunho', 'pendente', 'revisao', 'aprovado', 'obsoleto')),
            dados JSON,
            versao INTEGER DEFAULT 1,
            comentarios TEXT,
            criado_por INTEGER NOT NULL,
            preenchido_por TEXT,
            aprovado_por INTEGER,
            criado_em TEXT NOT NULL,
            atualizado_em TEXT,
            data_revisao TEXT,
            arquivo_word TEXT,
            arquivo_fluxograma TEXT,
            FOREIGN KEY (departamento_id) REFERENCES departamentos(id),
            FOREIGN KEY (criado_por) REFERENCES usuarios(id),
            FOREIGN KEY (aprovado_por) REFERENCES usuarios(id)
        );

        CREATE TABLE IF NOT EXISTS form_tokens (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            token TEXT UNIQUE NOT NULL,
            processo_id INTEGER NOT NULL,
            tipo TEXT NOT NULL CHECK(tipo IN ('novo', 'revisao')),
            criado_por INTEGER NOT NULL,
            usado INTEGER DEFAULT 0,
            expira_em TEXT NOT NULL,
            criado_em TEXT NOT NULL,
            usado_em TEXT,
            FOREIGN KEY (processo_id) REFERENCES processos(id),
            FOREIGN KEY (criado_por) REFERENCES usuarios(id)
        );

        CREATE INDEX IF NOT EXISTS idx_form_tokens_token ON form_tokens(token);

        CREATE TABLE IF NOT EXISTS revisao_calendario (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            processo_id INTEGER NOT NULL,
            data_revisao TEXT NOT NULL,
            notificado INTEGER DEFAULT 0,
            notificado_em TEXT,
            completado INTEGER DEFAULT 0,
            completado_em TEXT,
            criado_em TEXT NOT NULL,
            FOREIGN KEY (processo_id) REFERENCES processos(id)
        );

        CREATE TABLE IF NOT EXISTS notificacoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tipo TEXT NOT NULL
                CHECK(tipo IN ('revisao_proxima', 'revisao_vencida', 'formulario_pendente', 'processo_aprovado')),
            processo_id INTEGER,
            usuario_id INTEGER,
            destinatario TEXT,
            mensagem TEXT NOT NULL,
            enviado INTEGER DEFAULT 0,
            enviado_em TEXT,
            criado_em TEXT NOT NULL,
            FOREIGN KEY (processo_id) REFERENCES processos(id),
            FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
        );

        CREATE TABLE IF NOT EXISTS historico_processos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            processo_id INTEGER NOT NULL,
            acao TEXT NOT NULL,
            usuario_id INTEGER,
            dados_snapshot JSON,
            detalhes TEXT,
            criado_em TEXT NOT NULL,
            FOREIGN KEY (processo_id) REFERENCES processos(id),
            FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
        );

        CREATE TABLE IF NOT EXISTS form_rascunhos (
            token TEXT PRIMARY KEY,
            processo_id INTEGER NOT NULL,
            dados JSON NOT NULL,
            atualizado_em TEXT NOT NULL,
            FOREIGN KEY (token) REFERENCES form_tokens(token) ON DELETE CASCADE,
            FOREIGN KEY (processo_id) REFERENCES processos(id)
        );

        CREATE INDEX IF NOT EXISTS idx_form_rascunhos_atualizado
            ON form_rascunhos(atualizado_em);
    """)


def _aplicar_migracoes(conn: sqlite3.Connection):
    """Migrations idempotentes para bancos pre-existentes."""
    # form_tokens.usuario_vinculado_id — vincula token ao usuario que reivindicou
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(form_tokens)").fetchall()}
    if "usuario_vinculado_id" not in cols:
        conn.execute(
            "ALTER TABLE form_tokens ADD COLUMN usuario_vinculado_id INTEGER "
            "REFERENCES usuarios(id)"
        )

    # usuarios.origem — marca usuarios criados via claim do formulario
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(usuarios)").fetchall()}
    if "origem" not in cols:
        conn.execute("ALTER TABLE usuarios ADD COLUMN origem TEXT")
    conn.commit()


def _popular_departamentos(conn: sqlite3.Connection):
    cursor = conn.execute("SELECT COUNT(*) FROM departamentos")
    if cursor.fetchone()[0] == 0:
        agora = _agora()
        for nome, sigla in DEPARTAMENTOS_INICIAIS:
            conn.execute(
                "INSERT INTO departamentos (nome, sigla, criado_em) VALUES (?, ?, ?)",
                (nome, sigla, agora),
            )
        conn.commit()


def _criar_admin_padrao(conn: sqlite3.Connection):
    cursor = conn.execute(
        "SELECT COUNT(*) FROM usuarios WHERE email = 'admin@magna.com'"
    )
    if cursor.fetchone()[0] == 0:
        agora = _agora()
        senha_hash = _hash_senha("admin123")
        conn.execute(
            """INSERT INTO usuarios (nome, email, senha_hash, perfil, criado_em)
               VALUES (?, ?, ?, ?, ?)""",
            ("Administrador", "admin@magna.com", senha_hash, "admin", agora),
        )
        conn.commit()


def init_db():
    conn = get_db()
    try:
        _criar_tabelas(conn)
        _aplicar_migracoes(conn)
        _popular_departamentos(conn)
        _criar_admin_padrao(conn)
        conn.commit()
    finally:
        conn.close()


# ═══════════════════════════════════════════════════════════════════════════════
# Departamentos
# ═══════════════════════════════════════════════════════════════════════════════

def listar_departamentos() -> list:
    conn = get_db()
    try:
        rows = conn.execute(
            "SELECT * FROM departamentos WHERE ativo = 1 ORDER BY nome"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def obter_departamento(departamento_id: int) -> dict | None:
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT * FROM departamentos WHERE id = ?", (departamento_id,)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


# ═══════════════════════════════════════════════════════════════════════════════
# Autenticacao e Usuarios
# ═══════════════════════════════════════════════════════════════════════════════

def autenticar(email: str, senha: str) -> dict | None:
    conn = get_db()
    try:
        cursor = conn.execute(
            "SELECT id, nome, email, senha_hash, perfil, origem FROM usuarios "
            "WHERE email = ? AND ativo = 1",
            (email,),
        )
        row = cursor.fetchone()
        if row and _verificar_senha(senha, row["senha_hash"]):
            return {
                "id": row["id"],
                "nome": row["nome"],
                "email": row["email"],
                "perfil": row["perfil"],
                "origem": row["origem"],
            }
        return None
    finally:
        conn.close()


def criar_usuario(nome: str, email: str, senha: str, perfil: str = "validador") -> bool:
    conn = get_db()
    try:
        agora = _agora()
        senha_hash = _hash_senha(senha)
        conn.execute(
            """INSERT INTO usuarios (nome, email, senha_hash, perfil, criado_em)
               VALUES (?, ?, ?, ?, ?)""",
            (nome, email, senha_hash, perfil, agora),
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def listar_usuarios() -> list:
    conn = get_db()
    try:
        rows = conn.execute(
            "SELECT id, nome, email, perfil, ativo, criado_em, atualizado_em "
            "FROM usuarios ORDER BY nome"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def obter_usuario(usuario_id: int) -> dict | None:
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT id, nome, email, perfil, ativo, criado_em, atualizado_em "
            "FROM usuarios WHERE id = ?",
            (usuario_id,),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def atualizar_usuario(
    usuario_id: int,
    nome: str | None = None,
    perfil: str | None = None,
    ativo: bool | None = None,
) -> bool:
    """Atualiza nome, perfil e/ou status de um usuario. Retorna True se algo mudou."""
    conn = get_db()
    try:
        campos = []
        valores: list = []
        if nome is not None:
            campos.append("nome = ?")
            valores.append(nome)
        if perfil is not None:
            if perfil not in ("admin", "validador", "visualizador"):
                raise ValueError(f"perfil invalido: {perfil}")
            campos.append("perfil = ?")
            valores.append(perfil)
        if ativo is not None:
            campos.append("ativo = ?")
            valores.append(1 if ativo else 0)
        if not campos:
            return False
        agora = _agora()
        campos.append("atualizado_em = ?")
        valores.append(agora)
        valores.append(usuario_id)
        cursor = conn.execute(
            f"UPDATE usuarios SET {', '.join(campos)} WHERE id = ?",
            valores,
        )
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


def redefinir_senha_usuario(usuario_id: int, nova_senha: str) -> bool:
    """Redefine a senha de um usuario (admin-only)."""
    conn = get_db()
    try:
        senha_hash = _hash_senha(nova_senha)
        agora = _agora()
        cursor = conn.execute(
            "UPDATE usuarios SET senha_hash = ?, atualizado_em = ? WHERE id = ?",
            (senha_hash, agora, usuario_id),
        )
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


# ═══════════════════════════════════════════════════════════════════════════════
# Processos
# ═══════════════════════════════════════════════════════════════════════════════

def _gerar_codigo(conn: sqlite3.Connection, departamento_id: int) -> str:
    cursor = conn.execute(
        "SELECT sigla FROM departamentos WHERE id = ?", (departamento_id,)
    )
    row = cursor.fetchone()
    sigla = row["sigla"] if row else "XX"
    cursor = conn.execute(
        "SELECT COUNT(*) FROM processos WHERE departamento_id = ?",
        (departamento_id,),
    )
    seq = cursor.fetchone()[0] + 1
    return f"POP-{sigla}-{str(seq).zfill(3)}"


def listar_processos(status: str = None) -> list:
    conn = get_db()
    try:
        base_sql = """
            SELECT p.*,
                   u.nome AS aprovador_nome,
                   d.nome AS departamento_nome,
                   d.sigla AS departamento_sigla
            FROM processos p
            LEFT JOIN usuarios u ON p.aprovado_por = u.id
            LEFT JOIN departamentos d ON p.departamento_id = d.id
        """
        if status:
            rows = conn.execute(
                base_sql + " WHERE p.status = ? ORDER BY p.criado_em DESC",
                (status,),
            ).fetchall()
        else:
            rows = conn.execute(
                base_sql + " ORDER BY p.criado_em DESC"
            ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def obter_processo(processo_id: int) -> dict | None:
    conn = get_db()
    try:
        row = conn.execute(
            """SELECT p.*,
                      u.nome AS aprovador_nome,
                      d.nome AS departamento_nome,
                      d.sigla AS departamento_sigla
               FROM processos p
               LEFT JOIN usuarios u ON p.aprovado_por = u.id
               LEFT JOIN departamentos d ON p.departamento_id = d.id
               WHERE p.id = ?""",
            (processo_id,),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def atualizar_status(
    processo_id: int,
    novo_status: str,
    usuario_id: int = None,
    comentarios: str = None,
):
    conn = get_db()
    try:
        agora = _agora()
        campos = ["status = ?", "atualizado_em = ?"]
        valores = [novo_status, agora]

        if usuario_id and novo_status == "aprovado":
            campos.append("aprovado_por = ?")
            valores.append(usuario_id)

        if comentarios:
            campos.append("comentarios = ?")
            valores.append(comentarios)

        valores.append(processo_id)
        conn.execute(
            f"UPDATE processos SET {', '.join(campos)} WHERE id = ?", valores
        )

        processo = conn.execute(
            "SELECT dados FROM processos WHERE id = ?", (processo_id,)
        ).fetchone()
        snapshot = processo["dados"] if processo else None

        conn.execute(
            """INSERT INTO historico_processos
               (processo_id, acao, usuario_id, dados_snapshot, detalhes, criado_em)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                processo_id,
                novo_status,
                usuario_id,
                snapshot,
                comentarios or f"Status alterado para {novo_status}",
                agora,
            ),
        )
        conn.commit()
    finally:
        conn.close()


def salvar_arquivos_gerados(processo_id: int, arquivo_word: str, arquivo_fluxograma: str):
    conn = get_db()
    try:
        conn.execute(
            "UPDATE processos SET arquivo_word = ?, arquivo_fluxograma = ? WHERE id = ?",
            (arquivo_word, arquivo_fluxograma, processo_id),
        )
        conn.commit()
    finally:
        conn.close()


def salvar_miro_board(processo_id: int, board_id: str, board_url: str):
    """Persiste o ID e URL do board Miro associado ao processo."""
    conn = get_db()
    try:
        conn.execute(
            "UPDATE processos SET miro_board_id = ?, miro_board_url = ?, atualizado_em = ? WHERE id = ?",
            (board_id, board_url, _agora(), processo_id),
        )
        conn.commit()
    finally:
        conn.close()


def obter_miro_board(processo_id: int) -> dict | None:
    """Retorna {board_id, board_url} se o processo ja tem board Miro, senao None."""
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT miro_board_id, miro_board_url FROM processos WHERE id = ?",
            (processo_id,),
        ).fetchone()
        if row and row["miro_board_id"]:
            return {"board_id": row["miro_board_id"], "board_url": row["miro_board_url"]}
        return None
    finally:
        conn.close()


def limpar_miro_board(processo_id: int):
    """Limpa o vinculo Miro de um processo (usado quando o board nao existe mais)."""
    conn = get_db()
    try:
        conn.execute(
            "UPDATE processos SET miro_board_id = NULL, miro_board_url = NULL WHERE id = ?",
            (processo_id,),
        )
        conn.commit()
    finally:
        conn.close()


def obter_historico(processo_id: int) -> list:
    conn = get_db()
    try:
        rows = conn.execute(
            """SELECT h.*, u.nome AS usuario_nome
               FROM historico_processos h
               LEFT JOIN usuarios u ON h.usuario_id = u.id
               WHERE h.processo_id = ?
               ORDER BY h.criado_em DESC""",
            (processo_id,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def processos_vencendo(dias: int = 30) -> list:
    """Lista processos com data_revisao dentro dos proximos N dias OU vencidos.

    Inclui processos com status pendente/revisao/aprovado (exclui rascunho/obsoleto).
    """
    conn = get_db()
    try:
        limite = (datetime.now() + timedelta(days=dias)).strftime("%Y-%m-%d")
        rows = conn.execute(
            """SELECT p.*,
                      d.nome AS departamento_nome,
                      d.sigla AS departamento_sigla
               FROM processos p
               LEFT JOIN departamentos d ON p.departamento_id = d.id
               WHERE p.status IN ('pendente', 'revisao', 'aprovado')
                 AND p.data_revisao IS NOT NULL
                 AND p.data_revisao != ''
                 AND p.data_revisao <= ?
               ORDER BY p.data_revisao ASC""",
            (limite,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def contar_por_status() -> dict:
    conn = get_db()
    try:
        rows = conn.execute(
            "SELECT status, COUNT(*) AS total FROM processos GROUP BY status"
        ).fetchall()
        return {r["status"]: r["total"] for r in rows}
    finally:
        conn.close()


# ═══════════════════════════════════════════════════════════════════════════════
# Tokens de Formulario
# ═══════════════════════════════════════════════════════════════════════════════

def criar_token(processo_id: int, tipo: str, criado_por: int, dias_validade: int = 30) -> str:
    conn = get_db()
    try:
        agora = _agora()
        token = uuid4().hex
        expira_em = (datetime.now() + timedelta(days=dias_validade)).strftime("%Y-%m-%dT%H:%M:%S")
        conn.execute(
            """INSERT INTO form_tokens
               (token, processo_id, tipo, criado_por, expira_em, criado_em)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (token, processo_id, tipo, criado_por, expira_em, agora),
        )
        conn.commit()
        return token
    finally:
        conn.close()


def validar_token(token: str) -> dict | None:
    conn = get_db()
    try:
        row = conn.execute(
            """SELECT ft.*,
                      p.nome AS processo_nome,
                      p.codigo AS processo_codigo,
                      p.dados AS processo_dados,
                      p.comentarios AS processo_comentarios,
                      p.status AS processo_status,
                      d.nome AS departamento_nome,
                      d.sigla AS departamento_sigla
               FROM form_tokens ft
               LEFT JOIN processos p ON ft.processo_id = p.id
               LEFT JOIN departamentos d ON p.departamento_id = d.id
               WHERE ft.token = ?""",
            (token,),
        ).fetchone()
        if not row:
            return None
        row_dict = dict(row)
        if row_dict["usado"] == 1:
            row_dict["_status"] = "usado"
            return row_dict
        expira_em = datetime.strptime(row_dict["expira_em"], "%Y-%m-%dT%H:%M:%S")
        if datetime.now() > expira_em:
            row_dict["_status"] = "expirado"
            return row_dict
        row_dict["_status"] = "valido"
        return row_dict
    finally:
        conn.close()


def marcar_token_usado(token: str):
    conn = get_db()
    try:
        agora = _agora()
        conn.execute(
            "UPDATE form_tokens SET usado = 1, usado_em = ? WHERE token = ?",
            (agora, token),
        )
        conn.commit()
    finally:
        conn.close()


def listar_tokens() -> list:
    conn = get_db()
    try:
        rows = conn.execute(
            """SELECT ft.*, p.nome AS processo_nome, p.codigo AS processo_codigo,
                      u.nome AS criador_nome,
                      uv.nome AS vinculado_nome,
                      uv.email AS vinculado_email,
                      d.nome AS departamento_nome,
                      fr.atualizado_em AS rascunho_atualizado_em
               FROM form_tokens ft
               LEFT JOIN processos p ON ft.processo_id = p.id
               LEFT JOIN usuarios u ON ft.criado_por = u.id
               LEFT JOIN usuarios uv ON ft.usuario_vinculado_id = uv.id
               LEFT JOIN departamentos d ON p.departamento_id = d.id
               LEFT JOIN form_rascunhos fr ON fr.token = ft.token
               ORDER BY ft.criado_em DESC"""
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


# ═══════════════════════════════════════════════════════════════════════════════
# Rascunho persistente + claim do formulario publico
# ═══════════════════════════════════════════════════════════════════════════════

def obter_status_token(token: str) -> dict:
    """Estado do token para a tela inicial do formulario publico.

    Retorna {estado, nome_processo, tem_acesso_criado}. Estados:
    nao_encontrado | expirado | enviado | rascunho | novo
    Nao vaza o email do usuario vinculado.
    """
    conn = get_db()
    try:
        row = conn.execute(
            """SELECT ft.token, ft.usado, ft.expira_em, ft.usuario_vinculado_id,
                      p.nome AS processo_nome
               FROM form_tokens ft
               LEFT JOIN processos p ON ft.processo_id = p.id
               WHERE ft.token = ?""",
            (token,),
        ).fetchone()
        if not row:
            return {"estado": "nao_encontrado", "nome_processo": None,
                    "tem_acesso_criado": False}

        tem_acesso = row["usuario_vinculado_id"] is not None
        if row["usado"] == 1:
            return {"estado": "enviado", "nome_processo": row["processo_nome"],
                    "tem_acesso_criado": tem_acesso}
        try:
            expira = datetime.strptime(row["expira_em"], "%Y-%m-%dT%H:%M:%S")
        except (ValueError, TypeError):
            expira = datetime.now() - timedelta(days=1)
        if datetime.now() > expira:
            return {"estado": "expirado", "nome_processo": row["processo_nome"],
                    "tem_acesso_criado": tem_acesso}
        estado = "rascunho" if tem_acesso else "novo"
        return {"estado": estado, "nome_processo": row["processo_nome"],
                "tem_acesso_criado": tem_acesso}
    finally:
        conn.close()


def obter_token_com_usuario(token: str) -> dict | None:
    """Row completo de form_tokens (usado pela dependency require_token_owner)."""
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT * FROM form_tokens WHERE token = ?", (token,)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def criar_usuario_externo(nome: str, email: str, senha: str) -> int:
    """Cria usuario perfil 'visualizador' com origem='formulario'.

    Retorna o id. Levanta sqlite3.IntegrityError se o email ja existir.
    """
    conn = get_db()
    try:
        agora = _agora()
        senha_hash = _hash_senha(senha)
        cursor = conn.execute(
            """INSERT INTO usuarios (nome, email, senha_hash, perfil, origem, criado_em)
               VALUES (?, ?, ?, 'visualizador', 'formulario', ?)""",
            (nome, email, senha_hash, agora),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def vincular_usuario_ao_token(token: str, usuario_id: int, dias_extensao: int = 30):
    """Vincula o usuario ao token e estende a validade a partir de agora."""
    conn = get_db()
    try:
        novo_expira = (
            datetime.now() + timedelta(days=dias_extensao)
        ).strftime("%Y-%m-%dT%H:%M:%S")
        conn.execute(
            """UPDATE form_tokens
               SET usuario_vinculado_id = ?, expira_em = ?
               WHERE token = ?""",
            (usuario_id, novo_expira, token),
        )
        conn.commit()
    finally:
        conn.close()


def registrar_claim_audit(
    processo_id: int, usuario_id: int, ip: str, email: str, user_agent: str
):
    """[DEPRECATED] Registra o claim no historico_processos para auditoria.
    Usado pelo fluxo antigo com auth — mantido para retrocompat.
    """
    conn = get_db()
    try:
        agora = _agora()
        detalhes = f"IP={ip or '?'} | Email={email} | UA={(user_agent or '?')[:200]}"
        conn.execute(
            """INSERT INTO historico_processos
               (processo_id, acao, usuario_id, detalhes, criado_em)
               VALUES (?, 'claim_formulario', ?, ?, ?)""",
            (processo_id, usuario_id, detalhes, agora),
        )
        conn.commit()
    finally:
        conn.close()


def registrar_submit_audit(
    processo_id: int, ip: str, preenchido_por: str, user_agent: str
):
    """Registra a submissao do formulario no historico (sem auth).

    Como nao ha mais usuario vinculado, registra IP + nome declarado +
    user-agent como rastreabilidade minima.
    """
    conn = get_db()
    try:
        agora = _agora()
        detalhes = (
            f"IP={ip or '?'} | "
            f"Preenchido por: {preenchido_por or '?'} | "
            f"UA={(user_agent or '?')[:200]}"
        )
        conn.execute(
            """INSERT INTO historico_processos
               (processo_id, acao, usuario_id, detalhes, criado_em)
               VALUES (?, 'submit_audit', NULL, ?, ?)""",
            (processo_id, detalhes, agora),
        )
        conn.commit()
    finally:
        conn.close()


def upsert_rascunho(token: str, processo_id: int, dados: dict) -> str:
    """Upsert do rascunho. Retorna atualizado_em."""
    conn = get_db()
    try:
        agora = _agora()
        dados_json = json.dumps(dados, ensure_ascii=False)
        conn.execute(
            """INSERT INTO form_rascunhos (token, processo_id, dados, atualizado_em)
               VALUES (?, ?, ?, ?)
               ON CONFLICT(token) DO UPDATE SET
                   dados = excluded.dados,
                   atualizado_em = excluded.atualizado_em""",
            (token, processo_id, dados_json, agora),
        )
        conn.commit()
        return agora
    finally:
        conn.close()


def obter_rascunho(token: str) -> dict | None:
    """Retorna {dados, atualizado_em} ou None se nao houver rascunho."""
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT dados, atualizado_em FROM form_rascunhos WHERE token = ?",
            (token,),
        ).fetchone()
        if not row:
            return None
        try:
            dados = json.loads(row["dados"])
        except (json.JSONDecodeError, TypeError):
            dados = {}
        return {"dados": dados, "atualizado_em": row["atualizado_em"]}
    finally:
        conn.close()


def obter_rascunho_por_processo(processo_id: int) -> dict | None:
    """Retorna o rascunho mais recente para um processo (visao do admin)."""
    conn = get_db()
    try:
        row = conn.execute(
            """SELECT dados, atualizado_em, token
               FROM form_rascunhos
               WHERE processo_id = ?
               ORDER BY atualizado_em DESC
               LIMIT 1""",
            (processo_id,),
        ).fetchone()
        if not row:
            return None
        try:
            dados = json.loads(row["dados"])
        except (json.JSONDecodeError, TypeError):
            dados = {}
        return {
            "dados": dados,
            "atualizado_em": row["atualizado_em"],
            "token": row["token"],
        }
    finally:
        conn.close()


def revogar_vinculo_token(token: str, admin_id: int) -> bool:
    """Reseta o vinculo do token para permitir novo claim. Apaga o rascunho."""
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT processo_id, usuario_vinculado_id FROM form_tokens WHERE token = ?",
            (token,),
        ).fetchone()
        if not row:
            return False
        agora = _agora()
        conn.execute(
            "UPDATE form_tokens SET usuario_vinculado_id = NULL WHERE token = ?",
            (token,),
        )
        conn.execute("DELETE FROM form_rascunhos WHERE token = ?", (token,))
        conn.execute(
            """INSERT INTO historico_processos
               (processo_id, acao, usuario_id, detalhes, criado_em)
               VALUES (?, 'claim_revogado', ?,
                       'Vinculo do formulario revogado pelo admin', ?)""",
            (row["processo_id"], admin_id, agora),
        )
        conn.commit()
        return True
    finally:
        conn.close()


def submeter_formulario_final(
    token: str, dados: dict, preenchido_por: str, data_revisao: str | None = None
) -> int:
    """Submissao final: copia rascunho -> processos.dados, marca token usado,
    deleta rascunho. Retorna processo_id. Transacional."""
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT processo_id FROM form_tokens WHERE token = ?", (token,)
        ).fetchone()
        if not row:
            raise ValueError("Token nao encontrado")
        processo_id = row["processo_id"]
        agora = _agora()
        if not data_revisao:
            proc = conn.execute(
                "SELECT data_revisao FROM processos WHERE id = ?", (processo_id,)
            ).fetchone()
            data_revisao = (
                proc["data_revisao"]
                if proc and proc["data_revisao"]
                else (datetime.now() + timedelta(days=365)).strftime("%Y-%m-%d")
            )
        conn.execute(
            """UPDATE processos
               SET dados = ?, preenchido_por = ?, status = 'pendente',
                   atualizado_em = ?, data_revisao = ?
               WHERE id = ?""",
            (
                json.dumps(dados, ensure_ascii=False),
                preenchido_por,
                agora,
                data_revisao,
                processo_id,
            ),
        )
        conn.execute(
            "UPDATE form_tokens SET usado = 1, usado_em = ? WHERE token = ?",
            (agora, token),
        )
        conn.execute("DELETE FROM form_rascunhos WHERE token = ?", (token,))
        conn.execute(
            """INSERT INTO historico_processos
               (processo_id, acao, detalhes, criado_em)
               VALUES (?, 'preenchido', ?, ?)""",
            (processo_id, f"Formulario preenchido por {preenchido_por}", agora),
        )
        conn.commit()
        return processo_id
    finally:
        conn.close()


# ═══════════════════════════════════════════════════════════════════════════════
# Solicitacoes
# ═══════════════════════════════════════════════════════════════════════════════

def criar_solicitacao(nome_processo: str, departamento_id: int, criado_por_id: int, data_revisao: str = None) -> tuple:
    conn = get_db()
    try:
        agora = _agora()
        codigo = _gerar_codigo(conn, departamento_id)
        cursor = conn.execute(
            """INSERT INTO processos
               (nome, codigo, departamento_id, status, criado_por, criado_em, atualizado_em, data_revisao)
               VALUES (?, ?, ?, 'rascunho', ?, ?, ?, ?)""",
            (nome_processo, codigo, departamento_id, criado_por_id, agora, agora, data_revisao),
        )
        processo_id = cursor.lastrowid
        conn.execute(
            """INSERT INTO historico_processos
               (processo_id, acao, usuario_id, detalhes, criado_em)
               VALUES (?, 'solicitacao_criada', ?, 'Solicitacao de novo processo criada', ?)""",
            (processo_id, criado_por_id, agora),
        )
        token = uuid4().hex
        expira_em = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%S")
        conn.execute(
            """INSERT INTO form_tokens
               (token, processo_id, tipo, criado_por, expira_em, criado_em)
               VALUES (?, ?, 'novo', ?, ?, ?)""",
            (token, processo_id, criado_por_id, expira_em, agora),
        )
        conn.commit()
        return processo_id, token
    finally:
        conn.close()


def editar_dados_processo(
    processo_id: int,
    dados: dict,
    admin_id: int,
    data_revisao: str | None = None,
):
    """Edita os dados JSON de um processo existente (admin).

    Nao muda o status nem o preenchedor original. Registra no historico.
    """
    conn = get_db()
    try:
        agora = _agora()
        campos = ["dados = ?", "atualizado_em = ?"]
        valores: list = [json.dumps(dados, ensure_ascii=False), agora]
        if data_revisao:
            campos.append("data_revisao = ?")
            valores.append(data_revisao)
        valores.append(processo_id)
        conn.execute(
            f"UPDATE processos SET {', '.join(campos)} WHERE id = ?",
            valores,
        )
        conn.execute(
            """INSERT INTO historico_processos
               (processo_id, acao, usuario_id, dados_snapshot, detalhes, criado_em)
               VALUES (?, 'editado_admin', ?, ?, 'Conteudo editado pelo administrador', ?)""",
            (processo_id, admin_id, json.dumps(dados, ensure_ascii=False), agora),
        )
        conn.commit()
    finally:
        conn.close()


def preencher_processo(processo_id: int, dados: dict, preenchido_por: str, data_revisao: str = None):
    conn = get_db()
    try:
        agora = _agora()
        # Se preenchedor nao definiu data, usa a existente ou padrao 1 ano
        if not data_revisao:
            proc = conn.execute("SELECT data_revisao FROM processos WHERE id = ?", (processo_id,)).fetchone()
            data_revisao = proc["data_revisao"] if proc and proc["data_revisao"] else (datetime.now() + timedelta(days=365)).strftime("%Y-%m-%d")
        conn.execute(
            """UPDATE processos
               SET dados = ?, preenchido_por = ?, status = 'pendente',
                   atualizado_em = ?, data_revisao = ?
               WHERE id = ?""",
            (json.dumps(dados, ensure_ascii=False), preenchido_por, agora, data_revisao, processo_id),
        )
        conn.execute(
            """INSERT INTO historico_processos
               (processo_id, acao, detalhes, criado_em)
               VALUES (?, 'preenchido', ?, ?)""",
            (processo_id, f"Formulario preenchido por {preenchido_por}", agora),
        )
        conn.commit()
    finally:
        conn.close()


# ═══════════════════════════════════════════════════════════════════════════════
# Calendario de Revisoes
# ═══════════════════════════════════════════════════════════════════════════════

def criar_revisao_calendario(processo_id: int, data_revisao: str):
    conn = get_db()
    try:
        agora = _agora()
        conn.execute(
            """INSERT INTO revisao_calendario
               (processo_id, data_revisao, criado_em) VALUES (?, ?, ?)""",
            (processo_id, data_revisao, agora),
        )
        conn.commit()
    finally:
        conn.close()


def listar_revisoes_calendario(mes: int = None, ano: int = None) -> list:
    """Retorna eventos de calendario unificando duas fontes:

    1. Entradas manuais da tabela `revisao_calendario`
    2. Coluna `processos.data_revisao` para todos os processos nao-rascunho/obsoleto
    """
    conn = get_db()
    try:
        results: list[dict] = []

        # Fonte 1: revisao_calendario (manual)
        sql_rc = """
            SELECT rc.id AS rc_id, rc.processo_id, rc.data_revisao, rc.completado,
                   p.nome, p.codigo AS processo_codigo,
                   p.status,
                   d.nome AS departamento_nome, d.sigla AS departamento_sigla,
                   'revisao_manual' AS tipo_evento
            FROM revisao_calendario rc
            LEFT JOIN processos p ON rc.processo_id = p.id
            LEFT JOIN departamentos d ON p.departamento_id = d.id
        """
        params_rc: list = []
        if mes is not None and ano is not None:
            sql_rc += (
                " WHERE cast(strftime('%m', rc.data_revisao) as integer) = ?"
                " AND cast(strftime('%Y', rc.data_revisao) as integer) = ?"
            )
            params_rc = [mes, ano]
        elif ano is not None:
            sql_rc += " WHERE cast(strftime('%Y', rc.data_revisao) as integer) = ?"
            params_rc = [ano]

        rows_rc = conn.execute(sql_rc, params_rc).fetchall()
        for r in rows_rc:
            d = dict(r)
            # Normaliza id para o frontend (rc tem prefixo)
            d["id"] = f"rc-{d['rc_id']}"
            results.append(d)

        # Fonte 2: processos com data_revisao (status nao-rascunho/obsoleto)
        sql_p = """
            SELECT p.id AS processo_id, p.id, p.nome, p.codigo AS processo_codigo,
                   p.data_revisao, p.status, 0 AS completado,
                   d.nome AS departamento_nome, d.sigla AS departamento_sigla,
                   'revisao_processo' AS tipo_evento
            FROM processos p
            LEFT JOIN departamentos d ON p.departamento_id = d.id
            WHERE p.status IN ('pendente', 'revisao', 'aprovado')
              AND p.data_revisao IS NOT NULL
              AND p.data_revisao != ''
        """
        params_p: list = []
        if mes is not None and ano is not None:
            sql_p += (
                " AND cast(strftime('%m', p.data_revisao) as integer) = ?"
                " AND cast(strftime('%Y', p.data_revisao) as integer) = ?"
            )
            params_p = [mes, ano]
        elif ano is not None:
            sql_p += " AND cast(strftime('%Y', p.data_revisao) as integer) = ?"
            params_p = [ano]

        rows_p = conn.execute(sql_p, params_p).fetchall()
        for r in rows_p:
            d = dict(r)
            d["id"] = f"p-{d['processo_id']}"
            results.append(d)

        # Ordenar por data
        results.sort(key=lambda x: x.get("data_revisao") or "")
        return results
    finally:
        conn.close()


def revisoes_em_dias(dias: int) -> list:
    """Retorna processos com data_revisao dentro dos proximos N dias.

    Inclui processos com status pendente/revisao/aprovado (exclui rascunho e obsoleto).
    """
    conn = get_db()
    try:
        hoje = datetime.now().strftime("%Y-%m-%d")
        limite = (datetime.now() + timedelta(days=dias)).strftime("%Y-%m-%d")
        rows = conn.execute(
            """SELECT DISTINCT p.*, d.nome AS departamento_nome,
                      d.sigla AS departamento_sigla
               FROM processos p
               LEFT JOIN departamentos d ON p.departamento_id = d.id
               LEFT JOIN revisao_calendario rc ON rc.processo_id = p.id
               WHERE p.status IN ('pendente', 'revisao', 'aprovado')
                 AND (
                     (p.data_revisao IS NOT NULL AND p.data_revisao != ''
                      AND p.data_revisao >= ? AND p.data_revisao <= ?)
                     OR (rc.data_revisao >= ? AND rc.data_revisao <= ?
                         AND rc.completado = 0)
                 )
               ORDER BY p.data_revisao ASC""",
            (hoje, limite, hoje, limite),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


# ═══════════════════════════════════════════════════════════════════════════════
# Notificacoes
# ═══════════════════════════════════════════════════════════════════════════════

def listar_notificacoes_pendentes() -> list:
    conn = get_db()
    try:
        rows = conn.execute(
            """SELECT n.*, p.nome AS processo_nome, p.codigo AS processo_codigo
               FROM notificacoes n
               LEFT JOIN processos p ON n.processo_id = p.id
               WHERE n.enviado = 0
               ORDER BY n.criado_em DESC"""
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

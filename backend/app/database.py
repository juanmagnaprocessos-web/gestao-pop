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
    """)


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
            "SELECT id, nome, email, senha_hash, perfil FROM usuarios "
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
    conn = get_db()
    try:
        limite = (datetime.now() + timedelta(days=dias)).strftime("%Y-%m-%d")
        rows = conn.execute(
            """SELECT p.*,
                      d.nome AS departamento_nome,
                      d.sigla AS departamento_sigla
               FROM processos p
               LEFT JOIN departamentos d ON p.departamento_id = d.id
               WHERE p.status = 'aprovado' AND p.data_revisao <= ?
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
                      d.nome AS departamento_nome
               FROM form_tokens ft
               LEFT JOIN processos p ON ft.processo_id = p.id
               LEFT JOIN usuarios u ON ft.criado_por = u.id
               LEFT JOIN departamentos d ON p.departamento_id = d.id
               ORDER BY ft.criado_em DESC"""
        ).fetchall()
        return [dict(r) for r in rows]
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
    conn = get_db()
    try:
        base_sql = """
            SELECT rc.*, p.nome AS processo_nome, p.codigo AS processo_codigo,
                   d.nome AS departamento_nome
            FROM revisao_calendario rc
            LEFT JOIN processos p ON rc.processo_id = p.id
            LEFT JOIN departamentos d ON p.departamento_id = d.id
        """
        params = []
        if mes is not None and ano is not None:
            base_sql += (
                " WHERE cast(strftime('%m', rc.data_revisao) as integer) = ?"
                " AND cast(strftime('%Y', rc.data_revisao) as integer) = ?"
            )
            params = [mes, ano]
        elif ano is not None:
            base_sql += " WHERE cast(strftime('%Y', rc.data_revisao) as integer) = ?"
            params = [ano]
        base_sql += " ORDER BY rc.data_revisao ASC"
        rows = conn.execute(base_sql, params).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def revisoes_em_dias(dias: int) -> list:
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
               WHERE p.status = 'aprovado'
                 AND (
                     (p.data_revisao >= ? AND p.data_revisao <= ?)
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

"""Router do formulario publico — acesso aberto via token (sem auth).

Qualquer pessoa que tenha o link do formulario pode preencher. O nome do
preenchedor e' coletado dentro do form (campo `preenchido_por`) e fica
registrado no historico para auditoria minima.
"""

from pathlib import Path
from fastapi import APIRouter, HTTPException, UploadFile, File, Form, Depends, Request
from app.models import (
    PreencherFormularioRequest,
    SalvarRascunhoRequest,
    StatusFormularioResponse,
)
from app.database import (
    obter_status_token,
    obter_rascunho,
    upsert_rascunho,
    submeter_formulario_final,
    obter_processo,
    registrar_submit_audit,
)
from app.dependencies import valid_token
from app.config import UPLOADS_DIR

router = APIRouter()


@router.get("/{token}/status", response_model=StatusFormularioResponse)
def status_formulario(token: str):
    """Estado do token (publico, sem auth)."""
    return obter_status_token(token)


@router.get("/{token}")
def obter_formulario(ctx: dict = Depends(valid_token)):
    """Retorna dados do processo + rascunho em andamento (publico, sem auth).

    Qualquer pessoa que tenha o link consegue acessar.
    """
    token_row = ctx["token_row"]
    processo = obter_processo(token_row["processo_id"])
    if not processo:
        raise HTTPException(status_code=404, detail="Processo nao encontrado")

    rascunho = obter_rascunho(token_row["token"])

    return {
        "token": token_row["token"],
        "tipo": token_row["tipo"],
        "processo": {
            "id": processo["id"],
            "nome": processo["nome"],
            "codigo": processo["codigo"],
            "status": processo["status"],
            "dados": processo.get("dados"),
            "comentarios": processo.get("comentarios"),
            "departamento_nome": processo.get("departamento_nome"),
            "departamento_sigla": processo.get("departamento_sigla"),
        },
        "rascunho": rascunho,
    }


@router.patch("/{token}/rascunho")
def salvar_rascunho(
    req: SalvarRascunhoRequest,
    ctx: dict = Depends(valid_token),
):
    """Autosave do formulario (publico, sem auth)."""
    token_row = ctx["token_row"]
    atualizado_em = upsert_rascunho(
        token_row["token"], token_row["processo_id"], req.dados
    )
    return {"atualizado_em": atualizado_em}


@router.post("/{token}")
def submeter_formulario(
    req: PreencherFormularioRequest,
    request: Request,
    ctx: dict = Depends(valid_token),
):
    """Submissao final (publico, sem auth).

    Registra IP + nome do preenchedor + user-agent no historico para
    auditoria minima — unica forma de saber quem preencheu, ja que nao
    ha mais usuario autenticado.
    """
    token_row = ctx["token_row"]
    processo_id = submeter_formulario_final(
        token_row["token"], req.dados, req.preenchido_por, req.data_revisao
    )
    # Audit minimo: IP + nome declarado + user-agent
    ip = request.client.host if request.client else None
    ua = request.headers.get("user-agent", "")
    registrar_submit_audit(processo_id, ip, req.preenchido_por, ua)
    return {
        "mensagem": "Formulario enviado com sucesso",
        "processo_id": processo_id,
    }


@router.post("/{token}/upload")
async def upload_imagem(
    step_number: int = Form(...),
    file: UploadFile = File(...),
    ctx: dict = Depends(valid_token),
):
    """Upload de imagem de etapa (publico, sem auth)."""
    token_row = ctx["token_row"]
    processo_id = token_row["processo_id"]
    ext = Path(file.filename).suffix if file.filename else ".png"
    upload_dir = UPLOADS_DIR / str(processo_id)
    upload_dir.mkdir(parents=True, exist_ok=True)

    import time
    filename = f"step-{step_number}-{int(time.time())}{ext}"
    file_path = upload_dir / filename

    with open(file_path, "wb") as f:
        content = await file.read()
        f.write(content)

    url = f"/uploads/{processo_id}/{filename}"
    return {"url": url}


# ═══════════════════════════════════════════════════════════════
# Endpoints DEPRECATED (mantidos retornando erro) — fluxo antigo
# de claim/login. Mantemos para nao quebrar caches do frontend
# durante o deploy. Podem ser removidos depois.
# ═══════════════════════════════════════════════════════════════

@router.post("/{token}/claim")
def claim_formulario_deprecated(token: str):
    """Endpoint legado — formulario nao exige mais login.

    Para retrocompat com clientes antigos que ainda chamem este endpoint,
    retorna 410 Gone com mensagem clara.
    """
    raise HTTPException(
        status_code=410,
        detail="Endpoint descontinuado — formulario publico nao exige mais cadastro",
    )

"""Router de processos."""

from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional
from app.models import AtualizarStatusRequest
from app.database import (
    listar_processos,
    obter_processo,
    atualizar_status,
    obter_historico,
    processos_vencendo,
    contar_por_status,
    criar_token,
)
from app.dependencies import get_current_user, require_validador

router = APIRouter()


@router.get("")
def listar(status: Optional[str] = Query(None), user: dict = Depends(get_current_user)):
    return listar_processos(status)


@router.get("/contagem")
def contagem(user: dict = Depends(get_current_user)):
    return contar_por_status()


@router.get("/vencendo")
def vencendo(dias: int = Query(30), user: dict = Depends(get_current_user)):
    return processos_vencendo(dias)


@router.get("/{processo_id}")
def obter(processo_id: int, user: dict = Depends(get_current_user)):
    proc = obter_processo(processo_id)
    if not proc:
        raise HTTPException(status_code=404, detail="Processo nao encontrado")
    return proc


@router.patch("/{processo_id}/status")
def atualizar(
    processo_id: int,
    req: AtualizarStatusRequest,
    user: dict = Depends(require_validador),
):
    proc = obter_processo(processo_id)
    if not proc:
        raise HTTPException(status_code=404, detail="Processo nao encontrado")
    atualizar_status(processo_id, req.status, user["id"], req.comentarios)

    # Se revisao, gerar novo token automaticamente
    if req.status == "revisao":
        token = criar_token(processo_id, "revisao", user["id"])
        return {
            "mensagem": f"Status atualizado para {req.status}",
            "token": token,
        }

    return {"mensagem": f"Status atualizado para {req.status}"}


@router.get("/{processo_id}/historico")
def historico(processo_id: int, user: dict = Depends(get_current_user)):
    return obter_historico(processo_id)

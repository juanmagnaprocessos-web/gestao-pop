"""Router de processos."""

from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional
from app.models import AtualizarStatusRequest, EditarDadosProcessoRequest
from app.database import (
    listar_processos,
    obter_processo,
    atualizar_status,
    obter_historico,
    processos_vencendo,
    contar_por_status,
    criar_token,
    obter_rascunho_por_processo,
    editar_dados_processo,
)
from app.dependencies import (
    get_current_user,
    require_admin,
    require_validador,
    require_interno,
    eh_visualizador_externo,
)

router = APIRouter()


@router.get("")
def listar(status: Optional[str] = Query(None), user: dict = Depends(get_current_user)):
    # Visualizador externo (criado via link) so ve processos aprovados.
    if eh_visualizador_externo(user):
        return listar_processos("aprovado")
    return listar_processos(status)


@router.get("/contagem")
def contagem(user: dict = Depends(require_interno)):
    return contar_por_status()


@router.get("/vencendo")
def vencendo(dias: int = Query(30), user: dict = Depends(require_interno)):
    return processos_vencendo(dias)


@router.get("/{processo_id}")
def obter(processo_id: int, user: dict = Depends(get_current_user)):
    proc = obter_processo(processo_id)
    if not proc:
        raise HTTPException(status_code=404, detail="Processo nao encontrado")
    # Visualizador externo: so acessa se o processo estiver aprovado.
    if eh_visualizador_externo(user) and proc.get("status") != "aprovado":
        raise HTTPException(status_code=403, detail="Acesso restrito")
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
def historico(processo_id: int, user: dict = Depends(require_interno)):
    return obter_historico(processo_id)


@router.patch("/{processo_id}/dados")
def editar_dados(
    processo_id: int,
    req: EditarDadosProcessoRequest,
    user: dict = Depends(require_admin),
):
    """Admin edita os dados JSON de um processo ja existente.

    Nao altera o status nem o preenchedor original.
    """
    proc = obter_processo(processo_id)
    if not proc:
        raise HTTPException(status_code=404, detail="Processo nao encontrado")
    editar_dados_processo(processo_id, req.dados, user["id"], req.data_revisao)
    return {"mensagem": "Dados atualizados com sucesso", "processo_id": processo_id}


@router.get("/{processo_id}/rascunho")
def rascunho(processo_id: int, user: dict = Depends(require_validador)):
    """Visualiza o rascunho em andamento de um processo (admin/validador)."""
    proc = obter_processo(processo_id)
    if not proc:
        raise HTTPException(status_code=404, detail="Processo nao encontrado")
    rascunho = obter_rascunho_por_processo(processo_id)
    if not rascunho:
        return {"rascunho": None, "processo_id": processo_id}
    return {
        "processo_id": processo_id,
        "processo_nome": proc["nome"],
        "rascunho": rascunho,
    }

"""Router de solicitacoes."""

from fastapi import APIRouter, Depends
from app.models import CriarSolicitacaoRequest
from app.database import criar_solicitacao, listar_tokens
from app.dependencies import require_admin

router = APIRouter()


@router.post("")
def criar(req: CriarSolicitacaoRequest, user: dict = Depends(require_admin)):
    processo_id, token = criar_solicitacao(
        req.nome_processo, req.departamento_id, user["id"], req.data_revisao
    )
    return {
        "processo_id": processo_id,
        "token": token,
        "mensagem": "Solicitacao criada com sucesso",
    }


@router.get("/tokens")
def tokens(user: dict = Depends(require_admin)):
    return listar_tokens()

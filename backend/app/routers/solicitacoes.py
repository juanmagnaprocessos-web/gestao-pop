"""Router de solicitacoes."""

from fastapi import APIRouter, Depends, HTTPException
from app.models import CriarSolicitacaoRequest
from app.database import criar_solicitacao, listar_tokens, revogar_vinculo_token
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


@router.post("/tokens/{token}/revogar-claim")
def revogar_claim(token: str, user: dict = Depends(require_admin)):
    """Reseta o vinculo do token (apaga rascunho) para permitir novo claim."""
    ok = revogar_vinculo_token(token, user["id"])
    if not ok:
        raise HTTPException(status_code=404, detail="Token nao encontrado")
    return {"mensagem": "Vinculo revogado. Token disponivel para novo claim."}

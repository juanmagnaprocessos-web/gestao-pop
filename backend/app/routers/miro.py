"""Router de integracao com Miro."""

import json
import logging
from fastapi import APIRouter, Depends, HTTPException

from app.database import obter_processo
from app.dependencies import get_current_user
from app.routers.documentos import _normalizar_dados

logger = logging.getLogger(__name__)

router = APIRouter()


def _get_miro_token() -> str:
    """Carrega token Miro em runtime para evitar cache de import."""
    from app.config import MIRO_ACCESS_TOKEN
    return MIRO_ACCESS_TOKEN


@router.post("/{processo_id}/create-board")
async def create_miro_board_endpoint(
    processo_id: int,
    user: dict = Depends(get_current_user),
) -> dict:
    """Cria um board no Miro com o fluxograma do processo."""
    miro_token = _get_miro_token()
    logger.info("Miro token check: len=%d, first10=%s", len(miro_token), miro_token[:10] if miro_token else "EMPTY")
    if not miro_token:
        raise HTTPException(
            status_code=503,
            detail="Miro nao configurado. Defina MIRO_ACCESS_TOKEN no ambiente.",
        )

    proc = obter_processo(processo_id)
    if not proc:
        raise HTTPException(status_code=404, detail="Processo nao encontrado")

    dados = json.loads(proc["dados"]) if proc.get("dados") else {}
    dados["nome_processo"] = proc["nome"]
    dados = _normalizar_dados(dados)

    board_name = f"POP - {proc['nome']}"

    from app.services.miro_service import create_miro_board

    try:
        result = await create_miro_board(
            token=miro_token,
            board_name=board_name,
            dados=dados,
        )
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Erro Miro: {e}")

    return result

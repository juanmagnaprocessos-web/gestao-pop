"""Router de integracao com Miro."""

import json
import logging
import httpx
from fastapi import APIRouter, Depends, HTTPException, Query

from app.database import (
    obter_processo,
    obter_miro_board,
    salvar_miro_board,
    limpar_miro_board,
)
from app.dependencies import require_interno
from app.routers.documentos import _normalizar_dados

logger = logging.getLogger(__name__)

router = APIRouter()


def _get_miro_token() -> str:
    """Carrega token Miro em runtime para evitar cache de import."""
    from app.config import MIRO_ACCESS_TOKEN
    return MIRO_ACCESS_TOKEN


async def _board_ainda_existe(token: str, board_id: str) -> bool:
    """Verifica se o board ainda existe no Miro (pode ter sido apagado manualmente)."""
    try:
        async with httpx.AsyncClient(timeout=10) as c:
            r = await c.get(
                f"https://api.miro.com/v2/boards/{board_id}",
                headers={"Authorization": f"Bearer {token}"},
            )
            return r.status_code == 200
    except Exception:
        return False


@router.post("/{processo_id}/create-board")
async def create_miro_board_endpoint(
    processo_id: int,
    force_new: bool = Query(False, description="Forca criacao de novo board mesmo se ja existir um vinculado"),
    user: dict = Depends(require_interno),
) -> dict:
    """Cria (ou reabre) um board no Miro com o fluxograma do processo.

    Se o processo ja tem um board vinculado, retorna a URL existente sem criar
    novo (a menos que `force_new=true` seja passado). Isso evita esbarrar no
    limite de boards do plano Miro Free.
    """
    miro_token = _get_miro_token()
    if not miro_token:
        raise HTTPException(
            status_code=503,
            detail="Miro nao configurado. Defina MIRO_ACCESS_TOKEN no .env do backend.",
        )

    proc = obter_processo(processo_id)
    if not proc:
        raise HTTPException(status_code=404, detail="Processo nao encontrado")

    # Reuso: se ja tem board vinculado e nao for force_new, valida e retorna
    if not force_new:
        existente = obter_miro_board(processo_id)
        if existente:
            if await _board_ainda_existe(miro_token, existente["board_id"]):
                logger.info("Reusando board Miro existente para processo %d: %s", processo_id, existente["board_id"])
                return {**existente, "reused": True}
            # Board foi apagado no Miro — limpa o vinculo e cria novo
            logger.info("Board %s nao existe mais no Miro, criando novo", existente["board_id"])
            limpar_miro_board(processo_id)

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
    except httpx.HTTPStatusError as e:
        # Tenta extrair mensagem amigavel do erro Miro
        try:
            err_body = e.response.json()
            err_msg = err_body.get("message", str(e))
        except Exception:
            err_msg = e.response.text if e.response else str(e)

        # Limite de boards do plano Free
        if "not allowed in this plan" in err_msg or "boards" in err_msg.lower() and "limit" in err_msg.lower():
            raise HTTPException(
                status_code=409,
                detail={
                    "code": "miro_board_limit",
                    "message": "Limite de boards do plano Miro Free atingido (3 boards). Apague boards antigos em https://miro.com ou aguarde — boards de POPs antigos sao reusados automaticamente nas proximas tentativas.",
                },
            )
        raise HTTPException(status_code=502, detail=f"Miro API: {err_msg}")
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Erro Miro: {e}")

    # Persiste vinculo pra reuso futuro
    salvar_miro_board(processo_id, result["board_id"], result["board_url"])
    return {**result, "reused": False}

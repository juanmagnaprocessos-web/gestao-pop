"""Router de notificacoes."""

from fastapi import APIRouter, Depends
from app.database import listar_notificacoes_pendentes
from app.dependencies import require_interno

router = APIRouter()


@router.get("")
def listar(user: dict = Depends(require_interno)):
    return listar_notificacoes_pendentes()

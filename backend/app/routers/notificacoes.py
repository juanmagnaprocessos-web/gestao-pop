"""Router de notificacoes."""

from fastapi import APIRouter, Depends
from app.database import listar_notificacoes_pendentes
from app.dependencies import get_current_user

router = APIRouter()


@router.get("")
def listar(user: dict = Depends(get_current_user)):
    return listar_notificacoes_pendentes()

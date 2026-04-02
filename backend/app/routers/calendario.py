"""Router de calendario de revisoes."""

from fastapi import APIRouter, Depends, Query
from typing import Optional
from app.database import listar_revisoes_calendario, revisoes_em_dias
from app.dependencies import get_current_user

router = APIRouter()


@router.get("/revisoes")
def revisoes(
    mes: Optional[int] = Query(None),
    ano: Optional[int] = Query(None),
    user: dict = Depends(get_current_user),
):
    return listar_revisoes_calendario(mes, ano)


@router.get("/proximas")
def proximas(dias: int = Query(30), user: dict = Depends(get_current_user)):
    return revisoes_em_dias(dias)

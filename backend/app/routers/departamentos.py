"""Router de departamentos."""

from fastapi import APIRouter, Depends
from app.database import listar_departamentos, obter_departamento
from app.dependencies import get_current_user

router = APIRouter()


@router.get("")
def listar(user: dict = Depends(get_current_user)):
    return listar_departamentos()


@router.get("/{departamento_id}")
def obter(departamento_id: int, user: dict = Depends(get_current_user)):
    dep = obter_departamento(departamento_id)
    if not dep:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Departamento nao encontrado")
    return dep

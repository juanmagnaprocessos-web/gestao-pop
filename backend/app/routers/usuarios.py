"""Router de usuarios."""

from fastapi import APIRouter, Depends, HTTPException
from app.models import CriarUsuarioRequest
from app.database import listar_usuarios, criar_usuario
from app.dependencies import require_admin

router = APIRouter()


@router.get("")
def listar(user: dict = Depends(require_admin)):
    return listar_usuarios()


@router.post("")
def criar(req: CriarUsuarioRequest, user: dict = Depends(require_admin)):
    ok = criar_usuario(req.nome, req.email, req.senha, req.perfil)
    if not ok:
        raise HTTPException(status_code=409, detail="E-mail ja cadastrado")
    return {"mensagem": "Usuario criado com sucesso"}

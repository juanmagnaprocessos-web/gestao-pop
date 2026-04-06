"""Router de usuarios."""

from fastapi import APIRouter, Depends, HTTPException
from app.models import (
    CriarUsuarioRequest,
    AtualizarUsuarioRequest,
    RedefinirSenhaRequest,
)
from app.database import (
    listar_usuarios,
    obter_usuario,
    criar_usuario,
    atualizar_usuario,
    redefinir_senha_usuario,
)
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


@router.patch("/{usuario_id}")
def atualizar(
    usuario_id: int,
    req: AtualizarUsuarioRequest,
    user: dict = Depends(require_admin),
):
    """Atualiza nome, perfil e/ou status (ativo) de um usuario."""
    target = obter_usuario(usuario_id)
    if not target:
        raise HTTPException(status_code=404, detail="Usuario nao encontrado")
    # Protecao: nao permitir admin desativar a si mesmo (evita lock-out)
    if user["id"] == usuario_id and req.ativo is False:
        raise HTTPException(
            status_code=400,
            detail="Voce nao pode desativar sua propria conta",
        )
    # Protecao: nao permitir admin remover o proprio perfil de admin
    if user["id"] == usuario_id and req.perfil and req.perfil != "admin":
        raise HTTPException(
            status_code=400,
            detail="Voce nao pode remover seu proprio perfil de administrador",
        )
    try:
        atualizar_usuario(
            usuario_id, nome=req.nome, perfil=req.perfil, ativo=req.ativo
        )
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    return {"mensagem": "Usuario atualizado com sucesso"}


@router.patch("/{usuario_id}/senha")
def redefinir_senha(
    usuario_id: int,
    req: RedefinirSenhaRequest,
    user: dict = Depends(require_admin),
):
    """Redefine a senha de um usuario (admin-only). Util para reset."""
    target = obter_usuario(usuario_id)
    if not target:
        raise HTTPException(status_code=404, detail="Usuario nao encontrado")
    if not req.nova_senha or len(req.nova_senha) < 6:
        raise HTTPException(
            status_code=422,
            detail="Senha deve ter ao menos 6 caracteres",
        )
    redefinir_senha_usuario(usuario_id, req.nova_senha)
    return {"mensagem": "Senha redefinida com sucesso"}

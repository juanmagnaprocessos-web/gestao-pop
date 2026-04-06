"""Router de autenticacao."""

from fastapi import APIRouter, HTTPException, Depends, status
from app.models import LoginRequest, LoginResponse
from app.database import autenticar
from app.auth import criar_token_acesso
from app.dependencies import get_current_user

router = APIRouter()


@router.post("/login", response_model=LoginResponse)
def login(req: LoginRequest):
    user = autenticar(req.email, req.senha)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="E-mail ou senha invalidos",
        )
    token = criar_token_acesso({
        "sub": str(user["id"]),
        "email": user["email"],
        "nome": user["nome"],
        "perfil": user["perfil"],
        "origem": user.get("origem"),
    })
    return LoginResponse(access_token=token, user=user)


@router.get("/me")
def me(user: dict = Depends(get_current_user)):
    return user

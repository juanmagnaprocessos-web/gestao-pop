"""Dependencias FastAPI para autenticacao."""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.auth import decodificar_token

security = HTTPBearer()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> dict:
    token = credentials.credentials
    payload = decodificar_token(token)
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token invalido ou expirado",
        )
    return {
        "id": int(payload.get("sub", 0)),
        "email": payload.get("email"),
        "nome": payload.get("nome"),
        "perfil": payload.get("perfil"),
    }


def require_admin(user: dict = Depends(get_current_user)) -> dict:
    if user.get("perfil") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acesso restrito a administradores",
        )
    return user


def require_validador(user: dict = Depends(get_current_user)) -> dict:
    if user.get("perfil") not in ("admin", "validador"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acesso restrito a validadores",
        )
    return user

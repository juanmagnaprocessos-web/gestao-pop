"""Dependencias FastAPI para autenticacao."""

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.auth import decodificar_token
from app.database import obter_token_com_usuario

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
        "origem": payload.get("origem"),
    }


def eh_visualizador_externo(user: dict) -> bool:
    """Usuario criado via claim do formulario publico.

    Esses usuarios so devem ver processos aprovados e nada mais.
    """
    return (
        user.get("perfil") == "visualizador"
        and user.get("origem") == "formulario"
    )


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


def require_interno(user: dict = Depends(get_current_user)) -> dict:
    """Bloqueia usuarios criados via formulario publico.

    Usado em endpoints que visualizador externo nao deve acessar
    (historico, calendario, notificacoes, solicitacoes, usuarios, etc).
    """
    if eh_visualizador_externo(user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acesso restrito",
        )
    return user


def require_token_owner(
    token: str, user: dict = Depends(get_current_user)
) -> dict:
    """[DEPRECATED] Mantido para retrocompat. Use valid_token em vez disso.

    Garante que o usuario autenticado e o dono do token do formulario.
    Hoje o formulario publico nao exige mais auth — qualquer um com o
    link pode preencher.
    """
    row = obter_token_com_usuario(token)
    if not row:
        raise HTTPException(status_code=404, detail="Token nao encontrado")
    if row.get("usuario_vinculado_id") != user["id"]:
        raise HTTPException(
            status_code=403,
            detail="Voce nao tem acesso a este formulario",
        )
    if row.get("usado") == 1:
        raise HTTPException(status_code=400, detail="Formulario ja enviado")
    return {"user": user, "token_row": row}


def valid_token(token: str) -> dict:
    """Valida que um token de formulario existe, nao expirou e nao foi
    submetido ainda. NAO exige autenticacao — qualquer pessoa que tenha
    o link pode acessar/editar/submeter.

    Retorna {token_row} para uso pelo router.
    """
    from datetime import datetime as _dt
    row = obter_token_com_usuario(token)
    if not row:
        raise HTTPException(status_code=404, detail="Token nao encontrado")
    if row.get("usado") == 1:
        raise HTTPException(status_code=400, detail="Formulario ja enviado")
    expira_em = row.get("expira_em")
    if expira_em:
        try:
            exp = _dt.strptime(expira_em, "%Y-%m-%dT%H:%M:%S")
            if _dt.now() > exp:
                raise HTTPException(status_code=400, detail="Link expirado")
        except ValueError:
            pass
    return {"token_row": row}

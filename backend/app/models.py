"""Pydantic schemas para request/response."""

from pydantic import BaseModel, EmailStr
from typing import Optional


class LoginRequest(BaseModel):
    email: str
    senha: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict


class CriarUsuarioRequest(BaseModel):
    nome: str
    email: str
    senha: str
    perfil: str = "validador"


class CriarSolicitacaoRequest(BaseModel):
    nome_processo: str
    departamento_id: int
    data_revisao: Optional[str] = None


class AtualizarStatusRequest(BaseModel):
    status: str
    comentarios: Optional[str] = None


class PreencherFormularioRequest(BaseModel):
    preenchido_por: str
    dados: dict
    data_revisao: Optional[str] = None


class GerarDocumentoResponse(BaseModel):
    arquivo: str
    mensagem: str

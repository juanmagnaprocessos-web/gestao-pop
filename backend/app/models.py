"""Pydantic schemas para request/response."""

from pydantic import BaseModel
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


class AtualizarUsuarioRequest(BaseModel):
    nome: Optional[str] = None
    perfil: Optional[str] = None
    ativo: Optional[bool] = None


class RedefinirSenhaRequest(BaseModel):
    nova_senha: str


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


class ClaimFormularioRequest(BaseModel):
    nome: str
    email: str
    senha: str


class SalvarRascunhoRequest(BaseModel):
    dados: dict


class EditarDadosProcessoRequest(BaseModel):
    dados: dict
    data_revisao: Optional[str] = None


class StatusFormularioResponse(BaseModel):
    estado: str
    nome_processo: Optional[str] = None
    tem_acesso_criado: bool = False


class GerarDocumentoResponse(BaseModel):
    arquivo: str
    mensagem: str

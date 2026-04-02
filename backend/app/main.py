"""FastAPI - Gestao de POPs Magna Protecao Automotiva."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import CORS_ORIGINS, UPLOADS_DIR, SAIDA_DIR
from app.database import init_db
from app.routers import (
    auth,
    departamentos,
    processos,
    solicitacoes,
    formulario,
    documentos,
    calendario,
    usuarios,
    notificacoes,
    miro,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Gestao de POPs - Magna",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files
app.mount("/uploads", StaticFiles(directory=str(UPLOADS_DIR)), name="uploads")
app.mount("/saida", StaticFiles(directory=str(SAIDA_DIR)), name="saida")

# Routers
app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(departamentos.router, prefix="/api/departamentos", tags=["departamentos"])
app.include_router(usuarios.router, prefix="/api/usuarios", tags=["usuarios"])
app.include_router(processos.router, prefix="/api/processos", tags=["processos"])
app.include_router(solicitacoes.router, prefix="/api/solicitacoes", tags=["solicitacoes"])
app.include_router(formulario.router, prefix="/api/formulario", tags=["formulario"])
app.include_router(documentos.router, prefix="/api/documentos", tags=["documentos"])
app.include_router(calendario.router, prefix="/api/calendario", tags=["calendario"])
app.include_router(notificacoes.router, prefix="/api/notificacoes", tags=["notificacoes"])
app.include_router(miro.router, prefix="/api/miro", tags=["miro"])


@app.get("/api/health")
def health():
    return {"status": "ok"}

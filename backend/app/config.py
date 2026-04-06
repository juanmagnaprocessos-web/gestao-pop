"""Configurações do backend."""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")

BASE_DIR = Path(__file__).parent.parent

DB_PATH = Path(os.getenv("DB_PATH", str(BASE_DIR / "dados" / "gestao_pop.db")))
TEMPLATE_DIR = BASE_DIR / "templates"
SAIDA_DIR = BASE_DIR / "saida"
UPLOADS_DIR = BASE_DIR / "uploads"

SECRET_KEY = os.getenv("SECRET_KEY", "magna-pop-secret-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_HOURS = 24

CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:5176,http://localhost:3000").split(",")

# Miro API (token pessoal sem expiracao — criar em https://miro.com/app/settings/user-profile/apps)
MIRO_ACCESS_TOKEN = os.getenv("MIRO_ACCESS_TOKEN", "")

for d in [DB_PATH.parent, SAIDA_DIR, UPLOADS_DIR]:
    d.mkdir(parents=True, exist_ok=True)

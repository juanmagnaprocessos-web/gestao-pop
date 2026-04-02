"""Router do formulario publico."""

import shutil
from pathlib import Path
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from app.models import PreencherFormularioRequest
from app.database import validar_token, preencher_processo, marcar_token_usado
from app.config import UPLOADS_DIR

router = APIRouter()


@router.get("/{token}")
def obter_formulario(token: str):
    dados = validar_token(token)
    if not dados:
        raise HTTPException(status_code=404, detail="Token nao encontrado")
    return dados


@router.post("/{token}")
def submeter_formulario(token: str, req: PreencherFormularioRequest):
    dados_token = validar_token(token)
    if not dados_token:
        raise HTTPException(status_code=404, detail="Token nao encontrado")
    if dados_token.get("_status") != "valido":
        raise HTTPException(
            status_code=400,
            detail=f"Token {dados_token.get('_status', 'invalido')}",
        )

    processo_id = dados_token["processo_id"]
    preencher_processo(processo_id, req.dados, req.preenchido_por, req.data_revisao)
    marcar_token_usado(token)
    return {"mensagem": "Formulario enviado com sucesso", "processo_id": processo_id}


@router.post("/{token}/upload")
async def upload_imagem(
    token: str,
    step_number: int = Form(...),
    file: UploadFile = File(...),
):
    dados_token = validar_token(token)
    if not dados_token or dados_token.get("_status") != "valido":
        raise HTTPException(status_code=400, detail="Token invalido")

    processo_id = dados_token["processo_id"]
    ext = Path(file.filename).suffix if file.filename else ".png"
    upload_dir = UPLOADS_DIR / str(processo_id)
    upload_dir.mkdir(parents=True, exist_ok=True)

    import time
    filename = f"step-{step_number}-{int(time.time())}{ext}"
    file_path = upload_dir / filename

    with open(file_path, "wb") as f:
        content = await file.read()
        f.write(content)

    url = f"/uploads/{processo_id}/{filename}"
    return {"url": url}

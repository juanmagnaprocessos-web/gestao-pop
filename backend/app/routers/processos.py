"""Router de processos."""

import shutil
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Form
from typing import Optional
from app.models import AtualizarStatusRequest, EditarDadosProcessoRequest
from app.database import (
    listar_processos,
    obter_processo,
    atualizar_status,
    obter_historico,
    processos_vencendo,
    contar_por_status,
    criar_token,
    obter_rascunho_por_processo,
    editar_dados_processo,
    criar_solicitacao,
    listar_departamentos,
    salvar_arquivos_gerados,
)
from app.dependencies import (
    get_current_user,
    require_admin,
    require_validador,
    require_interno,
    eh_visualizador_externo,
)
from app.config import UPLOADS_DIR, SAIDA_DIR
from app.services.parse_pop_word import parse_pop_docx

router = APIRouter()


@router.get("")
def listar(status: Optional[str] = Query(None), user: dict = Depends(get_current_user)):
    # Visualizador externo (criado via link) so ve processos aprovados.
    if eh_visualizador_externo(user):
        return listar_processos("aprovado")
    return listar_processos(status)


@router.get("/contagem")
def contagem(user: dict = Depends(require_interno)):
    return contar_por_status()


@router.get("/vencendo")
def vencendo(dias: int = Query(30), user: dict = Depends(require_interno)):
    return processos_vencendo(dias)


@router.get("/{processo_id}")
def obter(processo_id: int, user: dict = Depends(get_current_user)):
    proc = obter_processo(processo_id)
    if not proc:
        raise HTTPException(status_code=404, detail="Processo nao encontrado")
    # Visualizador externo: so acessa se o processo estiver aprovado.
    if eh_visualizador_externo(user) and proc.get("status") != "aprovado":
        raise HTTPException(status_code=403, detail="Acesso restrito")
    return proc


@router.patch("/{processo_id}/status")
def atualizar(
    processo_id: int,
    req: AtualizarStatusRequest,
    user: dict = Depends(require_validador),
):
    proc = obter_processo(processo_id)
    if not proc:
        raise HTTPException(status_code=404, detail="Processo nao encontrado")
    atualizar_status(processo_id, req.status, user["id"], req.comentarios)

    # Se revisao, gerar novo token automaticamente
    if req.status == "revisao":
        token = criar_token(processo_id, "revisao", user["id"])
        return {
            "mensagem": f"Status atualizado para {req.status}",
            "token": token,
        }

    return {"mensagem": f"Status atualizado para {req.status}"}


@router.get("/{processo_id}/historico")
def historico(processo_id: int, user: dict = Depends(require_interno)):
    return obter_historico(processo_id)


@router.patch("/{processo_id}/dados")
def editar_dados(
    processo_id: int,
    req: EditarDadosProcessoRequest,
    user: dict = Depends(require_admin),
):
    """Admin edita os dados JSON de um processo ja existente.

    Nao altera o status nem o preenchedor original.
    """
    proc = obter_processo(processo_id)
    if not proc:
        raise HTTPException(status_code=404, detail="Processo nao encontrado")
    editar_dados_processo(processo_id, req.dados, user["id"], req.data_revisao)
    return {"mensagem": "Dados atualizados com sucesso", "processo_id": processo_id}


@router.post("/import-word")
async def importar_word(
    file: UploadFile = File(...),
    departamento_id: Optional[int] = Form(None),
    user: dict = Depends(require_admin),
):
    """Importa um POP a partir de um arquivo .docx.

    Cria um processo com status='pendente' e os dados extraidos pelo parser.
    Anexa o .docx original a coluna `arquivo_word` para download posterior.
    """
    # Validacao basica
    filename = file.filename or "upload.docx"
    if not filename.lower().endswith(".docx"):
        raise HTTPException(status_code=400, detail="Apenas arquivos .docx sao aceitos")

    # Salva temporariamente
    tmp_dir = UPLOADS_DIR / "_import_tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    tmp_id = uuid.uuid4().hex
    tmp_path = tmp_dir / f"{tmp_id}.docx"
    content = await file.read()
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Arquivo maior que 10MB")
    tmp_path.write_bytes(content)

    # Parse
    try:
        parsed = parse_pop_docx(tmp_path)
    except Exception as e:
        tmp_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=f"Falha ao ler o Word: {e}")

    # Resolve departamento
    dep_id = departamento_id
    if dep_id is None:
        sigla = parsed.get("departamento_sigla")
        if sigla:
            for d in listar_departamentos():
                if d["sigla"].upper() == sigla.upper():
                    dep_id = d["id"]
                    break
        # Tenta fuzzy via dados.setor
        if dep_id is None and parsed["dados"].get("setor"):
            setor_norm = parsed["dados"]["setor"].strip().lower()
            for d in listar_departamentos():
                if d["nome"].lower() == setor_norm:
                    dep_id = d["id"]
                    break

    if dep_id is None:
        # Mantem tmp pra retry com departamento manual
        tmp_path.unlink(missing_ok=True)
        return {
            "erro": "departamento_nao_identificado",
            "preview": {
                "nome": parsed["nome"],
                "campos_extraidos": parsed["campos_extraidos"],
                "warnings": parsed["warnings"],
                "formato": parsed["formato"],
            },
        }

    # data_revisao: extraido do Word ou padrao (hoje + 1 ano)
    from datetime import datetime, timedelta
    data_revisao = parsed.get("data_revisao")
    if not data_revisao:
        data_revisao = (datetime.now() + timedelta(days=365)).strftime("%Y-%m-%d")

    # Cria processo
    processo_id, _token = criar_solicitacao(
        nome_processo=parsed["nome"],
        departamento_id=dep_id,
        criado_por_id=user["id"],
        data_revisao=data_revisao,
    )

    # Preenche dados
    editar_dados_processo(processo_id, parsed["dados"], user["id"], data_revisao=data_revisao)

    # Move pra pendente
    atualizar_status(
        processo_id,
        "pendente",
        user["id"],
        comentarios=f"Importado de {filename}. Campos extraidos: {len(parsed['campos_extraidos'])}.",
    )

    # Move o .docx original pra saida e linka como arquivo_word
    proc = obter_processo(processo_id)
    codigo = proc["codigo"]
    SAIDA_DIR.mkdir(parents=True, exist_ok=True)
    arquivo_final = SAIDA_DIR / f"POP_{codigo}_origem.docx"
    shutil.move(str(tmp_path), str(arquivo_final))
    salvar_arquivos_gerados(processo_id, str(arquivo_final), proc.get("arquivo_fluxograma") or "")

    return {
        "processo_id": processo_id,
        "codigo": codigo,
        "nome": parsed["nome"],
        "departamento_id": dep_id,
        "data_revisao": data_revisao,
        "campos_extraidos": parsed["campos_extraidos"],
        "warnings": parsed["warnings"],
        "formato": parsed["formato"],
    }


@router.get("/{processo_id}/rascunho")
def rascunho(processo_id: int, user: dict = Depends(require_validador)):
    """Visualiza o rascunho em andamento de um processo (admin/validador)."""
    proc = obter_processo(processo_id)
    if not proc:
        raise HTTPException(status_code=404, detail="Processo nao encontrado")
    rascunho = obter_rascunho_por_processo(processo_id)
    if not rascunho:
        return {"rascunho": None, "processo_id": processo_id}
    return {
        "processo_id": processo_id,
        "processo_nome": proc["nome"],
        "rascunho": rascunho,
    }

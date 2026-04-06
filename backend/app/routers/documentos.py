"""Router de geracao de documentos."""

import json
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from pathlib import Path

from app.database import obter_processo, salvar_arquivos_gerados
from app.dependencies import get_current_user, eh_visualizador_externo
from app.config import SAIDA_DIR

router = APIRouter()


def _garantir_acesso(user: dict, proc: dict):
    """Visualizador externo so acessa documentos de processos aprovados."""
    if eh_visualizador_externo(user) and proc.get("status") != "aprovado":
        raise HTTPException(status_code=403, detail="Acesso restrito")


def _normalizar_dados(dados: dict) -> dict:
    """Normaliza etapas para garantir que os geradores recebam dados completos.

    1. Converte formato antigo 'decisao' (SIM/NAO) para 'ramificacao' (ramos nomeados).
    2. Limpa sub_etapas vazias em ramificacoes do formato novo.
    3. Garante que cada ramo tenha ao menos uma sub_etapa.
    """
    etapas = dados.get("etapas", [])
    etapas_normalizadas = []

    for etapa in etapas:
        tipo = etapa.get("tipo", "atividade").lower()

        # ── Formato antigo: decisao → ramificacao ──
        if tipo in ("decisao", "decisão"):
            ramo_sim_subs = etapa.get("sub_etapas_sim", [])
            ramo_nao_subs = etapa.get("sub_etapas_nao", [])

            ramo_sim_subs = [s for s in ramo_sim_subs if isinstance(s, dict) and s.get("titulo", "").strip()]
            ramo_nao_subs = [s for s in ramo_nao_subs if isinstance(s, dict) and s.get("titulo", "").strip()]

            if not ramo_sim_subs:
                label = etapa.get("caminho_sim", "Prosseguir")
                ramo_sim_subs = [{"titulo": label, "descricao": "", "ferramenta": ""}]
            if not ramo_nao_subs:
                label = etapa.get("caminho_nao", "Retornar")
                ramo_nao_subs = [{"titulo": label, "descricao": "", "ferramenta": ""}]

            nao_finaliza = etapa.get("nao_finaliza", True)

            etapas_normalizadas.append({
                "titulo": etapa.get("titulo", ""),
                "tipo": "ramificacao",
                "pergunta": etapa.get("pergunta", ""),
                "ramificacoes": [
                    {
                        "nome": "SIM",
                        "apos_ramo": "continua",
                        "sub_etapas": ramo_sim_subs,
                    },
                    {
                        "nome": "NAO",
                        "apos_ramo": "encerra" if nao_finaliza else "continua",
                        "sub_etapas": ramo_nao_subs,
                    },
                ],
            })
            continue

        # ── Formato novo: ramificacao — limpar sub_etapas vazias ──
        if tipo == "ramificacao" and etapa.get("ramificacoes"):
            ramos_limpos = []
            for ramo in etapa["ramificacoes"]:
                subs = ramo.get("sub_etapas", [])
                # Filtrar sub-etapas sem titulo
                subs_validas = [s for s in subs if isinstance(s, dict) and s.get("titulo", "").strip()]
                # Se nenhuma valida, criar placeholder com nome do ramo
                if not subs_validas:
                    subs_validas = [{"titulo": ramo.get("nome", "Passo"), "descricao": "", "ferramenta": ""}]
                ramos_limpos.append({**ramo, "sub_etapas": subs_validas})
            etapas_normalizadas.append({**etapa, "ramificacoes": ramos_limpos})
            continue

        # ── Atividade ou qualquer outro tipo: passa direto ──
        etapas_normalizadas.append(etapa)

    return {**dados, "etapas": etapas_normalizadas}


@router.post("/{processo_id}/word")
def gerar_word(processo_id: int, user: dict = Depends(get_current_user)):
    proc = obter_processo(processo_id)
    if not proc:
        raise HTTPException(status_code=404, detail="Processo nao encontrado")
    _garantir_acesso(user, proc)

    dados = json.loads(proc["dados"]) if proc.get("dados") else {}
    dados["nome_processo"] = proc["nome"]
    dados["codigo"] = proc["codigo"]
    dados["versao"] = str(proc.get("versao", 1)).zfill(2)
    dados["criado_por"] = proc.get("preenchido_por", "")
    dados["data_revisao"] = proc.get("data_revisao", "")
    dados = _normalizar_dados(dados)

    nome_arquivo = proc["nome"].replace(" ", "_").replace("/", "-")
    arquivo_saida = f"POP_{nome_arquivo}.docx"

    from app.services.gerar_pop import gerar_documento_word
    try:
        caminho = gerar_documento_word(dados, arquivo_saida)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao gerar Word: {e}")

    salvar_arquivos_gerados(processo_id, caminho, proc.get("arquivo_fluxograma", ""))
    return FileResponse(
        caminho,
        filename=arquivo_saida,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )


@router.post("/{processo_id}/fluxograma")
def gerar_fluxograma(processo_id: int, user: dict = Depends(get_current_user)):
    """Gera fluxograma Mermaid e retorna HTML interativo."""
    proc = obter_processo(processo_id)
    if not proc:
        raise HTTPException(status_code=404, detail="Processo nao encontrado")
    _garantir_acesso(user, proc)

    dados = json.loads(proc["dados"]) if proc.get("dados") else {}
    dados["nome_processo"] = proc["nome"]
    dados = _normalizar_dados(dados)

    from app.services.mermaid_generator import gerar_mermaid_syntax, gerar_mermaid_html
    mermaid_code = gerar_mermaid_syntax(dados)
    html = gerar_mermaid_html(mermaid_code)
    return {"html": html, "mermaid_code": mermaid_code}


@router.get("/{processo_id}/mermaid-html")
def mermaid_html(processo_id: int, user: dict = Depends(get_current_user)):
    proc = obter_processo(processo_id)
    if not proc:
        raise HTTPException(status_code=404, detail="Processo nao encontrado")
    _garantir_acesso(user, proc)

    dados = json.loads(proc["dados"]) if proc.get("dados") else {}
    dados["nome_processo"] = proc["nome"]
    dados = _normalizar_dados(dados)

    from app.services.mermaid_generator import gerar_mermaid_syntax, gerar_mermaid_html
    mermaid_code = gerar_mermaid_syntax(dados)
    html = gerar_mermaid_html(mermaid_code)
    return {"html": html, "mermaid_code": mermaid_code}


@router.get("/{processo_id}/download/{tipo}")
def download(processo_id: int, tipo: str, user: dict = Depends(get_current_user)):
    proc = obter_processo(processo_id)
    if not proc:
        raise HTTPException(status_code=404, detail="Processo nao encontrado")
    _garantir_acesso(user, proc)

    if tipo == "word":
        arquivo = proc.get("arquivo_word", "")
    else:
        raise HTTPException(status_code=400, detail="Tipo invalido (word)")

    if not arquivo or not Path(arquivo).exists():
        raise HTTPException(status_code=404, detail="Arquivo nao encontrado. Gere o documento primeiro.")

    return FileResponse(
        arquivo,
        filename=Path(arquivo).name,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )

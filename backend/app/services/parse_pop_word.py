"""Parser de POPs em formato .docx para o shape ProcessoDados.

Suporta dois formatos:
  A) Gerados pelo proprio sistema (template_pop.docx) — tabela de metadados
     no inicio + secoes nominadas ("Processo:", "Objetivo:", etc).
  B) Manuais/legados — header "POP - <Nome>" + linhas "Setor:", "Frequencia:"
     etc + secoes em caixa-alta delimitadas por linhas de hifens.

O parser e tolerante: campos nao encontrados retornam string vazia.
A funcao retorna warnings listando os campos que ficaram em branco.
"""

import re
from pathlib import Path
from docx import Document


# ═══════════════════════════════════════════════════════════════════════════
# Shape de ProcessoDados (espelhado de frontend/src/components/wizard/types.ts)
# ═══════════════════════════════════════════════════════════════════════════

CAMPOS_TEXTO = [
    "setor", "processoTipo",
    "preenchidoPor", "cargo", "tempoExecucao", "frequencia", "volumeMensal", "sucessividade",
    "objetivo", "gatilho", "resultadoFinal", "areasImpactadas", "participantes",
    "ferramentas",
    "responsavel", "substituto", "aprovador", "notificados",
    "errosComuns", "solucoes", "situacoesCriticas", "prazosLegais",
    "consequenciasNaoExecucao", "regrasNormas",
    "oQueMudaria", "automatizaveis", "informacoesValidar", "feedbackAdicional",
    "observacoes",
]


def _empty_dados() -> dict:
    d = {c: "" for c in CAMPOS_TEXTO}
    d["etapas"] = []
    return d


# ═══════════════════════════════════════════════════════════════════════════
# Helpers gerais
# ═══════════════════════════════════════════════════════════════════════════


def _normaliza(texto: str) -> str:
    """Remove acentos e baixa caixa para matching tolerante."""
    if not texto:
        return ""
    import unicodedata
    nfkd = unicodedata.normalize("NFKD", texto)
    sem_acento = "".join([c for c in nfkd if not unicodedata.combining(c)])
    return sem_acento.strip().lower()


def _extrair_sigla_do_arquivo(filename: str) -> str | None:
    """Tenta extrair sigla do departamento do nome do arquivo.

    Padroes aceitos: POP-BO-001, POP_BO_001, POP-POP-BO-001 (duplicado), etc.
    """
    if not filename:
        return None
    match = re.search(r"POP[-_](?:POP[-_])?([A-Z]{2,3})[-_]\d+", filename, re.IGNORECASE)
    if match:
        return match.group(1).upper()
    return None


def _detectar_formato(doc: Document) -> str:
    """Retorna 'A' (sistema) ou 'B' (manual)."""
    # Formato A: tem tabela de metadados E texto "PROCEDIMENTO OPERACIONAL"
    # em algum dos primeiros 15 paragrafos OU em alguma celula da tabela.
    if len(doc.tables) > 0 and len(doc.tables[0].rows) >= 4:
        primeiros_p = " ".join(p.text for p in doc.paragraphs[:15] if p.text)
        if "procedimento operacional" in _normaliza(primeiros_p):
            return "A"
        # Tambem checa cabecalho dentro da tabela
        try:
            tbl_txt = " ".join(
                cell.text
                for row in doc.tables[0].rows
                for cell in row.cells
            )
            if "procedimento operacional" in _normaliza(tbl_txt):
                return "A"
        except Exception:
            pass
    return "B"


# ═══════════════════════════════════════════════════════════════════════════
# Parser do Formato A — sistema (template_pop.docx)
# ═══════════════════════════════════════════════════════════════════════════

# Mapeamento rotulo (linha exata, normalizada sem ":") → campo de ProcessoDados.
# Cada rotulo captura o paragrafo nao-vazio imediatamente seguinte como valor.
ROTULOS_A = {
    "objetivo": "objetivo",
    "setor / departamento": "setor",
    "setor/departamento": "setor",
    "cargo": "cargo",
    "ha quanto tempo executa": "tempoExecucao",
    "sucessividade": "sucessividade",
    "gatilho (onde comeca)": "gatilho",
    "resultado final (onde termina)": "resultadoFinal",
    "areas/setores impactados": "areasImpactadas",
    "pessoas que participam": "participantes",
    "frequencia": "frequencia",
    "responsavel": "responsavel",
    "substituto": "substituto",
    "aprovador / validador": "aprovador",
    "aprovador": "aprovador",
    "notificados ao concluir": "notificados",
    "regras / normas / politicas": "regrasNormas",
    "ferramentas utilizadas": "ferramentas",  # multi-linha, ate proxima secao
    "volume mensal estimado": "volumeMensal",
    "prazos criticos": "prazosLegais",
    "impacto em caso de falha": "consequenciasNaoExecucao",
    "situacao (erros / falhas comuns)": "errosComuns",
    "tratativa (solucoes)": "solucoes",
    "situacoes criticas": "situacoesCriticas",
    "o que mudaria neste processo": "oQueMudaria",
    "etapas manuais que poderiam ser automatizadas": "automatizaveis",
    "informacoes que precisariam ser validadas": "informacoesValidar",
    "feedback adicional": "feedbackAdicional",
    "observacoes": "observacoes",
}

# Cabecalhos de secoes que devem ser ignorados (nao tem valor proprio)
SECOES_HEADER_A = {
    "identificacao do executante",
    "resultado esperado do processo",
    "aprovacao e controle",
    "indicadores e impacto",
    "excecoes e tratativas",
    "melhorias sugeridas",
    "passo a passo detalhado",
    "passo a passo",
    "procedimento operacional padrao",
}

# Campos que sao "multi-linha" (capturam todas as linhas ate proximo rotulo)
CAMPOS_MULTILINHA_A = {"ferramentas"}


def _parse_formato_a(doc: Document, dados: dict, warnings: list, campos_extraidos: list) -> tuple[str, str | None]:
    """Parser para POPs gerados pelo sistema (template_pop.docx).

    Estrategia: walk linear nos paragrafos com state machine.

    Retorna (nome, data_revisao) — data_revisao em formato YYYY-MM-DD ou None.
    """
    nome = ""
    data_revisao: str | None = None

    # 1. Nome do processo: paragrafo "Processo:  POP - <Nome>"
    for p in doc.paragraphs:
        txt = p.text.strip()
        if not txt:
            continue
        if txt.lower().startswith("processo:"):
            nome = txt.split(":", 1)[1].strip()
            if nome.lower().startswith("pop -"):
                nome = nome[5:].strip()
            elif nome.lower().startswith("pop-"):
                nome = nome[4:].strip()
            break

    # 1b. Tabela de metadados: extrai "Data de revisao: YYYY-MM-DD"
    if len(doc.tables) > 0:
        try:
            for row in doc.tables[0].rows:
                for cell in row.cells:
                    txt = cell.text.strip()
                    m = re.search(
                        r"data\s+de\s+revis[aã]o\s*:\s*(\d{4}-\d{2}-\d{2})",
                        txt,
                        re.IGNORECASE,
                    )
                    if m:
                        data_revisao = m.group(1)
                        break
                if data_revisao:
                    break
        except Exception:
            pass

    # 2. Lista de paragrafos limpos
    paragrafos = [p.text.strip() for p in doc.paragraphs]
    n = len(paragrafos)

    # 3. Walk linear
    i = 0
    em_passo_a_passo = False
    etapas_brutas: list[dict] = []
    etapa_atual: dict | None = None

    def _eh_rotulo(linha_norm: str) -> str | None:
        """Retorna o campo se a linha for um rotulo conhecido."""
        limpo = linha_norm.rstrip(":").strip()
        return ROTULOS_A.get(limpo)

    def _eh_secao_header(linha_norm: str) -> bool:
        limpo = linha_norm.rstrip(":").strip()
        return limpo in SECOES_HEADER_A

    while i < n:
        linha = paragrafos[i]
        if not linha:
            i += 1
            continue

        linha_norm = _normaliza(linha)
        limpo = linha_norm.rstrip(":").strip()

        # Detecta entrada/saida do bloco passo-a-passo
        if "passo a passo" in limpo:
            em_passo_a_passo = True
            i += 1
            continue

        # Indicadores marca SAIDA do passo-a-passo
        if em_passo_a_passo and limpo in (
            "indicadores e impacto",
            "excecoes e tratativas",
            "melhorias sugeridas",
        ):
            if etapa_atual:
                etapas_brutas.append(etapa_atual)
                etapa_atual = None
            em_passo_a_passo = False
            i += 1
            continue

        # Dentro do bloco passo-a-passo
        if em_passo_a_passo:
            # Sub-rotulos da etapa
            if limpo.startswith("ferramenta"):
                if etapa_atual is not None:
                    etapa_atual["ferramenta"] = linha.split(":", 1)[1].strip() if ":" in linha else ""
                i += 1
                continue
            if limpo.startswith("tempo medio") or limpo.startswith("tempo:"):
                if etapa_atual is not None:
                    etapa_atual["tempoMedio"] = linha.split(":", 1)[1].strip() if ":" in linha else ""
                i += 1
                continue
            # Linha "Etapa N - title" (formato alternativo)
            m_etapa = re.match(r"etapa\s+\d+\s*[-–:]\s*(.+)", limpo)
            if m_etapa:
                if etapa_atual:
                    etapas_brutas.append(etapa_atual)
                etapa_atual = {"titulo": m_etapa.group(1).strip().upper(), "descricao": "", "ferramenta": "", "tempoMedio": ""}
                i += 1
                continue
            # Heuristica: se nao tem etapa atual OU a etapa atual ja tem descricao,
            # essa linha eh um titulo de nova etapa.
            if etapa_atual is None or (etapa_atual.get("descricao") and (etapa_atual.get("ferramenta") or etapa_atual.get("tempoMedio"))):
                if etapa_atual:
                    etapas_brutas.append(etapa_atual)
                etapa_atual = {"titulo": linha, "descricao": "", "ferramenta": "", "tempoMedio": ""}
                i += 1
                continue
            # Caso contrario, eh a descricao da etapa atual
            if etapa_atual is not None:
                if etapa_atual["descricao"]:
                    etapa_atual["descricao"] += "\n" + linha
                else:
                    etapa_atual["descricao"] = linha
            i += 1
            continue

        # Fora do passo-a-passo: tenta casar rotulo
        if _eh_secao_header(linha_norm):
            i += 1
            continue

        campo = _eh_rotulo(linha_norm)
        if campo is not None:
            # Captura proxima(s) linha(s) ate proximo rotulo/secao
            j = i + 1
            valor_partes: list[str] = []
            while j < n:
                prox = paragrafos[j].strip()
                if not prox:
                    j += 1
                    continue
                prox_norm = _normaliza(prox)
                # Para se for outro rotulo ou cabecalho de secao
                if _eh_rotulo(prox_norm) is not None or _eh_secao_header(prox_norm):
                    break
                if "passo a passo" in prox_norm:
                    break
                valor_partes.append(prox)
                j += 1
                # Campos curtos: so pegam 1 linha
                if campo not in CAMPOS_MULTILINHA_A:
                    break
            if valor_partes and not dados[campo]:
                if campo == "ferramentas":
                    # Dedup + join: remove bullets "● x" duplicados
                    limpos: list[str] = []
                    seen = set()
                    for v in valor_partes:
                        v2 = v.lstrip("●•-* \t").strip()
                        chave = v2.lower()
                        if v2 and chave not in seen:
                            seen.add(chave)
                            limpos.append(v2)
                    dados[campo] = ", ".join(limpos)
                else:
                    dados[campo] = "\n".join(valor_partes).strip()
                campos_extraidos.append(campo)
            i = j
            continue

        i += 1

    # Salva ultima etapa
    if etapa_atual:
        etapas_brutas.append(etapa_atual)

    dados["etapas"] = [
        {**e, "tipo": "atividade"}
        for e in etapas_brutas
        if e.get("titulo")
        and not e["titulo"].lower().startswith("finalizado o processo")
    ]
    if dados["etapas"]:
        campos_extraidos.append("etapas")

    return nome, data_revisao


# ═══════════════════════════════════════════════════════════════════════════
# Parser do Formato B — manual/legado
# ═══════════════════════════════════════════════════════════════════════════

ROTULOS_B = {
    # rotulo (sem acento) → campo
    "setor": "setor",
    "responsavel": "responsavel",
    "frequencia": "frequencia",
    "volume mensal": "volumeMensal",
    "areas impactadas": "areasImpactadas",
    "cargo": "cargo",
    "ferramentas": "ferramentas",
    "substituto": "substituto",
    "aprovador": "aprovador",
}

# Secoes em caixa-alta delimitadas por linhas de hifens
SECOES_B = {
    "objetivo": "objetivo",
    "escopo e regras": "regrasNormas",
    "sistemas utilizados": "ferramentas",
    "passo a passo": None,  # tratado a parte
    "erros comuns": "errosComuns",
    "consequencias": "consequenciasNaoExecucao",
    "observacoes": "observacoes",
    "melhorias sugeridas": "oQueMudaria",
}


def _parse_formato_b(doc: Document, dados: dict, warnings: list, campos_extraidos: list) -> str:
    """Parser para POPs manuais/legados. Retorna o nome do processo."""
    paragrafos = [p.text.strip() for p in doc.paragraphs]
    nome = ""

    # 1. Nome: primeiro paragrafo (tipo "POP - <Nome>")
    for p in paragrafos[:5]:
        if p:
            nome = p
            if nome.lower().startswith("pop - "):
                nome = nome[6:].strip()
            elif nome.lower().startswith("pop-"):
                nome = nome[4:].strip()
            break

    # 2. Linhas "Rotulo: valor" no inicio do documento
    for i, linha in enumerate(paragrafos[:20]):
        if not linha or ":" not in linha:
            continue
        rot, _, val = linha.partition(":")
        rot_norm = _normaliza(rot)
        val = val.strip()
        if not val:
            continue
        if rot_norm in ROTULOS_B and not dados[ROTULOS_B[rot_norm]]:
            dados[ROTULOS_B[rot_norm]] = val
            campos_extraidos.append(ROTULOS_B[rot_norm])

    # 3. Identifica blocos de secoes (cabecalho em caixa-alta entre linhas de hifens)
    secao_atual: str | None = None
    buffer: list[str] = []
    etapas_brutas: list[dict] = []
    etapa_atual: dict | None = None

    def _flush_buffer():
        nonlocal buffer, secao_atual
        if not secao_atual or not buffer:
            buffer = []
            return
        campo = SECOES_B.get(secao_atual)
        if campo and not dados[campo]:
            dados[campo] = "\n".join(buffer).strip()
            campos_extraidos.append(campo)
        buffer = []

    for i, linha in enumerate(paragrafos):
        # Linha de hifens: marca proxima linha como cabecalho
        if linha and re.fullmatch(r"-{3,}", linha):
            _flush_buffer()
            # Proxima linha nao-vazia e o cabecalho
            j = i + 1
            while j < len(paragrafos) and not paragrafos[j]:
                j += 1
            if j < len(paragrafos):
                cab = _normaliza(paragrafos[j])
                if cab in SECOES_B:
                    secao_atual = cab
                    if cab == "passo a passo":
                        # entra modo etapas; o flush do passo-a-passo sera feito
                        # quando encontrar proxima linha de hifens
                        continue
            secao_atual = None
            continue

        # Cabecalho que nao foi precedido por hifens (raro)
        if _normaliza(linha) in SECOES_B and (not buffer):
            secao_atual = _normaliza(linha)
            continue

        if not secao_atual:
            continue

        # Pula a propria linha do cabecalho
        if _normaliza(linha) == secao_atual:
            continue

        # Tratamento especial: passo a passo
        if secao_atual == "passo a passo":
            linha_norm = _normaliza(linha)
            m_etapa = re.match(r"etapa\s+\d+\s*[-–]\s*(.+)", linha_norm)
            if m_etapa:
                if etapa_atual:
                    etapas_brutas.append(etapa_atual)
                m_orig = re.match(r"[Ee]tapa\s+\d+\s*[-–]\s*(.+)", linha)
                titulo = m_orig.group(1).strip() if m_orig else linha
                etapa_atual = {"titulo": titulo, "descricao": "", "ferramenta": "", "tempoMedio": ""}
                continue
            if linha_norm.startswith("descricao:") or linha_norm.startswith("descrição:"):
                if etapa_atual is not None:
                    etapa_atual["descricao"] = linha.split(":", 1)[1].strip()
                continue
            if linha_norm.startswith("sistema:") or linha_norm.startswith("ferramenta:"):
                if etapa_atual is not None:
                    etapa_atual["ferramenta"] = linha.split(":", 1)[1].strip()
                continue
            if linha_norm.startswith("tempo:"):
                if etapa_atual is not None:
                    etapa_atual["tempoMedio"] = linha.split(":", 1)[1].strip()
                continue
            # Linha solta dentro da etapa: anexa a descricao
            if etapa_atual is not None and linha:
                etapa_atual["descricao"] = (
                    (etapa_atual["descricao"] + " " + linha).strip()
                    if etapa_atual["descricao"]
                    else linha
                )
            continue

        # Outras secoes: acumula no buffer
        if linha:
            buffer.append(linha)

    # Flush final
    _flush_buffer()
    if etapa_atual:
        etapas_brutas.append(etapa_atual)

    # Sistemas utilizados: se foi capturado como secao, junta como ferramentas separadas por virgula
    if dados.get("ferramentas") and "\n" in dados["ferramentas"]:
        partes = [p.strip() for p in dados["ferramentas"].split("\n") if p.strip()]
        dados["ferramentas"] = ", ".join(partes)

    dados["etapas"] = [
        {**e, "tipo": "atividade"}
        for e in etapas_brutas
        if e.get("titulo")
    ]
    if dados["etapas"]:
        campos_extraidos.append("etapas")

    return nome


# ═══════════════════════════════════════════════════════════════════════════
# Entrada publica
# ═══════════════════════════════════════════════════════════════════════════


def parse_pop_docx(file_path: str | Path) -> dict:
    """Parseia um .docx de POP e retorna estrutura compativel com ProcessoDados.

    Returns:
        {
            "nome": str,                       # Nome extraido (pode ser vazio)
            "departamento_sigla": str | None,  # Sigla do departamento (BO, RH...)
            "dados": dict,                     # Shape de ProcessoDados
            "warnings": list[str],             # Campos em branco
            "campos_extraidos": list[str],     # Campos preenchidos
            "formato": str,                    # 'A' ou 'B'
        }
    """
    file_path = Path(file_path)
    doc = Document(str(file_path))

    dados = _empty_dados()
    warnings: list[str] = []
    campos_extraidos: list[str] = []

    formato = _detectar_formato(doc)
    data_revisao: str | None = None
    if formato == "A":
        nome, data_revisao = _parse_formato_a(doc, dados, warnings, campos_extraidos)
    else:
        nome = _parse_formato_b(doc, dados, warnings, campos_extraidos)

    # Lista campos em branco como warnings
    for campo in CAMPOS_TEXTO:
        if not dados[campo]:
            warnings.append(f"Campo nao encontrado: {campo}")
    if not dados["etapas"]:
        warnings.append("Nenhuma etapa identificada")

    # Tenta sigla do departamento
    sigla = _extrair_sigla_do_arquivo(file_path.name)

    return {
        "nome": nome or file_path.stem,
        "departamento_sigla": sigla,
        "data_revisao": data_revisao,
        "dados": dados,
        "warnings": warnings,
        "campos_extraidos": list(set(campos_extraidos)),
        "formato": formato,
    }

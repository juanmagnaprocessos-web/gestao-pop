"""
Gerador automatico de POP (Procedimento Operacional Padrao)
Magna Protecao Automotiva - Workshop 2026

Gera documentos Word a partir do template da empresa (template_pop.docx),
preservando estilos, logo e formatacao do modelo original.
"""

import json
import sys
from pathlib import Path
from datetime import datetime

from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

# Caminhos
BASE_DIR = Path(__file__).parent.parent.parent
TEMPLATE_DIR = BASE_DIR / "templates"
SAIDA_DIR = BASE_DIR / "saida"

SAIDA_DIR.mkdir(exist_ok=True)


def gerar_documento_word(dados: dict, arquivo_saida: str) -> str:
    """
    Gera o POP em Word a partir do template da empresa.
    Abre o template, limpa o conteudo existente, atualiza a tabela de
    metadados e reconstroi as secoes com os novos dados.

    Args:
        dados: Dicionario com os dados do processo (ver estrutura no modulo).
        arquivo_saida: Nome do arquivo de saida (ex: 'POP_Admissao.docx').

    Returns:
        Caminho completo do arquivo gerado.
    """
    template_path = TEMPLATE_DIR / "template_pop.docx"

    if not template_path.exists():
        raise FileNotFoundError(
            f"Template nao encontrado: {template_path}\n"
            "Verifique se o arquivo template_pop.docx esta na pasta templates/."
        )

    try:
        doc = Document(str(template_path))
    except Exception as e:
        raise RuntimeError(f"Erro ao abrir template: {e}")

    # 1. Atualizar paragrafos da capa (antes da tabela) com nome do processo
    _atualizar_capa(doc, dados)

    # 2. Atualizar tabela de metadados (preserva logo na coluna 0)
    if doc.tables:
        _atualizar_tabela_metadados(doc.tables[0], dados)
    else:
        print("AVISO: Template nao contem tabela de metadados.")

    # 3. Limpar todo o conteudo apos a tabela
    _limpar_conteudo(doc)

    # 4. Adicionar novas secoes com dados do processo
    _adicionar_secoes(doc, dados)

    # 4. Salvar documento
    caminho = SAIDA_DIR / arquivo_saida
    try:
        doc.save(str(caminho))
    except Exception as e:
        raise RuntimeError(f"Erro ao salvar documento: {e}")

    return str(caminho)


def _atualizar_capa(doc, dados: dict):
    """
    Atualiza os paragrafos da capa (antes da tabela de metadados) com o
    nome do novo processo. Preserva a formatacao original do template.

    O template tem, antes da tabela:
      - Paragrafo com "PROCEDIMENTO OPERACIONAL PADRAO" (mantido como esta)
      - Paragrafo com "Processo: [nome antigo]" (atualizado com nome novo)
    """
    body = doc.element.body
    nome_processo = dados.get("nome_processo", "")

    # Encontrar a tabela para saber onde parar
    tables = body.findall(qn("w:tbl"))
    table_elem = tables[0] if tables else None

    for child in list(body):
        if child is table_elem:
            break

        tag = child.tag.split("}")[-1] if "}" in child.tag else child.tag
        if tag != "p":
            continue

        # Encontrar o paragrafo correspondente
        for para in doc.paragraphs:
            if para._element is child:
                texto = para.text.strip()
                # Atualizar o paragrafo "Processo: ..."
                if texto.startswith("Processo:") or texto.startswith("Processo :"):
                    novo_texto = f"Processo:  {nome_processo}"
                    if para.runs:
                        # Limpar todos os runs exceto o primeiro
                        for run in para.runs[1:]:
                            run.text = ""
                        # Definir texto no primeiro run preservando formatacao
                        para.runs[0].text = novo_texto
                    else:
                        para.text = novo_texto
                break


def _atualizar_tabela_metadados(table, dados: dict):
    """
    Atualiza a tabela de metadados (5x4) com os dados do novo processo.
    Preserva a logo na coluna 0 e a formatacao das celulas.

    Layout da tabela:
        Row 0: [logo] | GESTAO POR PROCESSOS (merged) | Data de criacao (merged 2-3)
        Row 1: [logo] | (merged com row 0)             | Data de revisao (merged 2-3)
        Row 2: [logo] | POP - Proc. Op. Padrao (merged) | Criado por (merged 2-3)
        Row 3: [logo] | (merged com row 2)              | Versao | Codigo
        Row 4: [logo] | Titulo (merged 1-2)             | (vazio)
    """
    hoje = datetime.now().strftime("%d/%m/%Y")
    revisao = dados.get("data_revisao", "")
    criado_por = dados.get("criado_por", "")
    versao = dados.get("versao", "01")
    codigo = dados.get("codigo", "POP-XXX-001")
    titulo = dados.get("titulo", dados.get("nome_processo", ""))

    def _set_cell_text(row_idx, col_idx, text):
        """Define o texto de uma celula preservando a formatacao do primeiro run."""
        try:
            cell = table.rows[row_idx].cells[col_idx]
            paragraph = cell.paragraphs[0]

            # Preservar formatacao do primeiro run se existir
            if paragraph.runs:
                # Limpar texto de todos os runs existentes
                for run in paragraph.runs:
                    run.text = ""
                # Definir texto no primeiro run
                paragraph.runs[0].text = text
            else:
                # Se nao ha runs, limpar e adicionar texto
                paragraph.text = text
        except (IndexError, AttributeError):
            pass  # Celula merged ou inacessivel, ignorar

    # Row 0, col 2-3: Data de criacao
    _set_cell_text(0, 2, f"Data de criacao: {hoje}")

    # Row 1, col 2-3: Data de revisao
    _set_cell_text(1, 2, f"Data de revisao: {revisao}")

    # Row 2, col 2-3: Criado por
    _set_cell_text(2, 2, f"Criado por: {criado_por}")

    # Row 3, col 2: Versao
    _set_cell_text(3, 2, f"Versao: {versao}")

    # Row 3, col 3: Codigo
    _set_cell_text(3, 3, f"Codigo: {codigo}")

    # Row 4, col 1-2: Titulo
    _set_cell_text(4, 1, f"Titulo: {titulo}")


def _limpar_conteudo(doc):
    """
    Remove todos os paragrafos do documento apos a tabela de metadados.
    Preserva a tabela e qualquer conteudo antes dela.
    """
    body = doc.element.body

    # Encontrar o ultimo elemento da tabela
    tables = body.findall(qn("w:tbl"))
    if not tables:
        return

    last_table = tables[0]  # Primeira (e unica) tabela de metadados

    # Coletar todos os elementos apos a tabela para remocao
    encontrou_tabela = False
    elementos_remover = []

    for child in list(body):
        if child is last_table:
            encontrou_tabela = True
            continue
        if encontrou_tabela:
            elementos_remover.append(child)

    # Remover elementos coletados
    for elem in elementos_remover:
        body.remove(elem)


def _adicionar_secoes(doc, dados: dict):
    """
    Adiciona todas as secoes de conteudo do POP usando os estilos
    herdados do template.

    Secoes (na ordem em que aparecem no Word):
        1. Objetivo
        2. Setor / Departamento
        3. Identificacao do Executante
        4. Resultado Esperado do Processo
        5. Frequencia, Responsavel
        6. Aprovacao e Controle
        7. Ferramentas Utilizadas
        8. Passo a Passo Detalhado (etapas com tempo medio)
        9. Indicadores e Impacto
       10. Excecoes e Tratativas
       11. Melhorias Sugeridas
       12. Observacoes
    """
    # Espaco apos tabela (titulo e nome do processo ficam na capa, antes da tabela)
    doc.add_paragraph()

    # 1. Objetivo
    _add_heading(doc, "Objetivo:", level=1)
    _add_body(doc, dados.get("objetivo", ""))

    # 2. Setor / Departamento
    setor = _g(dados, "setor", "departamento_nome")
    if setor:
        _add_heading(doc, "Setor / Departamento:", level=1)
        _add_body(doc, setor)

    # 3. Identificacao do Executante (cargo, tempo, sucessividade)
    _add_section_if(doc, "Identificacao do Executante:", [
        ("Cargo", _g(dados, "cargo")),
        ("Ha quanto tempo executa", _g(dados, "tempoExecucao", "tempo_execucao")),
        ("Sucessividade", _g(dados, "sucessividade")),
    ])

    # 4. RESULTADO ESPERADO DO PROCESSO
    _add_section_if(doc, "Resultado Esperado do Processo:", [
        ("Gatilho (onde comeca)", _g(dados, "gatilho")),
        ("Resultado final (onde termina)", _g(dados, "resultadoFinal", "resultado_final")),
        ("Areas/setores impactados", _g(dados, "areasImpactadas", "areas_impactadas")),
        ("Pessoas que participam", _g(dados, "participantes")),
    ])

    # 5. Frequencia
    _add_heading(doc, "Frequencia:", level=1)
    _add_body(doc, dados.get("frequencia", ""))

    # 5b. Responsavel
    _add_heading(doc, "Responsavel:", level=1)
    _add_body(doc, dados.get("responsavel", ""))

    # 6. APROVACAO E CONTROLE
    _add_section_if(doc, "Aprovacao e Controle:", [
        ("Substituto", _g(dados, "substituto")),
        ("Aprovador / Validador", _g(dados, "aprovador")),
        ("Notificados ao concluir", _g(dados, "notificados")),
        ("Regras / normas / politicas", _g(dados, "regrasNormas", "regras_normas")),
    ])

    # 7. Ferramentas Utilizadas
    if dados.get("ferramentas"):
        _add_heading(doc, "Ferramentas Utilizadas:", level=1)
        for ferramenta in dados["ferramentas"]:
            _add_bullet(doc, ferramenta)

    # 8. Passo a Passo Detalhado
    _add_heading(doc, "Passo a Passo Detalhado:", level=1)
    doc.add_paragraph()

    for etapa in dados.get("etapas", []):
        tipo = etapa.get("tipo", "atividade").lower()

        if tipo == "ramificacao":
            # Heading da ramificacao
            _add_heading(doc, f"{etapa.get('titulo', '')} (Ramificacao)", level=2)

            # Condicao/pergunta
            if etapa.get("pergunta"):
                _add_body(doc, f"Condicao: {etapa['pergunta']}")
            tempo = etapa.get("tempoMedio") or etapa.get("tempo_medio")
            if tempo:
                _add_body(doc, f"Tempo medio: {tempo}")

            # Cada ramo como sub-secao
            for ramo in etapa.get("ramificacoes", []):
                nome = ramo.get("nome", "Caminho")
                apos = "Continua no fluxo" if ramo.get("apos_ramo", "continua") == "continua" else "Encerra o fluxo"
                _add_heading(doc, f"{nome} ({apos})", level=3)

                for sub in ramo.get("sub_etapas", []):
                    _add_bullet(doc, sub.get("titulo", ""))
                    if sub.get("descricao"):
                        _add_body(doc, f"    {sub['descricao']}")
                    if sub.get("ferramenta"):
                        _add_body(doc, f"    Ferramenta: {sub['ferramenta']}")

        elif "decis" in tipo:
            # Formato antigo: decisao SIM/NAO
            _add_heading(doc, etapa.get("titulo", ""), level=2)
            if etapa.get("pergunta"):
                _add_body(doc, f"Pergunta: {etapa['pergunta']}")
            if etapa.get("caminho_sim"):
                _add_body(doc, f"Se SIM: {etapa['caminho_sim']}")
            if etapa.get("caminho_nao"):
                _add_body(doc, f"Se NAO: {etapa['caminho_nao']}")

        else:
            # Atividade normal
            _add_heading(doc, etapa.get("titulo", ""), level=2)
            if etapa.get("descricao"):
                _add_body(doc, etapa["descricao"])
            if etapa.get("ferramenta"):
                _add_body(doc, f"Ferramenta: {etapa['ferramenta']}")
            tempo = etapa.get("tempoMedio") or etapa.get("tempo_medio")
            if tempo:
                _add_body(doc, f"Tempo medio: {tempo}")

            # Imagem/screenshot da etapa (se houver)
            if etapa.get("imagem_url"):
                _inserir_imagem_etapa(doc, etapa["imagem_url"])

            # Sub-etapas legado
            for sub in etapa.get("sub_etapas", []):
                if isinstance(sub, dict):
                    _add_heading(doc, sub.get("titulo", ""), level=3)
                    if sub.get("descricao"):
                        _add_body(doc, sub["descricao"])
                else:
                    _add_body(doc, sub)

    # 9. INDICADORES E IMPACTO
    _add_section_if(doc, "Indicadores e Impacto:", [
        ("Volume mensal estimado", _g(dados, "volumeMensal", "volume_mensal")),
        ("Prazos criticos", _g(dados, "prazosLegais", "prazos_legais")),
        ("Impacto em caso de falha",
         _g(dados, "consequenciasNaoExecucao", "consequencias_nao_execucao")),
    ])

    # 10. EXCECOES E TRATATIVAS
    _add_section_if(doc, "Excecoes e Tratativas:", [
        ("Situacao (erros / falhas comuns)", _g(dados, "errosComuns", "erros_comuns")),
        ("Tratativa (solucoes)", _g(dados, "solucoes")),
        ("Situacoes criticas", _g(dados, "situacoesCriticas", "situacoes_criticas")),
    ])

    # 11. Melhorias Sugeridas
    _add_section_if(doc, "Melhorias Sugeridas:", [
        ("O que mudaria neste processo", _g(dados, "oQueMudaria", "o_que_mudaria")),
        ("Etapas manuais que poderiam ser automatizadas",
         _g(dados, "automatizaveis")),
        ("Informacoes que precisariam ser validadas",
         _g(dados, "informacoesValidar", "informacoes_validar")),
        ("Feedback adicional", _g(dados, "feedbackAdicional", "feedback_adicional")),
    ])

    # Observacoes
    if dados.get("observacoes"):
        doc.add_paragraph()
        _add_heading(doc, "Observacoes:", level=1)
        _add_body(doc, dados["observacoes"])

    # Paragrafo de finalizacao
    doc.add_paragraph()
    p = doc.add_paragraph()
    run = p.add_run(
        f"Finalizado o processo de {dados.get('nome_processo', '')}."
    )
    run.bold = True
    run.font.size = Pt(10)
    run.font.name = "Calibri"


def _g(dados: dict, *keys: str) -> str:
    """Pega o primeiro valor nao vazio entre as chaves passadas (camelCase ou snake_case)."""
    for k in keys:
        v = dados.get(k)
        if v and str(v).strip():
            return str(v)
    return ""


def _add_section_if(doc, titulo: str, campos: list):
    """Renderiza heading + sub-headings so se ao menos um campo tiver valor.

    campos: lista de tuplas (label, valor). Itens vazios sao ignorados.
    Se TODOS estiverem vazios, a secao inteira nao e' renderizada.
    """
    valores_validos = [(label, valor) for label, valor in campos if valor and str(valor).strip()]
    if not valores_validos:
        return
    _add_heading(doc, titulo, level=1)
    for label, valor in valores_validos:
        _add_heading(doc, f"{label}:", level=2)
        _add_body(doc, str(valor))


def _inserir_imagem_etapa(doc, imagem_url: str):
    """
    Insere a imagem de uma etapa no documento, resolvendo o caminho
    relativo (ex: '/uploads/12/step-1-1234567.png') para um caminho
    absoluto no disco.

    Em caso de arquivo ausente ou formato nao suportado pelo python-docx
    (PNG, JPG, GIF, BMP), insere um placeholder textual visivel no Word
    para que o usuario perceba a ausencia.
    """
    if not imagem_url:
        return

    # Resolver caminho relativo para absoluto.
    # imagem_url ex: '/uploads/12/step-1-1234567.png'
    # BASE_DIR ex: 'backend/'  -> BASE_DIR / 'uploads/12/step-1-1234567.png'
    rel = imagem_url.lstrip("/")
    img_path = BASE_DIR / rel

    if not img_path.exists():
        _add_body(doc, "[Imagem nao encontrada no servidor]")
        print(f"AVISO: imagem nao encontrada no disco: {img_path}")
        return

    try:
        doc.add_picture(str(img_path), width=Inches(5.5))
        # Centralizar a imagem recem-adicionada
        last_para = doc.paragraphs[-1]
        last_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    except Exception as e:
        # python-docx nao suporta WebP, HEIC, SVG — insere placeholder textual
        _add_body(doc, f"[Imagem nao pode ser inserida: formato nao suportado]")
        print(f"AVISO: falha ao inserir imagem {img_path}: {type(e).__name__}: {e}")


def _add_heading(doc, text, level=1):
    """
    Adiciona um heading usando o estilo do template.

    Args:
        doc: Documento Word.
        text: Texto do heading.
        level: Nivel do heading (1=secao, 2=etapa, 3=sub-etapa).
    """
    if not text:
        return
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        run.font.size = Pt(10)
        run.bold = True
        run.font.name = "Calibri"


def _add_body(doc, text):
    """
    Adiciona texto de corpo justificado usando estilo Normal, Calibri 10pt.

    Args:
        doc: Documento Word.
        text: Texto do paragrafo. Suporta quebras de linha (\\n).
    """
    if not text:
        return
    for paragrafo in text.split("\n"):
        if paragrafo.strip():
            p = doc.add_paragraph(paragrafo.strip())
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.style = doc.styles["Normal"]
            for run in p.runs:
                run.font.size = Pt(10)
                run.font.name = "Calibri"


def _add_bullet(doc, text):
    """
    Adiciona um item de lista com bullet.

    Args:
        doc: Documento Word.
        text: Texto do item.
    """
    if not text:
        return
    # Tentar usar estilo "List Bullet"; se nao existir no template, usar Normal com prefixo
    try:
        p = doc.add_paragraph(text, style="List Bullet")
    except KeyError:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        run = p.add_run(f"• {text}")
        run.font.size = Pt(10)
        run.font.name = "Calibri"
        return
    for run in p.runs:
        run.font.size = Pt(10)
        run.font.name = "Calibri"


def processar_json(caminho_json: str):
    """
    Processa um arquivo JSON e gera o documento POP em Word.

    Args:
        caminho_json: Caminho para o arquivo JSON com dados do processo.

    Returns:
        Caminho do arquivo Word gerado.
    """
    try:
        with open(caminho_json, "r", encoding="utf-8") as f:
            dados = json.load(f)
    except FileNotFoundError:
        print(f"ERRO: Arquivo nao encontrado: {caminho_json}")
        return None
    except json.JSONDecodeError as e:
        print(f"ERRO: JSON invalido em {caminho_json}: {e}")
        return None

    nome = dados.get("nome_processo", "processo")
    nome_arquivo = nome.replace(" ", "_").replace("/", "-")

    print(f"\n{'='*60}")
    print(f"Processando: {nome}")
    print(f"{'='*60}")

    # Gerar POP Word
    arquivo_word = f"POP_{nome_arquivo}.docx"
    try:
        caminho_word = gerar_documento_word(dados, arquivo_word)
        print(f"POP gerado: {caminho_word}")
        return caminho_word
    except Exception as e:
        print(f"ERRO ao gerar POP: {e}")
        return None


def main():
    if len(sys.argv) < 2:
        # Processar todos os JSONs na pasta entrada
        entrada_dir = BASE_DIR / "entrada"
        arquivos = list(entrada_dir.glob("*.json"))
        if not arquivos:
            print("Nenhum arquivo JSON encontrado em ./entrada/")
            print("Uso: python gerar_pop.py <arquivo.json>")
            print("  ou coloque arquivos .json na pasta ./entrada/")
            sys.exit(1)
        for arq in arquivos:
            processar_json(str(arq))
    else:
        for caminho in sys.argv[1:]:
            processar_json(caminho)

    print(f"\nTodos os arquivos gerados em: {SAIDA_DIR}")


if __name__ == "__main__":
    main()

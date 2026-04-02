"""
mermaid_generator.py
Generates Mermaid.js flowchart syntax from process step data and renders
it as HTML for Streamlit preview or PDF via mermaid-cli.
Visual standard: Magna Protecao Automotiva.
"""

import logging
import subprocess
from pathlib import Path
from typing import Dict, List, Optional

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
SAIDA_DIR = Path(__file__).parent.parent.parent / "saida"

MERMAID_THEME_HEADER = (
    "%%{init: {'theme': 'base', 'themeVariables': {"
    "'primaryColor': '#B4C7E7', "
    "'primaryTextColor': '#333', "
    "'primaryBorderColor': '#4472C4', "
    "'lineColor': '#444444', "
    "'secondaryColor': '#FFD966', "
    "'tertiaryColor': '#F0F2F6'"
    "}}}%%"
)

CLASS_DEFS = "\n".join([
    "    classDef startClass fill:#00B050,stroke:#00B050,color:#fff,stroke-width:2px",
    "    classDef actClass fill:#B4C7E7,stroke:#4472C4,color:#333,stroke-width:1.5px,rx:10,ry:10",
    "    classDef decClass fill:#FFD966,stroke:#BF8F00,color:#333,stroke-width:1.5px",
    "    classDef endClass fill:#F4B4B4,stroke:#E06060,color:#333,stroke-width:2px",
])

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _node_id(index: int) -> str:
    """Return a short node id: A, B, ... Z, AA, AB, ..."""
    result = ""
    i = index
    while True:
        result = chr(ord("A") + i % 26) + result
        i = i // 26 - 1
        if i < 0:
            break
    return result


def _break_text(text: str, max_chars: int = 25) -> str:
    """Insert <br> line breaks into long text for Mermaid labels."""
    if not text or len(text) <= max_chars:
        return text
    words = text.split()
    lines: List[str] = []
    current_line = ""
    for word in words:
        candidate = f"{current_line} {word}".strip() if current_line else word
        if len(candidate) > max_chars and current_line:
            lines.append(current_line)
            current_line = word
        else:
            current_line = candidate
    if current_line:
        lines.append(current_line)
    return "<br>".join(lines)


def _sanitize(text: str) -> str:
    """Escape characters that would break Mermaid syntax inside labels."""
    if not text:
        return "..."
    # Double-quotes inside labels break the syntax; replace with single.
    text = text.replace('"', "'")
    # Hash can be interpreted as colour codes by Mermaid
    text = text.replace("#", "&#35;")
    return text


# ---------------------------------------------------------------------------
# Function 1 - Mermaid syntax generation
# ---------------------------------------------------------------------------

def gerar_mermaid_syntax(dados: dict) -> str:
    """
    Convert process data dict into a valid Mermaid flowchart string.

    Supports:
    - tipo="atividade": activity rectangle
    - tipo="ramificacao": decision diamond with N named branches (2-4)
    - tipo="decisao": legacy binary decision (SIM/NAO)

    Each ramificacao branch has sub_etapas (sub-steps) and apos_ramo
    ("continua" reconnects to next main step, "encerra" goes to END).
    """
    etapas: List[dict] = dados.get("etapas", [])

    # Choose direction based on step count
    total_nodes = sum(
        1 + sum(len(r.get("sub_etapas", [])) for r in e.get("ramificacoes", []))
        if e.get("tipo") == "ramificacao" else 1
        for e in etapas
    )
    direction = "TD"  # Top-down works best for branching

    lines: List[str] = [MERMAID_THEME_HEADER, f"flowchart {direction}"]

    if not etapas:
        lines.append('    Start(("INICIO")):::startClass --> End0(("FIM")):::endClass')
        lines.append("")
        lines.append(CLASS_DEFS)
        return "\n".join(lines)

    # Node ID counter
    _counter = [0]

    def _next() -> str:
        nid = _node_id(_counter[0])
        _counter[0] += 1
        return nid

    _end_counter = [0]

    def _end_id() -> str:
        _end_counter[0] += 1
        return f"End{_end_counter[0]}"

    connections: List[str] = []

    # Assign IDs to main steps
    main_ids: List[str] = []
    for _ in etapas:
        main_ids.append(_next())

    # Start node
    first_id = main_ids[0]
    etapa0 = etapas[0]
    tipo0 = etapa0.get("tipo", "atividade").lower()
    if tipo0 == "ramificacao":
        pergunta = _sanitize(etapa0.get("pergunta", etapa0.get("titulo", "")))
        connections.append(f'    Start(("INICIO")):::startClass --> {first_id}{{"{_break_text(pergunta)}"}}:::decClass')
    else:
        titulo = _sanitize(etapa0.get("titulo", "Etapa 1"))
        connections.append(f'    Start(("INICIO")):::startClass --> {first_id}["{_break_text(titulo)}"]:::actClass')

    # Process each step
    for idx, etapa in enumerate(etapas):
        nid = main_ids[idx]
        tipo = etapa.get("tipo", "atividade").lower()

        # Determine next main step (for reconnection)
        next_main_id = main_ids[idx + 1] if idx + 1 < len(etapas) else None

        if tipo == "ramificacao":
            pergunta = _sanitize(etapa.get("pergunta", etapa.get("titulo", "")))
            ramos = etapa.get("ramificacoes", [])

            # Declare diamond if not first step (first already declared)
            if idx > 0:
                pass  # Connection from prev step already declares this node

            for ramo in ramos:
                nome = _sanitize(ramo.get("nome", "Caminho"))
                sub_etapas = ramo.get("sub_etapas", [])
                encerra = ramo.get("apos_ramo", "continua") == "encerra"

                if not sub_etapas:
                    # Empty branch -> direct to end or next
                    if encerra or not next_main_id:
                        eid = _end_id()
                        connections.append(f'    {nid} -->|{nome}| {eid}(("FIM")):::endClass')
                    else:
                        connections.append(f'    {nid} -->|{nome}| {next_main_id}')
                    continue

                # Build chain of sub-etapa nodes
                sub_ids: List[str] = []
                for si, sub in enumerate(sub_etapas):
                    sub_id = _next()
                    sub_ids.append(sub_id)
                    sub_titulo = _sanitize(sub.get("titulo", f"Sub {si+1}"))
                    if si == 0:
                        # First sub-etapa: connect from decision with label
                        connections.append(
                            f'    {nid} -->|{nome}| {sub_id}["{_break_text(sub_titulo)}"]:::actClass'
                        )
                    else:
                        # Chain subsequent sub-etapas
                        prev_sub = sub_ids[si - 1]
                        connections.append(
                            f'    {prev_sub} --> {sub_id}["{_break_text(sub_titulo)}"]:::actClass'
                        )

                # Last sub-etapa: reconnect or end
                last_sub = sub_ids[-1]
                if encerra or not next_main_id:
                    eid = _end_id()
                    connections.append(f'    {last_sub} --> {eid}(("FIM")):::endClass')
                else:
                    # Reconnect to next main step with proper declaration
                    next_etapa = etapas[idx + 1]
                    next_tipo = next_etapa.get("tipo", "atividade").lower()
                    if next_tipo == "ramificacao":
                        next_label = _sanitize(next_etapa.get("pergunta", next_etapa.get("titulo", "")))
                        connections.append(f'    {last_sub} --> {next_main_id}{{"{_break_text(next_label)}"}}:::decClass')
                    else:
                        next_label = _sanitize(next_etapa.get("titulo", ""))
                        connections.append(f'    {last_sub} --> {next_main_id}["{_break_text(next_label)}"]:::actClass')

            # Skip auto-connection from this step to next (branches handle it)

        elif tipo in ("decisao", "decisão"):
            # Legacy binary decision
            pergunta = _sanitize(etapa.get("pergunta", etapa.get("titulo", "")))
            caminho_sim = _sanitize(etapa.get("caminho_sim", "Prosseguir"))
            caminho_nao = _sanitize(etapa.get("caminho_nao", "Retornar"))
            nao_finaliza = etapa.get("nao_finaliza", True)

            # SIM path -> next step or end
            if next_main_id:
                connections.append(f"    {nid} -->|SIM| {next_main_id}")
            else:
                eid = _end_id()
                connections.append(f'    {nid} -->|SIM| {eid}(("FIM")):::endClass')

            # NAO path
            nao_id = _next()
            connections.append(
                f'    {nid} -->|NAO| {nao_id}["{_break_text(caminho_nao)}"]:::actClass'
            )
            if nao_finaliza:
                eid = _end_id()
                connections.append(f'    {nao_id} --> {eid}(("FIM")):::endClass')
            else:
                connections.append(f"    {nao_id} --> {nid}")

        else:
            # Activity: just connect to next step
            if next_main_id:
                next_etapa = etapas[idx + 1]
                next_tipo = next_etapa.get("tipo", "atividade").lower()
                if next_tipo == "ramificacao":
                    next_pergunta = _sanitize(next_etapa.get("pergunta", next_etapa.get("titulo", "")))
                    connections.append(
                        f'    {nid} --> {next_main_id}{{"{_break_text(next_pergunta)}"}}:::decClass'
                    )
                elif next_tipo in ("decisao", "decisão"):
                    next_pergunta = _sanitize(next_etapa.get("pergunta", next_etapa.get("titulo", "")))
                    connections.append(
                        f'    {nid} --> {next_main_id}{{"{_break_text(next_pergunta)}"}}:::decClass'
                    )
                else:
                    next_titulo = _sanitize(next_etapa.get("titulo", f"Etapa {idx + 2}"))
                    connections.append(
                        f'    {nid} --> {next_main_id}["{_break_text(next_titulo)}"]:::actClass'
                    )
            else:
                # Last step: add END
                eid = _end_id()
                connections.append(f'    {nid} --> {eid}(("FIM")):::endClass')

    lines.extend(connections)
    lines.append("")
    lines.append(CLASS_DEFS)

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Function 2 - HTML rendering for Streamlit
# ---------------------------------------------------------------------------

def gerar_mermaid_html(mermaid_code: str, height: int = 600) -> str:
    """
    Return a complete HTML string that renders a Mermaid diagram using the
    mermaid.js CDN.  Intended for use with ``streamlit.components.v1.html()``.

    Parameters
    ----------
    mermaid_code : str
        Valid Mermaid flowchart syntax.
    height : int
        Pixel height of the HTML container (default 600).

    Returns
    -------
    str
        Self-contained HTML snippet.
    """
    return f"""\
    <div style="background: white; padding: 20px; border-radius: 8px; min-height: {height}px;">
        <pre class="mermaid" style="text-align: center;">
{mermaid_code}
        </pre>
    </div>
    <script type="module">
        import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs';
        mermaid.initialize({{
            startOnLoad: true,
            theme: 'base',
            flowchart: {{
                useMaxWidth: true,
                htmlLabels: true,
                curve: 'basis',
                padding: 15
            }}
        }});
    </script>
    """


# ---------------------------------------------------------------------------
# Function 4 (internal) - render via mermaid-cli (mmdc)
# ---------------------------------------------------------------------------

def _render_with_mmdc(mmd_path: Path, arquivo_saida: str) -> Optional[str]:
    """
    Try to render a ``.mmd`` file to PDF using mermaid-cli (``mmdc``).

    Returns
    -------
    str or None
        Absolute path to the generated PDF, or ``None`` if mmdc is not
        installed or the rendering failed.
    """
    pdf_path = SAIDA_DIR / arquivo_saida
    try:
        result = subprocess.run(
            [
                "mmdc",
                "-i", str(mmd_path),
                "-o", str(pdf_path),
                "-b", "white",
                "--pdfFit",
            ],
            capture_output=True,
            text=True,
            timeout=60,
        )
        if result.returncode == 0 and pdf_path.exists():
            logger.info("Mermaid PDF generated via mmdc: %s", pdf_path)
            return str(pdf_path)
        logger.warning(
            "mmdc returned code %d: %s",
            result.returncode,
            result.stderr[:500] if result.stderr else "(no stderr)",
        )
        return None
    except FileNotFoundError:
        logger.info("mmdc not found on PATH; will fall back to reportlab.")
        return None
    except subprocess.TimeoutExpired:
        logger.warning("mmdc timed out after 60 s.")
        return None
    except Exception as exc:
        logger.warning("mmdc failed: %s", exc)
        return None


# ---------------------------------------------------------------------------
# Function 3 - main entry point
# ---------------------------------------------------------------------------

def gerar_fluxograma_mermaid(dados: dict, arquivo_saida: str) -> str:
    """
    Generate a process flowchart.

    Strategy:
      1. Build Mermaid syntax and save as ``.mmd``.
      2. Try to render to PDF via ``mmdc`` (mermaid-cli).
      3. Fall back to reportlab-based BPMN generator if mmdc is unavailable.

    Parameters
    ----------
    dados : dict
        Process data (``nome_processo``, ``etapas``).
    arquivo_saida : str
        Desired output filename (e.g. ``"fluxograma_admissao.pdf"``).

    Returns
    -------
    str
        Absolute path to the generated PDF file, or empty string on error.
    """
    try:
        SAIDA_DIR.mkdir(parents=True, exist_ok=True)

        mermaid_code = gerar_mermaid_syntax(dados)

        # Persist .mmd source for reference / future re-renders
        mmd_filename = arquivo_saida.replace(".pdf", ".mmd")
        mmd_path = SAIDA_DIR / mmd_filename
        mmd_path.write_text(mermaid_code, encoding="utf-8")
        logger.info("Mermaid source saved to %s", mmd_path)

        # Attempt mermaid-cli
        pdf_path = _render_with_mmdc(mmd_path, arquivo_saida)
        if pdf_path:
            return pdf_path

        # Fallback to reportlab BPMN generator
        from app.services.bpmn_generator import gerar_fluxograma_bpmn
        return gerar_fluxograma_bpmn(dados, arquivo_saida)
    except Exception as exc:
        logger.error("gerar_fluxograma_mermaid failed: %s", exc)
        return ""

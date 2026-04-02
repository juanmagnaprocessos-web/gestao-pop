"""Servico para criar boards Miro a partir de dados de processo POP."""

import asyncio
import logging
from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Optional

import httpx

logger = logging.getLogger(__name__)

MIRO_BASE = "https://api.miro.com/v2"

# Layout
MAIN_Y_SPACING = 300
SUB_Y_SPACING = 180
NODE_W = 220
NODE_H = 80
DIAMOND_SIZE = 140
CIRCLE_SIZE = 60

# Cores (mesmas do Mermaid)
COLOR_START = "#00B050"
COLOR_ACT = "#B4C7E7"
COLOR_ACT_BORDER = "#4472C4"
COLOR_DEC = "#FFD966"
COLOR_DEC_BORDER = "#BF8F00"
COLOR_END = "#F4B4B4"
COLOR_END_BORDER = "#E06060"
COLOR_LINE = "#444444"


@dataclass
class FlowNode:
    local_id: str
    label: str
    shape: str  # "circle", "rectangle", "rhombus"
    x: float = 0
    y: float = 0
    w: float = NODE_W
    h: float = NODE_H
    fill: str = COLOR_ACT
    border: str = COLOR_ACT_BORDER
    miro_id: str = ""


@dataclass
class FlowEdge:
    from_id: str
    to_id: str
    label: str = ""


def _build_flow_graph(dados: dict) -> Tuple[List[FlowNode], List[FlowEdge]]:
    """Converte etapas normalizadas em nodes e edges para o Miro."""
    etapas = dados.get("etapas", [])
    nodes: List[FlowNode] = []
    edges: List[FlowEdge] = []
    _counter = [0]

    def _nid() -> str:
        _counter[0] += 1
        return f"n{_counter[0]}"

    # Start
    start = FlowNode(_nid(), "INICIO", "circle", w=CIRCLE_SIZE, h=CIRCLE_SIZE,
                      fill=COLOR_START, border=COLOR_START)
    nodes.append(start)

    if not etapas:
        end = FlowNode(_nid(), "FIM", "circle", w=CIRCLE_SIZE, h=CIRCLE_SIZE,
                        fill=COLOR_END, border=COLOR_END_BORDER)
        nodes.append(end)
        edges.append(FlowEdge(start.local_id, end.local_id))
        return nodes, edges

    # Main node IDs
    main_ids: List[str] = []
    for etapa in etapas:
        nid = _nid()
        tipo = etapa.get("tipo", "atividade").lower()
        if tipo == "ramificacao":
            pergunta = etapa.get("pergunta", etapa.get("titulo", "?"))
            node = FlowNode(nid, pergunta, "rhombus",
                            w=DIAMOND_SIZE, h=DIAMOND_SIZE,
                            fill=COLOR_DEC, border=COLOR_DEC_BORDER)
        else:
            titulo = etapa.get("titulo", "Etapa")
            node = FlowNode(nid, titulo, "rectangle",
                            fill=COLOR_ACT, border=COLOR_ACT_BORDER)
        nodes.append(node)
        main_ids.append(nid)

    # Connect start → first
    edges.append(FlowEdge(start.local_id, main_ids[0]))

    # Process each step
    for idx, etapa in enumerate(etapas):
        nid = main_ids[idx]
        tipo = etapa.get("tipo", "atividade").lower()
        next_main = main_ids[idx + 1] if idx + 1 < len(main_ids) else None

        if tipo == "ramificacao":
            ramos = etapa.get("ramificacoes", [])
            for ramo in ramos:
                nome = ramo.get("nome", "Caminho")
                subs = ramo.get("sub_etapas", [])
                encerra = ramo.get("apos_ramo", "continua") == "encerra"

                if not subs:
                    if encerra or not next_main:
                        eid = _nid()
                        end_node = FlowNode(eid, "FIM", "circle",
                                            w=CIRCLE_SIZE, h=CIRCLE_SIZE,
                                            fill=COLOR_END, border=COLOR_END_BORDER)
                        nodes.append(end_node)
                        edges.append(FlowEdge(nid, eid, nome))
                    else:
                        edges.append(FlowEdge(nid, next_main, nome))
                    continue

                # Sub-etapas chain
                sub_ids: List[str] = []
                for si, sub in enumerate(subs):
                    sid = _nid()
                    sub_ids.append(sid)
                    sub_node = FlowNode(sid, sub.get("titulo", f"Sub {si+1}"),
                                        "rectangle", fill=COLOR_ACT, border=COLOR_ACT_BORDER)
                    nodes.append(sub_node)
                    if si == 0:
                        edges.append(FlowEdge(nid, sid, nome))
                    else:
                        edges.append(FlowEdge(sub_ids[si - 1], sid))

                # Reconnect last sub
                last_sub = sub_ids[-1]
                if encerra or not next_main:
                    eid = _nid()
                    end_node = FlowNode(eid, "FIM", "circle",
                                        w=CIRCLE_SIZE, h=CIRCLE_SIZE,
                                        fill=COLOR_END, border=COLOR_END_BORDER)
                    nodes.append(end_node)
                    edges.append(FlowEdge(last_sub, eid))
                else:
                    edges.append(FlowEdge(last_sub, next_main))

        else:
            # Atividade → next main or END
            if next_main:
                edges.append(FlowEdge(nid, next_main))
            else:
                eid = _nid()
                end_node = FlowNode(eid, "FIM", "circle",
                                    w=CIRCLE_SIZE, h=CIRCLE_SIZE,
                                    fill=COLOR_END, border=COLOR_END_BORDER)
                nodes.append(end_node)
                edges.append(FlowEdge(nid, eid))

    return nodes, edges


def _calculate_layout(nodes: List[FlowNode], edges: List[FlowEdge], etapas: list) -> None:
    """Atribui coordenadas x,y usando layout top-down simples."""
    node_map: Dict[str, FlowNode] = {n.local_id: n for n in nodes}

    # Build adjacency from edges
    children: Dict[str, List[Tuple[str, str]]] = {}  # parent -> [(child_id, label)]
    for e in edges:
        children.setdefault(e.from_id, []).append((e.to_id, e.label))

    # BFS layout
    visited = set()
    queue: List[Tuple[str, float, float]] = []  # (node_id, x, y)

    # Start node
    start_id = nodes[0].local_id
    queue.append((start_id, 0, 0))
    visited.add(start_id)

    # Track which nodes are main flow vs branch
    main_flow_ids = {nodes[0].local_id}  # start
    main_etapa_ids = set()
    for n in nodes:
        if n.shape in ("rectangle", "rhombus") and n not in [nodes[0]]:
            # Check if it's a main etapa (not sub-etapa)
            pass

    # Simple approach: assign y by traversal depth, x by branch spread
    y_pos = 0
    node_map[start_id].x = 0
    node_map[start_id].y = y_pos

    # Process main flow linearly first
    y_pos += MAIN_Y_SPACING

    # Collect main nodes (non-sub-etapa nodes)
    main_nodes = [nodes[0]]  # start
    etapa_node_ids = []
    idx = 1  # skip start
    for etapa in etapas:
        if idx < len(nodes):
            node = nodes[idx]
            etapa_node_ids.append(node.local_id)
            idx += 1
            # Skip sub-etapa nodes
            if etapa.get("tipo", "atividade").lower() == "ramificacao":
                for ramo in etapa.get("ramificacoes", []):
                    idx += len(ramo.get("sub_etapas", []))
                    # Also skip possible END nodes for encerra branches
                    if ramo.get("apos_ramo") == "encerra":
                        idx += 1

    # Better approach: use edge-based traversal with column assignment
    # Reset and do proper BFS
    placed = set()

    def place_node(nid: str, x: float, y: float):
        if nid in placed:
            return
        placed.add(nid)
        node_map[nid].x = x
        node_map[nid].y = y

    # Place start
    current_y = 0
    place_node(start_id, 0, current_y)

    # Walk through etapas linearly
    current_y += MAIN_Y_SPACING
    node_idx = 1  # index in nodes list (skip start)

    for ei, etapa in enumerate(etapas):
        if node_idx >= len(nodes):
            break
        main_node = nodes[node_idx]
        place_node(main_node.local_id, 0, current_y)
        node_idx += 1

        tipo = etapa.get("tipo", "atividade").lower()
        if tipo == "ramificacao":
            ramos = etapa.get("ramificacoes", [])
            n_ramos = len(ramos)
            # Branch x offsets
            if n_ramos <= 1:
                offsets = [0]
            elif n_ramos == 2:
                offsets = [-350, 350]
            elif n_ramos == 3:
                offsets = [-500, 0, 500]
            else:
                offsets = [(-500 + i * (1000 // (n_ramos - 1))) for i in range(n_ramos)]

            max_branch_depth = 0
            for ri, ramo in enumerate(ramos):
                subs = ramo.get("sub_etapas", [])
                branch_x = offsets[ri] if ri < len(offsets) else ri * 350
                sub_y = current_y + SUB_Y_SPACING

                for si, _sub in enumerate(subs):
                    if node_idx >= len(nodes):
                        break
                    sub_node = nodes[node_idx]
                    place_node(sub_node.local_id, branch_x, sub_y)
                    node_idx += 1
                    sub_y += SUB_Y_SPACING

                branch_depth = len(subs)
                if ramo.get("apos_ramo") == "encerra" and node_idx < len(nodes):
                    end_node = nodes[node_idx]
                    if end_node.label == "FIM":
                        place_node(end_node.local_id, branch_x, sub_y)
                        node_idx += 1
                        branch_depth += 1

                max_branch_depth = max(max_branch_depth, branch_depth)

            current_y += SUB_Y_SPACING * (max_branch_depth + 1)
        else:
            current_y += MAIN_Y_SPACING

    # Place any remaining unplaced nodes (END nodes from last activity)
    for n in nodes:
        if n.local_id not in placed:
            place_node(n.local_id, 0, current_y)
            current_y += MAIN_Y_SPACING


async def create_miro_board(token: str, board_name: str, dados: dict) -> dict:
    """Cria um board Miro com o fluxograma do processo.

    Returns: {"board_id": str, "board_url": str}
    """
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }

    nodes, edges = _build_flow_graph(dados)
    _calculate_layout(nodes, edges, dados.get("etapas", []))

    async with httpx.AsyncClient(timeout=30) as client:
        # 1. Criar board
        resp = await client.post(f"{MIRO_BASE}/boards", headers=headers, json={
            "name": board_name,
            "description": "Fluxograma POP gerado automaticamente",
        })
        resp.raise_for_status()
        board_data = resp.json()
        board_id = board_data["id"]
        board_url = f"https://miro.com/app/board/{board_id}/"

        logger.info("Miro board criado: %s", board_url)

        # 2. Criar shapes
        for node in nodes:
            payload = {
                "data": {
                    "shape": node.shape,
                    "content": f"<p>{node.label}</p>",
                },
                "style": {
                    "fillColor": node.fill,
                    "borderColor": node.border,
                    "borderWidth": "2",
                    "fontSize": "14",
                },
                "position": {
                    "x": node.x,
                    "y": node.y,
                    "origin": "center",
                },
                "geometry": {
                    "width": node.w,
                    "height": node.h,
                },
            }
            resp = await client.post(
                f"{MIRO_BASE}/boards/{board_id}/shapes",
                headers=headers,
                json=payload,
            )
            resp.raise_for_status()
            node.miro_id = resp.json()["id"]
            await asyncio.sleep(0.05)  # respeitar rate limit

        # 3. Criar connectors
        id_map = {n.local_id: n.miro_id for n in nodes}
        for edge in edges:
            from_miro = id_map.get(edge.from_id)
            to_miro = id_map.get(edge.to_id)
            if not from_miro or not to_miro:
                continue

            payload: dict = {
                "startItem": {"id": from_miro, "snapTo": "auto"},
                "endItem": {"id": to_miro, "snapTo": "auto"},
                "shape": "elbowed",
                "style": {
                    "strokeColor": COLOR_LINE,
                    "strokeWidth": "2",
                    "endStrokeCap": "stealth",
                },
            }
            if edge.label:
                payload["captions"] = [{"content": edge.label, "position": "50%"}]

            resp = await client.post(
                f"{MIRO_BASE}/boards/{board_id}/connectors",
                headers=headers,
                json=payload,
            )
            if resp.status_code >= 400:
                logger.warning("Connector falhou: %s", resp.text)
            await asyncio.sleep(0.05)

    return {"board_id": board_id, "board_url": board_url}

"""
bpmn_generator.py
Generates BPMN-style process flowcharts as PDF (and PNG preview) using reportlab.
Visual standard: Magna Protecao Automotiva.

Redesigned to match the reference model: natural left-to-right flowing layout,
curved arrows, proportional shapes, and professional styling.
"""

import math
import traceback
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.colors import HexColor, white, black
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
SAIDA_DIR = Path(__file__).parent.parent.parent / "saida"

PAGE_W, PAGE_H = landscape(A4)  # ~841 x 595 pts

# Margins
MARGIN_LEFT = 50
MARGIN_RIGHT = 50
MARGIN_TOP = 60
MARGIN_BOTTOM = 50

# Element sizes
ACTIVITY_W = 150
ACTIVITY_H = 50
DECISION_SIZE = 100          # width & height of diamond bounding box
CIRCLE_R = 20                # start / end circle radius
ARROW_HEAD = 7               # arrowhead size

# Spacing
H_GAP = 45                   # horizontal gap between elements
V_GAP = 70                   # vertical gap between rows
BRANCH_V_GAP = 55            # vertical gap for decision branches

# Colours — matching reference model exactly
CLR_START_FILL = HexColor("#00B050")      # green circle outline
CLR_START_STROKE = HexColor("#00B050")
CLR_ACT_FILL = HexColor("#B4C7E7")        # light blue fill
CLR_ACT_STROKE = HexColor("#4472C4")      # medium blue border
CLR_ACT_TEXT = HexColor("#333333")         # dark text on light blue
CLR_DEC_FILL = HexColor("#FFD966")        # gold diamond fill
CLR_DEC_STROKE = HexColor("#BF8F00")      # dark gold border
CLR_END_FILL = HexColor("#F4B4B4")        # light pink circle
CLR_END_STROKE = HexColor("#E06060")      # pink border
CLR_ARROW = HexColor("#444444")           # dark gray/black arrows
CLR_LABEL_BG = HexColor("#FFFFFF")
CLR_TITLE = HexColor("#2F5496")

# Fonts
FONT_NAME = "Helvetica"
FONT_BOLD = "Helvetica-Bold"
FONT_SIZE_TITLE = 13
FONT_SIZE_ACT = 9
FONT_SIZE_DEC = 8.5
FONT_SIZE_LABEL = 7.5
FONT_SIZE_ARROW_LABEL = 8


# ---------------------------------------------------------------------------
# Text utilities
# ---------------------------------------------------------------------------

def _wrap_text(text: str, max_width: float, font_name: str, font_size: float) -> List[str]:
    from reportlab.lib.utils import simpleSplit
    return simpleSplit(text, font_name, font_size, max_width)


def _text_width(text: str, font_name: str, font_size: float) -> float:
    return pdfmetrics.stringWidth(text, font_name, font_size)


# ---------------------------------------------------------------------------
# Graph building
# ---------------------------------------------------------------------------

def _normalise(text: str) -> str:
    return text.strip().lower()


def _find_step_index(etapas: list, label: str) -> Optional[int]:
    norm = _normalise(label)
    for i, e in enumerate(etapas):
        if _normalise(e["titulo"]).startswith(norm) or norm.startswith(_normalise(e["titulo"])):
            return i
        parts = e["titulo"].split(".", 1)
        if len(parts) == 2 and _normalise(parts[1]).strip() == norm:
            return i
        if norm in _normalise(e["titulo"]) or _normalise(e["titulo"]) in norm:
            return i
    return None


def _build_flow_graph(etapas: list) -> Tuple[List[dict], List[dict]]:
    """
    Converts *etapas* into lists of **nodes** and **edges**.
    Node dict keys: id, type (start | activity | decision | end), label
    Edge dict keys: from_id, to_id, label (SIM / NAO / "")
    """
    nodes: List[dict] = []
    edges: List[dict] = []

    nodes.append({"id": "start", "type": "start", "label": ""})

    for idx, step in enumerate(etapas):
        nid = f"step_{idx}"
        tipo = step.get("tipo", "atividade").lower()
        if "decis" in tipo:
            label = step.get("pergunta", step["titulo"])
            nodes.append({"id": nid, "type": "decision", "label": label})
        else:
            nodes.append({"id": nid, "type": "activity", "label": step["titulo"]})

    edges.append({"from_id": "start", "to_id": "step_0", "label": ""})

    sourced = set()

    for idx, step in enumerate(etapas):
        nid = f"step_{idx}"
        tipo = step.get("tipo", "atividade").lower()

        if "decis" in tipo:
            # SIM path
            sim_label = step.get("caminho_sim", "")
            sim_target = _find_step_index(etapas, sim_label) if sim_label else None
            if sim_target is not None:
                edges.append({"from_id": nid, "to_id": f"step_{sim_target}", "label": "SIM"})
            elif idx + 1 < len(etapas):
                edges.append({"from_id": nid, "to_id": f"step_{idx + 1}", "label": "SIM"})
            else:
                end_id = f"end_sim_{idx}"
                nodes.append({"id": end_id, "type": "end", "label": sim_label or "FIM"})
                edges.append({"from_id": nid, "to_id": end_id, "label": "SIM"})

            # NAO path
            nao_label = step.get("caminho_nao", "")
            nao_finaliza = step.get("nao_finaliza", False)

            if nao_finaliza:
                if nao_label:
                    act_id = f"nao_act_{idx}"
                    end_id = f"end_nao_{idx}"
                    nodes.append({"id": act_id, "type": "activity", "label": nao_label})
                    nodes.append({"id": end_id, "type": "end", "label": "FIM"})
                    edges.append({"from_id": nid, "to_id": act_id, "label": u"N\u00C3O"})
                    edges.append({"from_id": act_id, "to_id": end_id, "label": ""})
                else:
                    end_id = f"end_nao_{idx}"
                    nodes.append({"id": end_id, "type": "end", "label": "FIM"})
                    edges.append({"from_id": nid, "to_id": end_id, "label": u"N\u00C3O"})
            elif not nao_label:
                end_id = f"end_nao_{idx}"
                nodes.append({"id": end_id, "type": "end", "label": "FIM"})
                edges.append({"from_id": nid, "to_id": end_id, "label": u"N\u00C3O"})
            else:
                nao_target = _find_step_index(etapas, nao_label)
                if nao_target is not None:
                    edges.append({"from_id": nid, "to_id": f"step_{nao_target}", "label": u"N\u00C3O"})
                else:
                    act_id = f"nao_act_{idx}"
                    end_id = f"end_nao_{idx}"
                    nodes.append({"id": act_id, "type": "activity", "label": nao_label})
                    nodes.append({"id": end_id, "type": "end", "label": "FIM"})
                    edges.append({"from_id": nid, "to_id": act_id, "label": u"N\u00C3O"})
                    edges.append({"from_id": act_id, "to_id": end_id, "label": ""})

            sourced.add(nid)

        else:
            if nid not in sourced and idx + 1 < len(etapas):
                edges.append({"from_id": nid, "to_id": f"step_{idx + 1}", "label": ""})
                sourced.add(nid)

    # Final end node for last activity
    last_nid = f"step_{len(etapas) - 1}"
    if last_nid not in sourced:
        end_id = "end_final"
        nodes.append({"id": end_id, "type": "end", "label": "FIM DO PROCESSO"})
        edges.append({"from_id": last_nid, "to_id": end_id, "label": ""})

    return nodes, edges


# ---------------------------------------------------------------------------
# Layout calculation — natural flowing left-to-right with smart wrapping
# ---------------------------------------------------------------------------

def _element_width(node: dict) -> float:
    if node["type"] in ("start", "end"):
        return CIRCLE_R * 2
    if node["type"] == "decision":
        return DECISION_SIZE
    return ACTIVITY_W


def _element_height(node: dict) -> float:
    if node["type"] in ("start", "end"):
        return CIRCLE_R * 2
    if node["type"] == "decision":
        return DECISION_SIZE
    return ACTIVITY_H


def _calculate_layout(
    nodes: List[dict],
    edges: List[dict],
    page_width: float = PAGE_W,
    page_height: float = PAGE_H,
) -> Dict[str, Tuple[float, float]]:
    """
    Assign (x, y) centre positions to every node.

    Strategy: natural left-to-right flow, wrapping to next row when hitting
    the right margin. Decision branches (NAO) placed below their parent.
    Adapts element count per row based on available space.
    """
    usable_w = page_width - MARGIN_LEFT - MARGIN_RIGHT

    positions: Dict[str, Tuple[float, float]] = {}
    node_map = {n["id"]: n for n in nodes}

    # Build main-path order: start, step_0, step_1, ..., end_final
    main_ids = ["start"]
    step_count = len([n for n in nodes if n["id"].startswith("step_")])
    for i in range(step_count):
        main_ids.append(f"step_{i}")
    if "end_final" in node_map:
        main_ids.append("end_final")

    # Branch nodes
    branch_act_ids = [n["id"] for n in nodes if n["id"].startswith("nao_act_")]
    branch_end_ids = [n["id"] for n in nodes if n["type"] == "end" and n["id"] != "end_final"]

    # Calculate how many items fit per row
    avg_width = (ACTIVITY_W + DECISION_SIZE + CIRCLE_R * 2) / 3
    max_per_row = max(3, int(usable_w / (avg_width + H_GAP)))

    # --- Lay out main path ---
    row_y = page_height - MARGIN_TOP - max(ACTIVITY_H, DECISION_SIZE, CIRCLE_R * 2) / 2
    x_cursor = MARGIN_LEFT
    items_in_row = 0
    row_heights: List[float] = []
    current_row_max_h = 0

    for mid in main_ids:
        if mid not in node_map:
            continue
        nd = node_map[mid]
        ew = _element_width(nd)
        eh = _element_height(nd)
        current_row_max_h = max(current_row_max_h, eh)

        # Calculate x position (center of element)
        cx = x_cursor + ew / 2

        # Wrap if exceeding right margin
        if items_in_row > 0 and cx + ew / 2 > page_width - MARGIN_RIGHT:
            row_heights.append(current_row_max_h)
            row_y -= (current_row_max_h / 2 + V_GAP + eh / 2)
            x_cursor = MARGIN_LEFT
            cx = x_cursor + ew / 2
            items_in_row = 0
            current_row_max_h = eh

        positions[mid] = (cx, row_y)
        items_in_row += 1

        # Advance cursor
        if nd["type"] == "start":
            x_cursor = cx + ew / 2 + H_GAP * 0.7
        else:
            x_cursor = cx + ew / 2 + H_GAP

    # --- Place NAO branch activity nodes below their parent decision ---
    for bid in branch_act_ids:
        parent_id = None
        for e in edges:
            if e["to_id"] == bid:
                parent_id = e["from_id"]
                break
        if parent_id and parent_id in positions:
            px, py = positions[parent_id]
            bx = px
            by = py - (DECISION_SIZE / 2 + BRANCH_V_GAP + ACTIVITY_H / 2)
            # Avoid overlap with existing positioned nodes
            attempts = 0
            while any(
                abs(bx - ex) < ACTIVITY_W * 0.7 and abs(by - ey) < ACTIVITY_H * 0.9
                for eid, (ex, ey) in positions.items()
                if eid != bid
            ) and attempts < 5:
                bx += ACTIVITY_W * 0.6
                attempts += 1
            positions[bid] = (bx, by)
        else:
            positions[bid] = (MARGIN_LEFT + ACTIVITY_W / 2, MARGIN_BOTTOM + ACTIVITY_H)

    # --- Place branch end nodes below their parent ---
    for bid in branch_end_ids:
        parent_id = None
        for e in edges:
            if e["to_id"] == bid:
                parent_id = e["from_id"]
                break
        if parent_id and parent_id in positions:
            px, py = positions[parent_id]
            pnode = node_map.get(parent_id, {})
            if pnode.get("type") == "decision":
                bx = px
                by = py - (DECISION_SIZE / 2 + BRANCH_V_GAP + CIRCLE_R)
            else:
                bx = px
                by = py - (ACTIVITY_H / 2 + BRANCH_V_GAP * 0.7 + CIRCLE_R)
            # Avoid overlap
            attempts = 0
            while any(
                abs(bx - ex) < ACTIVITY_W * 0.5 and abs(by - ey) < CIRCLE_R * 3
                for eid, (ex, ey) in positions.items()
                if eid != bid
            ) and attempts < 5:
                bx += ACTIVITY_W * 0.5
                attempts += 1
            positions[bid] = (bx, by)
        else:
            positions[bid] = (MARGIN_LEFT + CIRCLE_R, MARGIN_BOTTOM + CIRCLE_R)

    # --- Safety: unplaced nodes ---
    for n in nodes:
        if n["id"] not in positions:
            positions[n["id"]] = (MARGIN_LEFT + CIRCLE_R, MARGIN_BOTTOM + CIRCLE_R)

    # --- Auto-scale if content overflows page vertically ---
    all_y = [p[1] for p in positions.values()]
    min_y = min(all_y) if all_y else MARGIN_BOTTOM
    if min_y < MARGIN_BOTTOM:
        shift = MARGIN_BOTTOM - min_y + 10
        positions = {k: (px, py + shift) for k, (px, py) in positions.items()}

    return positions


# ---------------------------------------------------------------------------
# Drawing primitives — polished to match reference model
# ---------------------------------------------------------------------------

def _draw_rounded_shadow(c: Canvas, x: float, y: float, w: float, h: float,
                         radius: float, shadow_color, offset: float = 2.5):
    """Draw a soft shadow behind a rounded rectangle."""
    c.saveState()
    c.setFillColor(shadow_color)
    c.setStrokeColor(shadow_color)
    c.setLineWidth(0)
    c.roundRect(x + offset, y - offset, w, h, radius, stroke=0, fill=1)
    c.restoreState()


def _draw_start_circle(c: Canvas, x: float, y: float, label: str):
    """Draws green outline start circle centred at (x, y) with *label* below."""
    c.saveState()

    # Green outline circle (no fill, matching reference)
    c.setFillColor(CLR_START_FILL)
    c.setStrokeColor(CLR_START_STROKE)
    c.setLineWidth(2.5)
    c.circle(x, y, CIRCLE_R, stroke=1, fill=1)

    # Label below
    if label:
        c.setFillColor(HexColor("#333333"))
        c.setFont(FONT_BOLD, FONT_SIZE_LABEL)
        lines = _wrap_text(label, ACTIVITY_W + 20, FONT_BOLD, FONT_SIZE_LABEL)
        for i, line in enumerate(lines):
            tw = _text_width(line, FONT_BOLD, FONT_SIZE_LABEL)
            c.drawString(x - tw / 2, y - CIRCLE_R - 13 - i * 10, line)
    c.restoreState()


def _draw_activity_box(c: Canvas, x: float, y: float, text: str,
                       width: float = ACTIVITY_W, height: float = ACTIVITY_H):
    """Draws light-blue rounded rectangle centred at (x, y) with dark text."""
    c.saveState()
    rx = x - width / 2
    ry = y - height / 2
    radius = 10

    # Box — light blue fill, medium blue border
    c.setStrokeColor(CLR_ACT_STROKE)
    c.setLineWidth(1.5)
    c.setFillColor(CLR_ACT_FILL)
    c.roundRect(rx, ry, width, height, radius, stroke=1, fill=1)

    # Text — dark, centered, word-wrapped
    c.setFillColor(CLR_ACT_TEXT)
    c.setFont(FONT_BOLD, FONT_SIZE_ACT)
    lines = _wrap_text(text, width - 14, FONT_BOLD, FONT_SIZE_ACT)
    line_height = FONT_SIZE_ACT + 2.5
    total_h = len(lines) * line_height
    start_y = y + total_h / 2 - FONT_SIZE_ACT
    for i, line in enumerate(lines):
        tw = _text_width(line, FONT_BOLD, FONT_SIZE_ACT)
        c.drawString(x - tw / 2, start_y - i * line_height, line)

    c.restoreState()


def _draw_decision_diamond(c: Canvas, x: float, y: float, text: str,
                           size: float = DECISION_SIZE):
    """Draws yellow diamond centred at (x, y) with black text."""
    c.saveState()
    half = size / 2

    # Diamond — no shadow, clean gold fill
    c.setStrokeColor(CLR_DEC_STROKE)
    c.setLineWidth(1.5)
    c.setFillColor(CLR_DEC_FILL)
    path_d = c.beginPath()
    path_d.moveTo(x, y + half)
    path_d.lineTo(x + half, y)
    path_d.lineTo(x, y - half)
    path_d.lineTo(x - half, y)
    path_d.close()
    c.drawPath(path_d, fill=1, stroke=1)

    # Text - centered inside diamond
    c.setFillColor(HexColor("#333333"))
    c.setFont(FONT_NAME, FONT_SIZE_DEC)
    inner_w = size * 0.58
    lines = _wrap_text(text, inner_w, FONT_NAME, FONT_SIZE_DEC)
    line_height = FONT_SIZE_DEC + 2
    total_h = len(lines) * line_height
    start_y = y + total_h / 2 - FONT_SIZE_DEC + 1
    for i, line in enumerate(lines):
        tw = _text_width(line, FONT_NAME, FONT_SIZE_DEC)
        c.drawString(x - tw / 2, start_y - i * line_height, line)

    c.restoreState()


def _draw_end_circle(c: Canvas, x: float, y: float, label: str):
    """Draws pink outline end circle centred at (x, y) with *label* below."""
    c.saveState()

    # Pink circle — matching reference (light fill, pink border)
    c.setFillColor(CLR_END_FILL)
    c.setStrokeColor(CLR_END_STROKE)
    c.setLineWidth(2.5)
    c.circle(x, y, CIRCLE_R, stroke=1, fill=1)

    # Label below
    if label:
        c.setFillColor(HexColor("#333333"))
        c.setFont(FONT_BOLD, FONT_SIZE_LABEL)
        lines = _wrap_text(label, ACTIVITY_W + 10, FONT_BOLD, FONT_SIZE_LABEL)
        for i, line in enumerate(lines):
            tw = _text_width(line, FONT_BOLD, FONT_SIZE_LABEL)
            c.drawString(x - tw / 2, y - CIRCLE_R - 13 - i * 10, line)
    c.restoreState()


# ---------------------------------------------------------------------------
# Arrow drawing with improved routing and curves
# ---------------------------------------------------------------------------

def _draw_arrowhead(c: Canvas, x: float, y: float, angle: float, size: float = ARROW_HEAD):
    c.saveState()
    c.setFillColor(CLR_ARROW)
    left_a = angle + math.pi * 0.82
    right_a = angle - math.pi * 0.82
    path = c.beginPath()
    path.moveTo(x, y)
    path.lineTo(x + size * math.cos(left_a), y + size * math.sin(left_a))
    path.lineTo(x + size * math.cos(right_a), y + size * math.sin(right_a))
    path.close()
    c.drawPath(path, fill=1, stroke=0)
    c.restoreState()


def _connection_points(node: dict, pos: Tuple[float, float], side: str) -> Tuple[float, float]:
    x, y = pos
    ntype = node["type"]

    if ntype in ("start", "end"):
        r = CIRCLE_R
        offsets = {"right": (r, 0), "left": (-r, 0), "top": (0, r), "bottom": (0, -r)}
    elif ntype == "decision":
        half = DECISION_SIZE / 2
        offsets = {"right": (half, 0), "left": (-half, 0), "top": (0, half), "bottom": (0, -half)}
    else:
        offsets = {
            "right": (ACTIVITY_W / 2, 0),
            "left": (-ACTIVITY_W / 2, 0),
            "top": (0, ACTIVITY_H / 2),
            "bottom": (0, -ACTIVITY_H / 2),
        }
    dx, dy = offsets.get(side, (0, 0))
    return (x + dx, y + dy)


def _draw_polyline_arrow(c: Canvas, points: List[Tuple[float, float]], label: str = ""):
    """Draw a polyline arrow through a list of points with rounded corners."""
    if len(points) < 2:
        return

    c.saveState()
    c.setStrokeColor(CLR_ARROW)
    c.setLineWidth(1.3)
    c.setLineCap(1)  # round
    c.setLineJoin(1)  # round

    # Draw line segments
    path = c.beginPath()
    path.moveTo(points[0][0], points[0][1])
    for px, py in points[1:]:
        path.lineTo(px, py)
    c.drawPath(path, fill=0, stroke=1)

    # Arrowhead at end
    lx, ly = points[-2]
    ex, ey = points[-1]
    angle = math.atan2(ey - ly, ex - lx)
    _draw_arrowhead(c, ex, ey, angle)

    # Label near the start of the first segment (close to the source node)
    if label:
        c.setFont(FONT_BOLD, FONT_SIZE_ARROW_LABEL)
        tw = _text_width(label, FONT_BOLD, FONT_SIZE_ARROW_LABEL)

        # Place label ~30% along the first segment, offset to avoid line
        t = 0.25
        mx = points[0][0] + (points[1][0] - points[0][0]) * t
        my = points[0][1] + (points[1][1] - points[0][1]) * t

        seg_dx = points[1][0] - points[0][0]
        seg_dy = points[1][1] - points[0][1]
        if abs(seg_dy) > abs(seg_dx):
            # Vertical segment — place label to the right
            lx_off = mx + 8
            ly_off = my - 4
        else:
            # Horizontal segment — place label above
            lx_off = mx - tw / 2
            ly_off = my + 6

        # White background pill
        c.setFillColor(CLR_LABEL_BG)
        c.roundRect(lx_off - 3, ly_off - 3, tw + 6, 12, 3, stroke=0, fill=1)

        # Coloured text
        is_nao = label.upper() in (u"N\u00C3O", "NAO")
        c.setFillColor(HexColor("#CC0000") if is_nao else HexColor("#007A00"))
        c.drawString(lx_off, ly_off, label)

    c.restoreState()


# ---------------------------------------------------------------------------
# Title / header
# ---------------------------------------------------------------------------

def _draw_title(c: Canvas, title: str):
    c.saveState()
    c.setFont(FONT_BOLD, FONT_SIZE_TITLE)
    c.setFillColor(CLR_TITLE)
    full = f"Fluxograma: {title}"
    tw = _text_width(full, FONT_BOLD, FONT_SIZE_TITLE)
    c.drawString((PAGE_W - tw) / 2, PAGE_H - 32, full)
    # Thin decorative line
    c.setStrokeColor(CLR_TITLE)
    c.setLineWidth(1)
    c.line(MARGIN_LEFT, PAGE_H - 38, PAGE_W - MARGIN_RIGHT, PAGE_H - 38)
    c.restoreState()


# ---------------------------------------------------------------------------
# Smart edge drawing
# ---------------------------------------------------------------------------

def _draw_edges(c: Canvas, nodes: list, edges: list, positions: dict):
    """Draw all edges with smart routing and clean arrow paths."""
    node_map = {n["id"]: n for n in nodes}

    for edge in edges:
        fid = edge["from_id"]
        tid = edge["to_id"]
        label = edge.get("label", "")

        if fid not in positions or tid not in positions:
            continue

        fx, fy = positions[fid]
        tx, ty = positions[tid]
        fn = node_map[fid]
        tn = node_map[tid]

        dx = tx - fx
        dy = ty - fy

        is_nao = label.upper() in (u"N\u00C3O", "NAO") if label else False
        is_decision_branch = fn["type"] == "decision" and label != ""

        if is_decision_branch and is_nao:
            # NAO always goes downward from the bottom of the diamond
            sx, sy = _connection_points(fn, (fx, fy), "bottom")
            ex, ey = _connection_points(tn, (tx, ty), "top")
            if abs(tx - fx) < 10:
                _draw_polyline_arrow(c, [(sx, sy), (ex, ey)], label)
            else:
                mid_y = min(sy, ey) + (sy - ey) * 0.3 if sy > ey else sy - 20
                _draw_polyline_arrow(c, [(sx, sy), (sx, mid_y), (ex, mid_y), (ex, ey)], label)

        elif is_decision_branch and not is_nao:
            # SIM: ALWAYS exits from the RIGHT side of the diamond
            sx, sy = _connection_points(fn, (fx, fy), "right")

            if dx > 0 and abs(dy) < DECISION_SIZE:
                # Target is to the right, same row — straight line
                ex, ey = _connection_points(tn, (tx, ty), "left")
                _draw_polyline_arrow(c, [(sx, sy), (ex, ey)], label)
            elif dx > 0:
                # Target is to the right, different row
                ex, ey = _connection_points(tn, (tx, ty), "left")
                mid_x = sx + 20
                _draw_polyline_arrow(c, [(sx, sy), (mid_x, sy), (mid_x, ey), (ex, ey)], label)
            else:
                # Target is to the left (wrapped to next row)
                # Route: right → down → left → down to target
                ex, ey = _connection_points(tn, (tx, ty), "top")
                # Go right a bit, then down to the row, then left to target
                extend_x = sx + 25
                mid_y = (sy + ey) / 2
                _draw_polyline_arrow(c, [
                    (sx, sy), (extend_x, sy), (extend_x, mid_y),
                    (ex, mid_y), (ex, ey)
                ], label)

        elif abs(dy) < max(ACTIVITY_H, DECISION_SIZE) * 0.5 and dx > 0:
            # Same row, going right
            sx, sy = _connection_points(fn, (fx, fy), "right")
            ex, ey = _connection_points(tn, (tx, ty), "left")
            _draw_polyline_arrow(c, [(sx, sy), (ex, ey)], label)

        elif dy < -10:
            # Going down to next row
            if dx < -50:
                # Wrapping back to the left — go down from bottom, then left
                sx, sy = _connection_points(fn, (fx, fy), "bottom")
                ex, ey = _connection_points(tn, (tx, ty), "top")
                mid_y = (sy + ey) / 2
                _draw_polyline_arrow(c, [(sx, sy), (sx, mid_y), (ex, mid_y), (ex, ey)], label)
            elif abs(dx) < 15:
                # Almost directly below
                sx, sy = _connection_points(fn, (fx, fy), "bottom")
                ex, ey = _connection_points(tn, (tx, ty), "top")
                _draw_polyline_arrow(c, [(sx, sy), (ex, ey)], label)
            else:
                # Diagonal routing
                sx, sy = _connection_points(fn, (fx, fy), "bottom")
                ex, ey = _connection_points(tn, (tx, ty), "left" if dx > 0 else "top")
                mid_y = (sy + ey) / 2
                _draw_polyline_arrow(c, [(sx, sy), (sx, mid_y), (ex, mid_y), (ex, ey)], label)

        elif dx < -10:
            # Going backwards (left) — loop-back arrow
            sx, sy = _connection_points(fn, (fx, fy), "top")
            ex, ey = _connection_points(tn, (tx, ty), "top")
            loop_y = max(fy, ty) + max(_element_height(fn), _element_height(tn)) / 2 + 25
            _draw_polyline_arrow(c, [(sx, sy), (sx, loop_y), (ex, loop_y), (ex, ey)], label)

        else:
            # General: right to left
            if dx > 0:
                sx, sy = _connection_points(fn, (fx, fy), "right")
                ex, ey = _connection_points(tn, (tx, ty), "left")
            else:
                sx, sy = _connection_points(fn, (fx, fy), "left")
                ex, ey = _connection_points(tn, (tx, ty), "right")

            if abs(sy - ey) < 5:
                _draw_polyline_arrow(c, [(sx, sy), (ex, ey)], label)
            else:
                mid_x = (sx + ex) / 2
                _draw_polyline_arrow(c, [(sx, sy), (mid_x, sy), (mid_x, ey), (ex, ey)], label)


# ---------------------------------------------------------------------------
# PNG conversion
# ---------------------------------------------------------------------------

def _pdf_to_png(pdf_path: str, png_path: str) -> bool:
    """Convert the first page of *pdf_path* to PNG."""
    try:
        import fitz  # type: ignore
        doc = fitz.open(pdf_path)
        page = doc[0]
        mat = fitz.Matrix(2.0, 2.0)
        pix = page.get_pixmap(matrix=mat)
        pix.save(png_path)
        doc.close()
        return True
    except ImportError:
        pass

    try:
        from pdf2image import convert_from_path  # type: ignore
        images = convert_from_path(pdf_path, dpi=200, first_page=1, last_page=1)
        if images:
            images[0].save(png_path, "PNG")
            return True
    except ImportError:
        pass

    try:
        from PIL import Image, ImageDraw  # type: ignore
        img = Image.new("RGB", (1190, 842), "white")
        draw = ImageDraw.Draw(img)
        draw.text((40, 400), "Fluxograma gerado - abra o PDF para visualizar.", fill="black")
        img.save(png_path, "PNG")
        return True
    except ImportError:
        pass

    return False


# ---------------------------------------------------------------------------
# Main public function
# ---------------------------------------------------------------------------

def gerar_fluxograma_bpmn(dados: dict, arquivo_saida: str) -> str:
    """
    Generate a BPMN-style flowchart PDF (and PNG preview).

    Args:
        dados: dict with keys ``nome_processo`` (str) and ``etapas`` (list).
        arquivo_saida: filename like ``"Fluxo_Admissao.pdf"``.

    Returns:
        Full path to the generated PDF, or empty string on error.
    """
    try:
        SAIDA_DIR.mkdir(parents=True, exist_ok=True)

        nome_processo = dados.get("nome_processo", "Processo")
        etapas = dados.get("etapas", [])
        if not etapas:
            print("[bpmn_generator] Nenhuma etapa fornecida.")
            return ""

        # --- Build graph ---
        nodes, edges = _build_flow_graph(etapas)

        # Update start label
        for n in nodes:
            if n["id"] == "start":
                n["label"] = nome_processo.upper()

        # Update end_final label
        fim_label = dados.get("fim_label", "")
        if not fim_label:
            fim_label = nome_processo.upper()
        for n in nodes:
            if n["id"] == "end_final":
                n["label"] = fim_label

        # --- Layout ---
        positions = _calculate_layout(nodes, edges)

        # --- Draw PDF ---
        pdf_path = str(SAIDA_DIR / arquivo_saida)
        c = Canvas(pdf_path, pagesize=landscape(A4))
        c.setTitle(f"Fluxograma - {nome_processo}")

        # Title
        _draw_title(c, nome_processo)

        # Draw edges first (below nodes)
        _draw_edges(c, nodes, edges, positions)

        # Draw nodes
        for node in nodes:
            nid = node["id"]
            if nid not in positions:
                continue
            x, y = positions[nid]
            ntype = node["type"]
            label = node["label"]

            if ntype == "start":
                _draw_start_circle(c, x, y, label)
            elif ntype == "activity":
                _draw_activity_box(c, x, y, label)
            elif ntype == "decision":
                _draw_decision_diamond(c, x, y, label)
            elif ntype == "end":
                _draw_end_circle(c, x, y, label)

        c.save()
        print(f"[bpmn_generator] PDF salvo em: {pdf_path}")

        return pdf_path

    except Exception as exc:
        print(f"[bpmn_generator] Erro ao gerar fluxograma: {exc}")
        traceback.print_exc()
        return ""


# ---------------------------------------------------------------------------
# CLI test
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    sample = {
        "nome_processo": u"Admiss\u00e3o de Colaboradores",
        "fim_label": "COLABORADOR CONTRATADO",
        "etapas": [
            {"titulo": "1. Aprovar candidato", "descricao": "Avaliar curriculo", "tipo": "atividade"},
            {"titulo": u"2. Cadastrar candidato no conv\u00eanio", "tipo": "atividade"},
            {"titulo": u"3. Solicitar documenta\u00e7\u00e3o no Conv\u00eanio", "tipo": "atividade"},
            {"titulo": u"4. Agendar exame admissional na empresa", "tipo": "atividade"},
            {"titulo": u"5. Conferir documenta\u00e7\u00e3o que est\u00e3o no Conv\u00eanio", "tipo": "atividade"},
            {"titulo": u"6. Documenta\u00e7\u00e3o completa e v\u00e1lida?", "tipo": u"decis\u00e3o",
             "pergunta": u"Documenta\u00e7\u00e3o completa e v\u00e1lida?",
             "caminho_sim": u"7. Enviar informa\u00e7\u00f5es para contabilidade",
             "caminho_nao": "Notificar candidato para ajuste",
             "nao_finaliza": True},
            {"titulo": u"7. Enviar informa\u00e7\u00f5es para contabilidade", "tipo": "atividade"},
            {"titulo": u"8. Consultar prazos / Datas de Entradas, Folha, Treinamento", "tipo": "atividade"},
            {"titulo": u"9. Aguardar resultado do exame admissional", "tipo": "atividade"},
            {"titulo": u"10. Enviar informa\u00e7\u00f5es do treinamento para o candidato", "tipo": "atividade"},
            {"titulo": u"11. Realizar onboarding do colaborador", "tipo": "atividade"},
            {"titulo": u"12. Enviar colaborador para assinatura digital no Convenis", "tipo": "atividade"},
            {"titulo": u"13. Efetiva\u00e7\u00e3o de contratos", "tipo": "atividade"},
        ],
    }

    result = gerar_fluxograma_bpmn(sample, u"Fluxo_Admiss\u00e3o_de_Colaboradores.pdf")
    if result:
        print(f"Sucesso: {result}")
    else:
        print("Falha ao gerar fluxograma.")

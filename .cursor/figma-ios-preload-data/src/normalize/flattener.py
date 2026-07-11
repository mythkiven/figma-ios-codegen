"""把 Figma REST API 嵌套树扁平化为 {node_id: normalized_node}。

执行流程：
  1. 递归遍历，按 schema 字段白名单收集
  2. 计算双坐标（绝对 + 相对父）
  3. 标注 iconfont / role
  4. 不删任何节点
"""

from __future__ import annotations

import math
from typing import Any

from .auto_layout import normalize_auto_layout
from .colors import normalize_paints
from .effects import normalize_effects
from .iconfont_detector import detect_iconfont, is_iconfont_library
from .role_tagger import tag_role
from .typography import normalize_font


def flatten(
    document: dict[str, Any],
) -> tuple[dict[str, dict[str, Any]], str]:
    """document = REST API 返回的 nodes[node_id].document。

    返回 (扁平节点字典, 根节点 id)
    """
    flat: dict[str, dict[str, Any]] = {}
    children_index: dict[str, list[str]] = {}

    root_id = document.get("id")
    if not root_id:
        raise ValueError("根节点缺少 id")

    _walk(document, parent_id=None, parent_abs=None, flat=flat, children_index=children_index)

    # 二次：标注 role + 给 iconfont 反查子节点颜色 / 旋转
    for nid, node in flat.items():
        node["children"] = children_index.get(nid, [])
        children_nodes = [flat[cid] for cid in node["children"] if cid in flat]

        if node.get("iconfont"):
            if "color" not in node["iconfont"]:
                color = _find_color_in_subtree(node, flat)
                if color:
                    node["iconfont"]["color"] = color
                    node["iconfont"]["color_from_descendant"] = True

            rotation = _resolve_iconfont_rotation(node, flat)
            if rotation is not None:
                node["iconfont"]["rotation"] = round(rotation, 2)

        role = tag_role(node, children_nodes)
        if role:
            node["_role"] = role

    return flat, root_id


def _resolve_iconfont_rotation(node: dict[str, Any], flat: dict[str, dict[str, Any]]) -> float | None:
    """iconfont 节点本身或其单一 VECTOR 后代的旋转角度。

    优先级：
      1. iconfont 节点自身 `rotation`
      2. 子树中第一个非零 rotation 的 VECTOR/BOOLEAN_OPERATION 节点
    返回 |deg|>=1 才视为有效旋转。
    """
    own = node.get("rotation")
    if own is not None and abs(own) >= 1:
        return float(own)

    from collections import deque
    queue = deque(node.get("children", []) or [])
    visited: set[str] = set()
    while queue:
        cid = queue.popleft()
        if cid in visited:
            continue
        visited.add(cid)
        child = flat.get(cid)
        if not child:
            continue
        if child.get("type") in ("VECTOR", "BOOLEAN_OPERATION", "INSTANCE"):
            r = child.get("rotation")
            if r is not None and abs(r) >= 1:
                return float(r)
        queue.extend(child.get("children", []) or [])
    return None


def _find_color_in_subtree(node: dict[str, Any], flat: dict[str, dict[str, Any]]) -> str | None:
    """BFS 搜子树第一个有 SOLID fill 的节点，返回其颜色。"""
    from collections import deque
    from .colors import first_solid_color

    queue = deque(node.get("children", []) or [])
    while queue:
        cid = queue.popleft()
        child = flat.get(cid)
        if not child:
            continue
        color = first_solid_color(child.get("fills") or [])
        if color:
            return color
        queue.extend(child.get("children", []) or [])
    return None


def _walk(
    raw: dict[str, Any],
    parent_id: str | None,
    parent_abs: dict[str, float] | None,
    flat: dict[str, dict[str, Any]],
    children_index: dict[str, list[str]],
) -> None:
    nid = raw.get("id")
    if not nid:
        return

    node = _normalize_node(raw, parent_id, parent_abs)
    flat[nid] = node

    new_parent_abs = node["frame"]["absolute"]

    if parent_id is not None:
        children_index.setdefault(parent_id, []).append(nid)

    for child in raw.get("children", []) or []:
        _walk(child, nid, new_parent_abs, flat, children_index)


def _normalize_node(
    raw: dict[str, Any],
    parent_id: str | None,
    parent_abs: dict[str, float] | None,
) -> dict[str, Any]:
    nid = raw["id"]
    name = raw.get("name", "")
    ntype = raw.get("type", "")

    bbox = raw.get("absoluteBoundingBox") or {}
    abs_x = float(bbox.get("x", 0) or 0)
    abs_y = float(bbox.get("y", 0) or 0)
    abs_w = float(bbox.get("width", 0) or 0)
    abs_h = float(bbox.get("height", 0) or 0)
    if math.isnan(abs_x):
        abs_x = 0
    if math.isnan(abs_y):
        abs_y = 0

    rel_x = abs_x - (parent_abs["x"] if parent_abs else 0)
    rel_y = abs_y - (parent_abs["y"] if parent_abs else 0)

    node: dict[str, Any] = {
        "id": nid,
        "name": name,
        "type": ntype,
        "parent_id": parent_id,
        "frame": {
            "absolute": {"x": _r(abs_x), "y": _r(abs_y), "w": _r(abs_w), "h": _r(abs_h)},
            "relative": {"x": _r(rel_x), "y": _r(rel_y)},
        },
    }

    fills = normalize_paints(raw.get("fills"))
    if fills:
        node["fills"] = fills

    strokes = normalize_paints(raw.get("strokes"))
    if strokes:
        node["strokes"] = strokes
        if raw.get("strokeWeight", 1.0) != 1.0:
            node["stroke_weight"] = raw["strokeWeight"]
        if raw.get("strokeAlign") and raw["strokeAlign"] != "INSIDE":
            node["stroke_align"] = raw["strokeAlign"]

    if raw.get("cornerRadius"):
        node["corner_radius"] = raw["cornerRadius"]
    if raw.get("rectangleCornerRadii"):
        radii = raw["rectangleCornerRadii"]
        if any(r != 0 for r in radii):
            node["corner_radii"] = radii

    opacity = raw.get("opacity")
    if opacity is not None and opacity < 1.0:
        node["opacity"] = opacity

    rotation = _extract_rotation(raw.get("relativeTransform"))
    if rotation is not None and abs(rotation) > 0.01:
        node["rotation"] = round(rotation, 2)

    effects = normalize_effects(raw.get("effects"))
    if effects:
        node["effects"] = effects

    blend = raw.get("blendMode")
    if blend and blend not in ("PASS_THROUGH", "NORMAL"):
        node["blend_mode"] = blend

    # VECTOR / BOOLEAN：保留精简路径，供阶段 2 判断「可绘制 vs 切图」
    if ntype in ("VECTOR", "BOOLEAN_OPERATION", "STAR", "LINE", "ELLIPSE", "REGULAR_POLYGON", "RECTANGLE"):
        fill_geo = raw.get("fillGeometry")
        stroke_geo = raw.get("strokeGeometry")
        if fill_geo or stroke_geo:
            geometry: dict[str, Any] = {}
            if fill_geo:
                geometry["fill_paths"] = [
                    {"data": g.get("data"), "winding_rule": g.get("windingRule")}
                    for g in fill_geo
                    if isinstance(g, dict) and g.get("data")
                ]
            if stroke_geo:
                geometry["stroke_paths"] = [
                    {"data": g.get("data"), "winding_rule": g.get("windingRule")}
                    for g in stroke_geo
                    if isinstance(g, dict) and g.get("data")
                ]
            if geometry.get("fill_paths") or geometry.get("stroke_paths"):
                node["vector_geometry"] = geometry

    if ntype == "TEXT":
        text = raw.get("characters", "")
        if text:
            node["text"] = text
        style = raw.get("style")
        if style:
            node["font"] = normalize_font(style)

    if ntype in ("FRAME", "INSTANCE", "COMPONENT", "COMPONENT_SET"):
        al = normalize_auto_layout(raw)
        if al:
            node["auto_layout"] = al

    if ntype == "INSTANCE":
        if raw.get("componentId"):
            node["component_id"] = raw["componentId"]
        overrides = raw.get("overrides")
        if overrides:
            node["overrides"] = [
                {"node_id": o.get("id"), "fields": o.get("overriddenFields", [])}
                for o in overrides
            ]

    export_settings = raw.get("exportSettings")
    if export_settings:
        node["export"] = {
            "is_export_asset": True,
            "settings": [
                {
                    "format": s.get("format", "PNG"),
                    "scale": (s.get("constraint") or {}).get("value", 1.0),
                    "suffix": s.get("suffix", ""),
                }
                for s in export_settings
            ],
        }

    icon = detect_iconfont(name, node.get("fills"))
    if icon:
        node["iconfont"] = icon
    elif is_iconfont_library(name):
        node["iconfont_library"] = True

    return node


def _extract_rotation(matrix: list[list[float]] | None) -> float | None:
    """从 relativeTransform 矩阵反算旋转角度（度）。"""
    if not matrix or len(matrix) < 2:
        return None
    try:
        a = matrix[0][0]
        b = matrix[1][0]
        rad = math.atan2(b, a)
        deg = math.degrees(rad)
        return deg
    except Exception:
        return None


def _r(v: float) -> float:
    """把浮点数微调成清爽的 2 位小数。"""
    return round(v, 2)

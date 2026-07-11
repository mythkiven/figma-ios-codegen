"""三层降级评论匹配。

Layer 1: bbox 命中 + 评分（节点越小、越接近评论坐标的得分越高）
Layer 2: 关键词加权（iconfont/color/rotation 等）
Layer 3: 最近邻兜底（bbox 全 miss 时找最近的语义节点）

输出每条评论：
- best_node_id
- candidates: top3 + 评分 + 原因
- confidence: high (top1 > top2 * 2) / medium / low / unmatched
"""

from __future__ import annotations

import math
from typing import Any

from .comment_parser import parse_comment


_SEMANTIC_TYPES = {"INSTANCE", "TEXT", "VECTOR", "RECTANGLE", "BOOLEAN_OPERATION"}


def match_all(
    comments: list[dict[str, Any]],
    nodes: dict[str, dict[str, Any]],
    safety_checker=None,
) -> dict[str, Any]:
    """对所有评论执行匹配。

    Args:
        comments: Figma REST API /comments 返回的原始评论列表
        nodes: 扁平节点字典
        safety_checker: 可选，函数 (message: str) -> (is_safe: bool, reason: str|None)
    """
    out_comments: dict[str, Any] = {}
    by_node: dict[str, list[str]] = {}
    unmatched: list[str] = []

    for raw in comments:
        cid = str(raw.get("id"))
        msg = raw.get("message", "")
        client_meta = raw.get("client_meta") or {}
        offset = client_meta.get("node_offset") or {}
        raw_node_id = client_meta.get("node_id") or ""
        if isinstance(raw_node_id, list):
            raw_node_id = raw_node_id[0] if raw_node_id else ""

        parsed = parse_comment(msg)
        is_safe, blocked_reason = (True, None)
        if safety_checker is not None:
            is_safe, blocked_reason = safety_checker(msg)

        comment_record = {
            "id": cid,
            "message": msg,
            "user": (raw.get("user") or {}).get("handle") or raw.get("user", "Unknown"),
            "created_at": raw.get("created_at"),
            "resolved": raw.get("resolved_at") is not None,
            "raw_node_id": raw_node_id,
            "offset": {"x": offset.get("x", 0), "y": offset.get("y", 0)} if offset else None,
            "parsed": parsed,
            "is_safe": is_safe,
            "blocked_reason": blocked_reason,
        }

        match = _match_one(comment_record, nodes)
        comment_record["match"] = match

        out_comments[cid] = comment_record

        best = match.get("best_node_id") if match else None
        if best:
            by_node.setdefault(best, []).append(cid)
        else:
            unmatched.append(cid)

    return {
        "comments": out_comments,
        "by_node": by_node,
        "unmatched": unmatched,
    }


def _absolute_comment_point(
    comment: dict[str, Any],
    nodes: dict[str, dict[str, Any]],
) -> tuple[float, float] | None:
    """把 client_meta.node_offset 换成与 frame.absolute 同一坐标系的点。

    Figma：node_offset 相对 client_meta.node_id 左上角。
    本包：nodes[*].frame.absolute 为文档/画板绝对坐标。
    → abs = anchor.absolute + offset；锚点不在包内时降级为 offset 原值。
    """
    offset = comment.get("offset")
    if not offset:
        return None
    ox = float(offset.get("x", 0) or 0)
    oy = float(offset.get("y", 0) or 0)
    raw_node_id = comment.get("raw_node_id") or ""
    if raw_node_id and raw_node_id in nodes:
        abs_frame = ((nodes[raw_node_id].get("frame") or {}).get("absolute")) or {}
        return ox + float(abs_frame.get("x", 0) or 0), oy + float(abs_frame.get("y", 0) or 0)
    return ox, oy


def _match_one(comment: dict[str, Any], nodes: dict[str, dict[str, Any]]) -> dict[str, Any]:
    point = _absolute_comment_point(comment, nodes)
    if point is None:
        return {"best_node_id": None, "confidence": "unmatched", "candidates": []}

    cx, cy = point
    comment["absolute_point"] = {"x": cx, "y": cy}
    raw_node_id = comment.get("raw_node_id")

    layer1 = _bbox_candidates(cx, cy, nodes, raw_node_id)
    boosted = _boost_by_keyword(comment, layer1, nodes)

    if boosted:
        boosted.sort(key=lambda c: -c["score"])
        candidates = boosted[:3]
    else:
        nearest = _nearest_fallback(cx, cy, nodes, raw_node_id, radius=80)
        candidates = nearest[:3]

    if not candidates:
        return {"best_node_id": None, "confidence": "unmatched", "candidates": []}

    best = candidates[0]
    confidence = _judge_confidence(best, candidates, comment, nodes)

    return {
        "best_node_id": best["node_id"],
        "confidence": confidence,
        "candidates": candidates,
    }


def _judge_confidence(
    best: dict[str, Any],
    candidates: list[dict[str, Any]],
    comment: dict[str, Any],
    nodes: dict[str, dict[str, Any]],
) -> str:
    """三档置信度判定。

    high：(top1 >= top2*2) 或 (单候选 + raw_node_id 命中画板 + 关键词 boost)
    medium：top1 >= top2*1.3 / 单候选 / 评论命中 iconfont 节点
    low：其它
    """
    reasons = best.get("reasons", []) or []
    keyword_boosted = any(
        r in reasons for r in (
            "iconfont_keyword_boost",
            "redirected_to_iconfont_ancestor",
            "has_color",
            "has_rotation",
        )
    )
    raw_in_scope = bool(comment.get("raw_node_id"))
    best_node = nodes.get(best["node_id"], {})
    role = best_node.get("_role") or {}

    if len(candidates) == 1:
        if keyword_boosted and raw_in_scope:
            return "high"
        return "medium"

    second = candidates[1]
    if best["score"] >= second["score"] * 2:
        return "high"

    # 关键词 boost 命中 + 是语义节点 → 提到 high
    if keyword_boosted and (role.get("is_iconfont") or best_node.get("type") in _SEMANTIC_TYPES):
        if best["score"] >= second["score"] * 1.5:
            return "high"

    if best["score"] >= second["score"] * 1.3:
        return "medium"

    return "low"


def _bbox_candidates(
    cx: float,
    cy: float,
    nodes: dict[str, dict[str, Any]],
    scope_node_id: str,
) -> list[dict[str, Any]]:
    """在 scope_node_id（通常是画板根）的子树内做 bbox 命中。"""
    in_scope = _collect_subtree(nodes, scope_node_id) if scope_node_id in nodes else set(nodes.keys())

    out: list[dict[str, Any]] = []
    for nid in in_scope:
        node = nodes.get(nid)
        if not node:
            continue
        bbox = (node.get("frame") or {}).get("absolute")
        if not bbox:
            continue
        x, y, w, h = bbox["x"], bbox["y"], bbox["w"], bbox["h"]
        if w <= 0 or h <= 0:
            continue
        if not (x <= cx <= x + w and y <= cy <= y + h):
            continue

        center_dist = math.hypot(cx - (x + w / 2), cy - (y + h / 2))
        area = w * h
        score = (1.0 / (area + 1)) * 1000 - center_dist * 0.001
        out.append(
            {
                "node_id": nid,
                "score": round(score, 4),
                "reasons": ["bbox_hit"],
                "_node_type": node.get("type"),
                "_node_name": node.get("name", ""),
            }
        )
    return out


def _boost_by_keyword(
    comment: dict[str, Any],
    candidates: list[dict[str, Any]],
    nodes: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    if not candidates:
        return []

    parsed = comment.get("parsed", {})
    tags = set(parsed.get("tags", []))

    for c in candidates:
        node = nodes.get(c["node_id"], {})
        role = node.get("_role", {}) or {}

        if "iconfont" in tags or "icon_correction" in tags:
            # 优先匹配 iconfont 节点本身；如果候选是 iconfont 内部子节点（VECTOR 等），改用其 iconfont 祖先
            if role.get("is_iconfont"):
                c["score"] *= 50
                c["reasons"].append("iconfont_keyword_boost")
            else:
                ancestor = _find_iconfont_ancestor(c["node_id"], nodes)
                if ancestor:
                    c["node_id"] = ancestor
                    c["score"] *= 50
                    c["reasons"].append("redirected_to_iconfont_ancestor")

        if "color" in tags or "color_correction" in tags:
            if node.get("fills") or node.get("strokes"):
                c["score"] *= 3
                c["reasons"].append("has_color")

        if "rotation" in tags:
            if node.get("rotation"):
                c["score"] *= 5
                c["reasons"].append("has_rotation")

        if c["_node_type"] in _SEMANTIC_TYPES:
            c["score"] *= 1.5
            c["reasons"].append("semantic_node")

    # 重定向后可能出现重复 node_id，去重保留最高分
    deduped: dict[str, dict[str, Any]] = {}
    for c in candidates:
        nid = c["node_id"]
        if nid not in deduped or c["score"] > deduped[nid]["score"]:
            deduped[nid] = c
    candidates = list(deduped.values())

    cleaned = []
    for c in candidates:
        c.pop("_node_type", None)
        c.pop("_node_name", None)
        cleaned.append(c)
    return cleaned


def _nearest_fallback(
    cx: float,
    cy: float,
    nodes: dict[str, dict[str, Any]],
    scope_node_id: str,
    radius: float = 80,
) -> list[dict[str, Any]]:
    in_scope = _collect_subtree(nodes, scope_node_id) if scope_node_id in nodes else set(nodes.keys())

    out: list[dict[str, Any]] = []
    for nid in in_scope:
        node = nodes.get(nid)
        if not node:
            continue
        if node.get("type") not in _SEMANTIC_TYPES:
            continue
        bbox = (node.get("frame") or {}).get("absolute")
        if not bbox:
            continue
        x, y, w, h = bbox["x"], bbox["y"], bbox["w"], bbox["h"]
        cx_n, cy_n = x + w / 2, y + h / 2
        dist = math.hypot(cx - cx_n, cy - cy_n)
        if dist > radius:
            continue
        score = max(0.0, (radius - dist) / radius)
        out.append(
            {
                "node_id": nid,
                "score": round(score, 4),
                "reasons": [f"nearest_neighbor_dist={round(dist,1)}"],
            }
        )
    out.sort(key=lambda c: -c["score"])
    return out


def _find_iconfont_ancestor(node_id: str, nodes: dict[str, dict[str, Any]]) -> str | None:
    """向上找最近的 is_iconfont 祖先。"""
    current = node_id
    visited = set()
    while current and current not in visited:
        visited.add(current)
        node = nodes.get(current)
        if not node:
            return None
        if (node.get("_role") or {}).get("is_iconfont"):
            return current
        current = node.get("parent_id")
    return None


def _collect_subtree(nodes: dict[str, dict[str, Any]], root_id: str) -> set[str]:
    result: set[str] = set()
    stack = [root_id]
    while stack:
        nid = stack.pop()
        if nid in result:
            continue
        result.add(nid)
        for cid in nodes.get(nid, {}).get("children", []) or []:
            stack.append(cid)
    return result

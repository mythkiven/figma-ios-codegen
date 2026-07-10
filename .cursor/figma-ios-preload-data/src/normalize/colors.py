"""Figma 颜色规范化为 rgba 字符串。"""

from __future__ import annotations

from typing import Any


def figma_color_to_rgba(color: dict[str, float], opacity: float | None = None) -> str:
    r = round(color.get("r", 0) * 255)
    g = round(color.get("g", 0) * 255)
    b = round(color.get("b", 0) * 255)
    a = color.get("a", 1.0)
    if opacity is not None:
        a = a * opacity
    a = round(a, 4)
    return f"rgba({r},{g},{b},{a})"


def normalize_paint(paint: dict[str, Any]) -> dict[str, Any] | None:
    """Figma fills/strokes 单项 → 标准 Paint 对象。失败返回 None。"""
    paint_type = paint.get("type")
    if paint_type is None:
        return None

    visible = paint.get("visible", True)
    if not visible:
        return None

    out: dict[str, Any] = {"type": paint_type}

    if paint_type == "SOLID":
        color = paint.get("color")
        if not color:
            return None
        out["color"] = figma_color_to_rgba(color, paint.get("opacity"))

    elif paint_type.startswith("GRADIENT_"):
        stops = paint.get("gradientStops", [])
        out["stops"] = [
            {
                "position": s.get("position", 0),
                "color": figma_color_to_rgba(s.get("color", {})),
            }
            for s in stops
        ]
        handles = paint.get("gradientHandlePositions", [])
        if len(handles) >= 2:
            out["direction"] = {
                "from": [handles[0].get("x", 0), handles[0].get("y", 0)],
                "to": [handles[1].get("x", 0), handles[1].get("y", 0)],
            }

    elif paint_type == "IMAGE":
        out["image_ref"] = paint.get("imageRef", "")
        scale_mode = paint.get("scaleMode", "FILL")
        out["scale_mode"] = scale_mode

    else:
        return None

    return out


def normalize_paints(paints: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    if not paints:
        return []
    result = []
    for p in paints:
        np = normalize_paint(p)
        if np is not None:
            result.append(np)
    return result


def first_solid_color(paints: list[dict[str, Any]]) -> str | None:
    """从规范化后的 paints 列表中取第一个 SOLID 的颜色。"""
    for p in paints:
        if p.get("type") == "SOLID" and "color" in p:
            return p["color"]
    return None

"""Figma 特效（阴影/模糊）规范化。"""

from __future__ import annotations

from typing import Any

from .colors import figma_color_to_rgba


def normalize_effects(effects: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    if not effects:
        return []

    result: list[dict[str, Any]] = []
    for e in effects:
        if not e.get("visible", True):
            continue

        kind = e.get("type")
        if kind not in ("DROP_SHADOW", "INNER_SHADOW", "LAYER_BLUR", "BACKGROUND_BLUR"):
            continue

        out: dict[str, Any] = {"type": kind}
        if "color" in e:
            out["color"] = figma_color_to_rgba(e["color"])
        if "offset" in e:
            offset = e["offset"]
            out["offset"] = {"x": offset.get("x", 0), "y": offset.get("y", 0)}
        if "radius" in e:
            out["radius"] = e["radius"]
        if "spread" in e:
            out["spread"] = e["spread"]
        result.append(out)

    return result

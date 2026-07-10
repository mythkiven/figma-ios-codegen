"""Auto Layout 字段规范化。"""

from __future__ import annotations

from typing import Any


def normalize_auto_layout(node: dict[str, Any]) -> dict[str, Any] | None:
    """从 Figma FRAME/INSTANCE 节点提取 Auto Layout 信息。

    Figma 没启用 Auto Layout 时 layoutMode 为 'NONE'（或不存在），返回 None。
    """
    mode = node.get("layoutMode", "NONE")
    if mode == "NONE":
        return None

    out: dict[str, Any] = {"mode": mode}

    if "primaryAxisAlignItems" in node:
        out["primary_axis_align"] = node["primaryAxisAlignItems"]
    if "counterAxisAlignItems" in node:
        out["counter_axis_align"] = node["counterAxisAlignItems"]
    if "itemSpacing" in node and node["itemSpacing"] != 0:
        out["item_spacing"] = node["itemSpacing"]

    padding = {}
    for key, target in [
        ("paddingTop", "top"),
        ("paddingRight", "right"),
        ("paddingBottom", "bottom"),
        ("paddingLeft", "left"),
    ]:
        v = node.get(key, 0)
        if v != 0:
            padding[target] = v
    if padding:
        out["padding"] = padding

    sizing = {}
    if "layoutSizingHorizontal" in node:
        sizing["horizontal"] = node["layoutSizingHorizontal"]
    if "layoutSizingVertical" in node:
        sizing["vertical"] = node["layoutSizingVertical"]
    if sizing:
        out["sizing"] = sizing

    if node.get("layoutWrap") and node["layoutWrap"] != "NO_WRAP":
        out["wrap"] = node["layoutWrap"]

    return out

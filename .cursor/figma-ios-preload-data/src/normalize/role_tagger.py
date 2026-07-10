"""节点角色标注 (_role)。

详见 DATA_PACKAGE_SCHEMA.md。
"""

from __future__ import annotations

from typing import Any


def tag_role(node: dict[str, Any], children_nodes: list[dict[str, Any]]) -> dict[str, bool]:
    role: dict[str, bool] = {}

    is_iconfont = bool(node.get("iconfont"))
    is_iconfont_library = bool(node.get("iconfont_library"))
    is_export_asset = bool(node.get("export", {}).get("settings"))

    if is_iconfont:
        role["is_iconfont"] = True
    if is_iconfont_library:
        role["is_iconfont_library"] = True
    if is_export_asset:
        role["is_export_asset"] = True

    # iconfont / 切图节点是"原子单元"，不再判透明壳子（阶段 2 必须保留它们整体）
    if is_iconfont or is_export_asset:
        return role

    has_visual = bool(
        node.get("fills")
        or node.get("strokes")
        or node.get("effects")
        or node.get("corner_radius")
        or (node.get("opacity") is not None and node["opacity"] < 1.0)
    )

    is_layout_container = bool(
        node.get("auto_layout") and node["auto_layout"].get("mode") in ("HORIZONTAL", "VERTICAL")
    )

    if not has_visual and not is_layout_container and node.get("type") in ("FRAME", "GROUP"):
        role["is_transparent_wrapper"] = True

    if (
        not has_visual
        and not is_layout_container
        and len(children_nodes) == 1
        and node.get("type") in ("FRAME", "GROUP")
    ):
        c = children_nodes[0]
        node_frame = node.get("frame", {}).get("absolute", {})
        c_frame = c.get("frame", {}).get("absolute", {})
        if (
            abs(node_frame.get("w", 0) - c_frame.get("w", 0)) < 1
            and abs(node_frame.get("h", 0) - c_frame.get("h", 0)) < 1
        ):
            role["is_single_child_wrapper"] = True

    if is_layout_container:
        role["is_layout_container"] = True

    return role

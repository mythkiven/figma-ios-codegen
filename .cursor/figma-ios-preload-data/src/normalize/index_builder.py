"""构建轻量索引。"""

from __future__ import annotations

from typing import Any


def build_index(nodes: dict[str, dict[str, Any]], root_id: str) -> dict[str, Any]:
    by_id: dict[str, dict[str, Any]] = {}
    by_type: dict[str, list[str]] = {}
    by_role: dict[str, list[str]] = {
        "iconfont": [],
        "iconfont_library": [],
        "transparent_wrapper": [],
        "single_child_wrapper": [],
        "layout_container": [],
        "export_asset": [],
        "list_container": [],
        "sticky_top": [],
        "sticky_bottom": [],
    }
    tree: dict[str, list[str]] = {}

    depths = _compute_depths(nodes, root_id)

    for nid, node in nodes.items():
        by_id[nid] = {
            "type": node.get("type"),
            "name": node.get("name"),
            "parent": node.get("parent_id"),
            "depth": depths.get(nid, -1),
        }

        ntype = node.get("type", "?")
        by_type.setdefault(ntype, []).append(nid)

        role = node.get("_role", {})
        if role.get("is_iconfont"):
            by_role["iconfont"].append(nid)
        if role.get("is_iconfont_library"):
            by_role["iconfont_library"].append(nid)
        if role.get("is_transparent_wrapper"):
            by_role["transparent_wrapper"].append(nid)
        if role.get("is_single_child_wrapper"):
            by_role["single_child_wrapper"].append(nid)
        if role.get("is_layout_container"):
            by_role["layout_container"].append(nid)
        if role.get("is_export_asset"):
            by_role["export_asset"].append(nid)
        if role.get("is_list_container"):
            by_role["list_container"].append(nid)
        if role.get("is_sticky_top"):
            by_role["sticky_top"].append(nid)
        if role.get("is_sticky_bottom"):
            by_role["sticky_bottom"].append(nid)

        children = node.get("children") or []
        if children:
            tree[nid] = list(children)

    return {
        "root_node_id": root_id,
        "by_id": by_id,
        "by_type": by_type,
        "by_role": by_role,
        "tree": tree,
    }


def _compute_depths(nodes: dict[str, dict[str, Any]], root_id: str) -> dict[str, int]:
    depths = {root_id: 0}
    stack = [(root_id, 0)]
    while stack:
        nid, d = stack.pop()
        for cid in nodes.get(nid, {}).get("children", []) or []:
            if cid in depths:
                continue
            depths[cid] = d + 1
            stack.append((cid, d + 1))
    return depths

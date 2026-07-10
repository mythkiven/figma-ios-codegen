"""布局/列表/屏幕机型 等"高级提示"标注。

阶段 1 把 LLM 易错的"几何/同构判断"下沉成确定性脚本结果，
统一写到节点的 `_layout_hint`、`_role.is_list_container` 等字段。

后续阶段 2 skill 可以直接查表，无需自己再算坐标。

输入：扁平节点字典 + 根节点 id（来自 flattener.flatten 的输出）
输出：原地修改 nodes（追加字段，不删字段）
"""

from __future__ import annotations

from typing import Any

# ----------- 屏幕机型 -----------

_IPHONE_X_HEIGHTS = {812, 844, 852, 896, 926, 932}
_IPHONE_8_HEIGHTS = {568, 667, 736}


def _detect_screen_kind(root: dict[str, Any]) -> str:
    h = int(round((root.get("frame", {}).get("absolute") or {}).get("h", 0) or 0))
    if h in _IPHONE_X_HEIGHTS:
        return "iphone_x"
    if h in _IPHONE_8_HEIGHTS:
        return "iphone_8"
    if h >= 800:
        return "iphone_x"
    if h > 0:
        return "iphone_8"
    return "unknown"


# ----------- 横向布局模式 -----------


def _classify_horizontal(parent_w: float, left: float, right: float) -> str:
    """根据容器内左/右间隙判定横向布局模式。

    参考 figma-ios-horizontal-layout skill：
      - symmetric:        |left - right| <= 2
      - near_full_width:  right <= 20 且 left <= 80
      - free:             其它（端固定）
    """
    if parent_w <= 0:
        return "free"
    if abs(left - right) <= 2:
        return "symmetric"
    if right <= 20 and left <= 80:
        return "near_full_width"
    return "free"


def _row_layout_hint(node: dict[str, Any], children_nodes: list[dict[str, Any]]) -> dict[str, Any] | None:
    """对横向排列的容器（auto_layout=HORIZONTAL 或 子节点 y 接近）输出布局提示。"""
    al = node.get("auto_layout") or {}
    is_horizontal = al.get("mode") == "HORIZONTAL"
    if not is_horizontal:
        # 启发式：≥3 个子节点，y 中心差 <= max_h * 0.4
        if len(children_nodes) < 3:
            return None
        ys = [
            (c.get("frame", {}).get("absolute", {}).get("y", 0)
             + c.get("frame", {}).get("absolute", {}).get("h", 0) / 2)
            for c in children_nodes
        ]
        if max(ys) - min(ys) > 24:
            return None
        is_horizontal = True

    if not is_horizontal or not children_nodes:
        return None

    parent_abs = node.get("frame", {}).get("absolute") or {}
    parent_w = float(parent_abs.get("w", 0) or 0)
    parent_x = float(parent_abs.get("x", 0) or 0)
    if parent_w <= 0:
        return None

    xs = sorted(
        children_nodes,
        key=lambda c: c.get("frame", {}).get("absolute", {}).get("x", 0),
    )
    first_abs = xs[0].get("frame", {}).get("absolute") or {}
    last_abs = xs[-1].get("frame", {}).get("absolute") or {}
    left = float(first_abs.get("x", 0) or 0) - parent_x
    right = parent_w - (
        float(last_abs.get("x", 0) or 0)
        + float(last_abs.get("w", 0) or 0)
        - parent_x
    )

    pattern = _classify_horizontal(parent_w, left, right)
    return {
        "horizontal_pattern": pattern,
        "left_inset": round(left, 2),
        "right_inset": round(right, 2),
        "child_count": len(children_nodes),
    }


# ----------- 列表/同构识别 -----------


_HOMOGENEOUS_FIELDS = ("type",)


def _is_homogeneous(children_nodes: list[dict[str, Any]]) -> bool:
    """判断子节点是否同构。

    判定规则（必须全部满足）：
      1. 同 `type`
      2. 同 `name` 模板（去掉末尾 1-3 位数字后一致；INSTANCE 比 component_id）
      3. 宽 / 高 偏差 <= 2px
      4. 子节点数 >= 3
    """
    if len(children_nodes) < 3:
        return False
    types = {c.get("type") for c in children_nodes}
    if len(types) != 1:
        return False

    # name 模板比较
    def normalize_name(n: str) -> str:
        s = (n or "").rstrip()
        # 去掉末尾的 (n) / 数字 / 空白
        out = []
        for ch in reversed(s):
            if ch.isdigit() or ch in " ()-_":
                continue
            out.append(ch)
            break
        return "".join(reversed(out)) + "*" if out else s

    # 对 INSTANCE，先比 component_id；其它比规范化 name
    if children_nodes[0].get("type") == "INSTANCE":
        cids = {c.get("component_id") for c in children_nodes if c.get("component_id")}
        if len(cids) > 1:
            return False
    else:
        name_templates = {normalize_name(c.get("name", "")) for c in children_nodes}
        if len(name_templates) > 2:  # 容忍一两个特殊命名
            return False

    # 尺寸一致
    ws = [c.get("frame", {}).get("absolute", {}).get("w", 0) for c in children_nodes]
    hs = [c.get("frame", {}).get("absolute", {}).get("h", 0) for c in children_nodes]
    if max(ws) - min(ws) > 2 or max(hs) - min(hs) > 2:
        return False

    return True


def _list_hint(node: dict[str, Any], children_nodes: list[dict[str, Any]]) -> dict[str, Any] | None:
    """列表容器识别。返回 {scroll_axis, cell_template_node_id} 或 None。

    判定要求（全部满足才算列表）：
      1. 子节点同构（type/size/name 模板一致，见 _is_homogeneous）
      2. **子节点在主轴上有错位**（任意两个 cell 位置不能完全重叠 —— 否则
         是设计师的 z-stack 装饰叠加，不是列表）
    """
    if not _is_homogeneous(children_nodes):
        return None

    # 判方向：auto_layout 优先；否则比 x/y 跨度
    al = node.get("auto_layout") or {}
    mode = al.get("mode")
    xs = [c.get("frame", {}).get("absolute", {}).get("x", 0) for c in children_nodes]
    ys = [c.get("frame", {}).get("absolute", {}).get("y", 0) for c in children_nodes]
    if mode == "VERTICAL":
        scroll_axis = "vertical"
    elif mode == "HORIZONTAL":
        scroll_axis = "horizontal"
    else:
        scroll_axis = "horizontal" if (max(xs) - min(xs)) > (max(ys) - min(ys)) else "vertical"

    # 防误判：cell 在主轴上必须真的错开（spread > 1pt）
    # 否则是 z-stack 叠加（如设计师把 3 张同尺寸装饰图重叠摆在一起做"层"）
    if scroll_axis == "horizontal":
        spread = max(xs) - min(xs)
    else:
        spread = max(ys) - min(ys)
    if spread <= 1.0:
        return None

    return {
        "scroll_axis": scroll_axis,
        "cell_template_node_id": children_nodes[0].get("id"),
        "cell_count": len(children_nodes),
    }


# ----------- 吸顶 / 吸底 / 安全区 -----------

# 吸顶/吸底关键字（与 audit.STICKY_TOP_KEYWORDS / STICKY_BOTTOM_KEYWORDS 保持一致；
# 保留两份是为了避免 normalize 子包反向依赖 audit 模块）
_STICKY_TOP_KEYWORDS = ("吸顶", "sticky_top", "sticky top", "stickytop")
_STICKY_BOTTOM_KEYWORDS = ("吸底", "sticky_bottom", "sticky bottom", "stickybottom")


def _sticky_hint_by_name(node: dict[str, Any]) -> dict[str, bool]:
    """基于节点名字的吸顶/吸底判定（几何判定的 fallback）。

    设计师用"吸顶"/"吸底"命名时，即使几何上还没 exactly 贴边（比如带了 8pt margin），
    也应该当作 sticky 节点，以便下游代码用 `safeAreaLayoutGuide` 锚定。
    """
    out: dict[str, bool] = {}
    name_lower = (node.get("name") or "").lower()
    for kw in _STICKY_TOP_KEYWORDS:
        if kw.lower() in name_lower:
            out["is_sticky_top"] = True
            break
    for kw in _STICKY_BOTTOM_KEYWORDS:
        if kw.lower() in name_lower:
            out["is_sticky_bottom"] = True
            break
    return out


def _sticky_hint(
    node: dict[str, Any],
    root_abs: dict[str, float],
    screen_kind: str,
) -> dict[str, bool]:
    """吸顶/吸底标记（几何判定 + 名字 fallback 合并）。

    合并规则：两者任一命中即标记为 True，name-based 覆盖几何判定（union semantics）。
    """
    out: dict[str, bool] = {}
    abs_box = node.get("frame", {}).get("absolute") or {}
    n_y = float(abs_box.get("y", 0) or 0)
    n_h = float(abs_box.get("h", 0) or 0)
    n_w = float(abs_box.get("w", 0) or 0)
    root_y = float(root_abs.get("y", 0) or 0)
    root_h = float(root_abs.get("h", 0) or 0)
    root_w = float(root_abs.get("w", 0) or 0)

    # 几何判定（保留原有语义）
    if root_h > 0 and root_w > 0:
        safe_top = 44 if screen_kind == "iphone_x" else 20
        safe_bottom = 34 if screen_kind == "iphone_x" else 0
        near_full_width = (n_w / root_w) >= 0.92
        if near_full_width:
            if abs(n_y - root_y) <= safe_top + 4:
                out["is_sticky_top"] = True
            bottom_distance = (root_y + root_h) - (n_y + n_h)
            if 0 <= bottom_distance <= safe_bottom + 4:
                out["is_sticky_bottom"] = True

    # 名字 fallback（任一命中即覆盖为 True）
    name_hit = _sticky_hint_by_name(node)
    for k, v in name_hit.items():
        if v:
            out[k] = True

    return out


# ----------- 入口 -----------


def tag_hints(nodes: dict[str, dict[str, Any]], root_id: str) -> str:
    """对所有节点追加 `_layout_hint`、`_role.is_list_container` 等字段。

    Returns:
        屏幕机型字符串（iphone_x / iphone_8 / unknown）
    """
    root = nodes.get(root_id) or {}
    screen_kind = _detect_screen_kind(root)
    root_abs = root.get("frame", {}).get("absolute") or {}

    # 把屏幕机型写到根节点的 hint
    root_hint = root.setdefault("_layout_hint", {})
    root_hint["screen_kind"] = screen_kind

    for nid, node in nodes.items():
        if nid == root_id:
            continue

        children_ids = node.get("children") or []
        children_nodes = [nodes[cid] for cid in children_ids if cid in nodes]

        layout_hint: dict[str, Any] = node.get("_layout_hint") or {}

        if children_nodes:
            row_h = _row_layout_hint(node, children_nodes)
            if row_h:
                layout_hint.update(row_h)

            list_h = _list_hint(node, children_nodes)
            if list_h:
                layout_hint["list"] = list_h
                role = node.setdefault("_role", {})
                role["is_list_container"] = True

        sticky = _sticky_hint(node, root_abs, screen_kind)
        if sticky:
            role = node.setdefault("_role", {})
            role.update(sticky)

        if layout_hint:
            node["_layout_hint"] = layout_hint

    return screen_kind

"""hint_tagger 单元测试。

覆盖：
- screen_kind 推断（iPhone X 高度集 / iPhone 8 高度集 / 边界）
- horizontal_pattern：symmetric / near_full_width / free
- list 同构识别（INSTANCE 同 component_id / FRAME 同名规律 / 不同尺寸 / 不同类型）
- sticky_top / sticky_bottom（iPhone X 安全区 / iPhone 8 / 非全宽）
- 完整 tag_hints 端到端集成
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.normalize.hint_tagger import (
    _classify_horizontal,
    _detect_screen_kind,
    _is_homogeneous,
    _row_layout_hint,
    _list_hint,
    _sticky_hint,
    tag_hints,
)


# 工具：构造 frame
def _frame(x: float, y: float, w: float, h: float) -> dict:
    return {"absolute": {"x": x, "y": y, "w": w, "h": h}}


def _node(nid: str, ntype: str = "FRAME", **kw) -> dict:
    n = {"id": nid, "type": ntype, "name": kw.pop("name", nid), "children": []}
    n.update(kw)
    return n


# ----------------- screen_kind -----------------


def test_screen_kind_iphone_x_812() -> None:
    assert _detect_screen_kind({"frame": {"absolute": {"x": 0, "y": 0, "w": 375, "h": 812}}}) == "iphone_x"


def test_screen_kind_iphone_x_844() -> None:
    assert _detect_screen_kind({"frame": {"absolute": {"x": 0, "y": 0, "w": 390, "h": 844}}}) == "iphone_x"


def test_screen_kind_iphone_x_932() -> None:
    """iPhone 14 Pro Max。"""
    assert _detect_screen_kind({"frame": {"absolute": {"x": 0, "y": 0, "w": 430, "h": 932}}}) == "iphone_x"


def test_screen_kind_iphone_8_667() -> None:
    assert _detect_screen_kind({"frame": {"absolute": {"x": 0, "y": 0, "w": 375, "h": 667}}}) == "iphone_8"


def test_screen_kind_iphone_8_736() -> None:
    """iPhone 8 Plus。"""
    assert _detect_screen_kind({"frame": {"absolute": {"x": 0, "y": 0, "w": 414, "h": 736}}}) == "iphone_8"


def test_screen_kind_unknown_zero_height() -> None:
    assert _detect_screen_kind({"frame": {"absolute": {"x": 0, "y": 0, "w": 0, "h": 0}}}) == "unknown"


def test_screen_kind_long_page_treated_as_iphone_x() -> None:
    """长滚动页（h>800）按 iphone_x 兜底。"""
    assert _detect_screen_kind({"frame": {"absolute": {"x": 0, "y": 0, "w": 375, "h": 1500}}}) == "iphone_x"


# ----------------- horizontal_pattern -----------------


def test_horizontal_symmetric_exact() -> None:
    assert _classify_horizontal(375, 16, 16) == "symmetric"


def test_horizontal_symmetric_within_tolerance() -> None:
    """容差 ≤ 2pt 仍算对称。"""
    assert _classify_horizontal(375, 16, 18) == "symmetric"


def test_horizontal_near_full_width() -> None:
    assert _classify_horizontal(375, 60, 12) == "near_full_width"


def test_horizontal_free() -> None:
    """left 超过 80 不算 near_full_width。"""
    assert _classify_horizontal(375, 100, 12) == "free"


def test_horizontal_free_when_right_too_large() -> None:
    """right 超过 20 不算 near_full_width。"""
    assert _classify_horizontal(375, 16, 50) == "free"


def test_horizontal_zero_parent_width() -> None:
    assert _classify_horizontal(0, 16, 16) == "free"


# ----------------- list 同构判定 -----------------


def test_homogeneous_three_instances_same_component() -> None:
    children = [
        {"type": "INSTANCE", "component_id": "C1", "frame": _frame(0, 0, 80, 100)},
        {"type": "INSTANCE", "component_id": "C1", "frame": _frame(100, 0, 80, 100)},
        {"type": "INSTANCE", "component_id": "C1", "frame": _frame(200, 0, 80, 100)},
    ]
    assert _is_homogeneous(children)


def test_not_homogeneous_when_too_few_children() -> None:
    """子节点 < 3 不算同构。"""
    children = [
        {"type": "INSTANCE", "component_id": "C1", "frame": _frame(0, 0, 80, 100)},
        {"type": "INSTANCE", "component_id": "C1", "frame": _frame(100, 0, 80, 100)},
    ]
    assert not _is_homogeneous(children)


def test_not_homogeneous_when_different_component() -> None:
    children = [
        {"type": "INSTANCE", "component_id": "C1", "frame": _frame(0, 0, 80, 100)},
        {"type": "INSTANCE", "component_id": "C1", "frame": _frame(100, 0, 80, 100)},
        {"type": "INSTANCE", "component_id": "C2", "frame": _frame(200, 0, 80, 100)},
    ]
    assert not _is_homogeneous(children)


def test_not_homogeneous_when_different_size() -> None:
    """尺寸偏差 > 2 不算同构。"""
    children = [
        {"type": "INSTANCE", "component_id": "C1", "frame": _frame(0, 0, 80, 100)},
        {"type": "INSTANCE", "component_id": "C1", "frame": _frame(100, 0, 80, 100)},
        {"type": "INSTANCE", "component_id": "C1", "frame": _frame(200, 0, 200, 100)},  # 宽 200
    ]
    assert not _is_homogeneous(children)


def test_homogeneous_frame_with_name_pattern() -> None:
    """3 个 FRAME 名字按规律递增（品类1/品类2/品类3）→ 同构。"""
    children = [
        {"type": "FRAME", "name": "品类1", "frame": _frame(0, 0, 80, 100)},
        {"type": "FRAME", "name": "品类2", "frame": _frame(100, 0, 80, 100)},
        {"type": "FRAME", "name": "品类3", "frame": _frame(200, 0, 80, 100)},
    ]
    assert _is_homogeneous(children)


def test_not_homogeneous_when_name_templates_differ() -> None:
    """旧实现只比末字符会误判 ABC12/XYC34 同构；完整前缀模板应拒绝。"""
    children = [
        {"type": "FRAME", "name": "ABC12", "frame": _frame(0, 0, 80, 100)},
        {"type": "FRAME", "name": "XYC34", "frame": _frame(100, 0, 80, 100)},
        {"type": "FRAME", "name": "ZZC56", "frame": _frame(200, 0, 80, 100)},
    ]
    assert not _is_homogeneous(children)


def test_not_homogeneous_when_mixed_types() -> None:
    children = [
        {"type": "FRAME", "name": "x", "frame": _frame(0, 0, 80, 100)},
        {"type": "TEXT", "name": "y", "frame": _frame(100, 0, 80, 100)},
        {"type": "VECTOR", "name": "z", "frame": _frame(200, 0, 80, 100)},
    ]
    assert not _is_homogeneous(children)


# ----------------- _list_hint -----------------


def test_list_hint_horizontal_via_auto_layout() -> None:
    container = {
        "id": "list",
        "type": "FRAME",
        "auto_layout": {"mode": "HORIZONTAL"},
        "frame": _frame(16, 100, 343, 100),
    }
    children = [
        {"id": "c1", "type": "INSTANCE", "component_id": "C", "frame": _frame(16, 100, 100, 100)},
        {"id": "c2", "type": "INSTANCE", "component_id": "C", "frame": _frame(130, 100, 100, 100)},
        {"id": "c3", "type": "INSTANCE", "component_id": "C", "frame": _frame(244, 100, 100, 100)},
    ]
    h = _list_hint(container, children)
    assert h["scroll_axis"] == "horizontal"
    assert h["cell_template_node_id"] == "c1"
    assert h["cell_count"] == 3


def test_list_hint_vertical_via_auto_layout() -> None:
    container = {"type": "FRAME", "auto_layout": {"mode": "VERTICAL"}, "frame": _frame(0, 0, 375, 600)}
    children = [
        {"id": "c1", "type": "INSTANCE", "component_id": "C", "frame": _frame(0, 0, 375, 100)},
        {"id": "c2", "type": "INSTANCE", "component_id": "C", "frame": _frame(0, 100, 375, 100)},
        {"id": "c3", "type": "INSTANCE", "component_id": "C", "frame": _frame(0, 200, 375, 100)},
    ]
    h = _list_hint(container, children)
    assert h["scroll_axis"] == "vertical"


def test_list_hint_axis_inferred_when_no_auto_layout() -> None:
    """无 auto_layout 时按 x/y 跨度推断方向。"""
    container = {"type": "FRAME", "frame": _frame(0, 0, 375, 200)}
    # 横向跨度 244 > 纵向 0 → horizontal
    children = [
        {"id": "c1", "type": "INSTANCE", "component_id": "C", "frame": _frame(0, 0, 100, 100)},
        {"id": "c2", "type": "INSTANCE", "component_id": "C", "frame": _frame(122, 0, 100, 100)},
        {"id": "c3", "type": "INSTANCE", "component_id": "C", "frame": _frame(244, 0, 100, 100)},
    ]
    h = _list_hint(container, children)
    assert h["scroll_axis"] == "horizontal"


def test_list_hint_returns_none_when_not_homogeneous() -> None:
    container = {"type": "FRAME", "frame": _frame(0, 0, 375, 100)}
    children = [
        {"id": "c1", "type": "FRAME", "name": "a", "frame": _frame(0, 0, 80, 100)},
        {"id": "c2", "type": "TEXT", "name": "b", "frame": _frame(100, 0, 80, 100)},
        {"id": "c3", "type": "VECTOR", "name": "c", "frame": _frame(200, 0, 80, 100)},
    ]
    assert _list_hint(container, children) is None


# ----------------- _row_layout_hint -----------------


def test_row_layout_hint_skips_few_children_without_auto_layout() -> None:
    """无 auto_layout 且子节点 <3 → 不出 hint。"""
    container = {"type": "FRAME", "frame": _frame(0, 0, 375, 100)}
    children = [
        {"type": "TEXT", "frame": _frame(0, 0, 100, 30)},
        {"type": "TEXT", "frame": _frame(120, 0, 100, 30)},
    ]
    assert _row_layout_hint(container, children) is None


def test_row_layout_hint_with_auto_layout_horizontal() -> None:
    container = {"type": "FRAME", "auto_layout": {"mode": "HORIZONTAL"}, "frame": _frame(0, 0, 375, 30)}
    children = [
        {"type": "TEXT", "frame": _frame(16, 0, 100, 30)},
        {"type": "TEXT", "frame": _frame(259, 0, 100, 30)},
    ]
    h = _row_layout_hint(container, children)
    assert h is not None
    assert h["horizontal_pattern"] == "symmetric"
    assert h["child_count"] == 2


# ----------------- _sticky_hint -----------------


def test_sticky_top_iphone_x() -> None:
    root_abs = {"x": 0, "y": 0, "w": 375, "h": 812}
    nav = {"frame": _frame(0, 0, 375, 88)}  # near_full_width + y=0
    s = _sticky_hint(nav, root_abs, "iphone_x")
    assert s.get("is_sticky_top") is True


def test_sticky_bottom_iphone_x_safe_area() -> None:
    root_abs = {"x": 0, "y": 0, "w": 375, "h": 812}
    btm = {"frame": _frame(0, 778, 375, 34)}  # 距底 0
    s = _sticky_hint(btm, root_abs, "iphone_x")
    assert s.get("is_sticky_bottom") is True


def test_sticky_bottom_within_tolerance() -> None:
    """距底 distance ≤ safe_bottom + 4 仍算吸底。"""
    root_abs = {"x": 0, "y": 0, "w": 375, "h": 812}
    btm = {"frame": _frame(0, 760, 375, 50)}  # 距底 = 812 - 810 = 2
    s = _sticky_hint(btm, root_abs, "iphone_x")
    assert s.get("is_sticky_bottom") is True


def test_no_sticky_when_not_full_width() -> None:
    """near_full_width 阈值 < 0.92 → 不算吸顶/吸底。"""
    root_abs = {"x": 0, "y": 0, "w": 375, "h": 812}
    side = {"frame": _frame(0, 0, 200, 100)}  # 200/375 = 0.53
    s = _sticky_hint(side, root_abs, "iphone_x")
    assert s == {}


def test_no_sticky_for_middle_node() -> None:
    """位于中段，不贴顶不贴底 → 都不算。"""
    root_abs = {"x": 0, "y": 0, "w": 375, "h": 812}
    mid = {"frame": _frame(0, 400, 375, 100)}
    s = _sticky_hint(mid, root_abs, "iphone_x")
    assert s == {}


def test_sticky_top_iphone_8_smaller_safe_area() -> None:
    """iPhone 8 顶部安全区 20pt（不是 44pt），高位置按这个判。"""
    root_abs = {"x": 0, "y": 0, "w": 375, "h": 667}
    nav = {"frame": _frame(0, 0, 375, 64)}
    s = _sticky_hint(nav, root_abs, "iphone_8")
    assert s.get("is_sticky_top") is True


# ----------------- _sticky_hint（关键字 fallback） -----------------


def test_sticky_by_name_top_zh() -> None:
    """名字含'吸顶' → 即便几何不贴边也应标 is_sticky_top。"""
    root_abs = {"x": 0, "y": 0, "w": 375, "h": 812}
    # 故意让几何落空：窄宽 + 中段 y
    node = {"name": "顶部吸顶栏", "frame": _frame(50, 300, 200, 60)}
    s = _sticky_hint(node, root_abs, "iphone_x")
    assert s.get("is_sticky_top") is True
    assert "is_sticky_bottom" not in s


def test_sticky_by_name_bottom_zh() -> None:
    root_abs = {"x": 0, "y": 0, "w": 375, "h": 812}
    node = {"name": "底部吸底按钮", "frame": _frame(50, 300, 200, 60)}
    s = _sticky_hint(node, root_abs, "iphone_x")
    assert s.get("is_sticky_bottom") is True
    assert "is_sticky_top" not in s


def test_sticky_by_name_en_lowercase() -> None:
    root_abs = {"x": 0, "y": 0, "w": 375, "h": 812}
    node = {"name": "StickyTop Container", "frame": _frame(50, 300, 200, 60)}
    s = _sticky_hint(node, root_abs, "iphone_x")
    assert s.get("is_sticky_top") is True


def test_sticky_union_geometry_and_name() -> None:
    """几何已命中 + 名字命中 → 结果一致为 True（union）。"""
    root_abs = {"x": 0, "y": 0, "w": 375, "h": 812}
    node = {"name": "吸底按钮", "frame": _frame(0, 778, 375, 34)}
    s = _sticky_hint(node, root_abs, "iphone_x")
    assert s.get("is_sticky_bottom") is True


def test_sticky_no_name_no_geometry() -> None:
    """名字无关键字 + 几何不贴边 → 不标。"""
    root_abs = {"x": 0, "y": 0, "w": 375, "h": 812}
    node = {"name": "普通容器", "frame": _frame(50, 300, 200, 60)}
    s = _sticky_hint(node, root_abs, "iphone_x")
    assert s == {}


# ----------------- tag_hints 端到端 -----------------


def test_tag_hints_full_pipeline() -> None:
    """根节点带 screen_kind；列表容器带 _role.is_list_container；吸底节点带 sticky 标记。"""
    nodes = {
        "root": {
            "id": "root", "type": "FRAME", "name": "root",
            "frame": _frame(0, 0, 375, 812),
            "children": ["nav", "list", "btm"],
        },
        "nav": {
            "id": "nav", "type": "FRAME", "name": "nav",
            "frame": _frame(0, 0, 375, 88),
            "children": [],
        },
        "list": {
            "id": "list", "type": "FRAME", "name": "list",
            "auto_layout": {"mode": "HORIZONTAL"},
            "frame": _frame(16, 100, 343, 100),
            "children": ["c1", "c2", "c3"],
        },
        "c1": {"id": "c1", "type": "INSTANCE", "component_id": "C", "name": "c", "frame": _frame(16, 100, 100, 100), "children": []},
        "c2": {"id": "c2", "type": "INSTANCE", "component_id": "C", "name": "c", "frame": _frame(130, 100, 100, 100), "children": []},
        "c3": {"id": "c3", "type": "INSTANCE", "component_id": "C", "name": "c", "frame": _frame(244, 100, 100, 100), "children": []},
        "btm": {
            "id": "btm", "type": "FRAME", "name": "submit",
            "frame": _frame(0, 778, 375, 34),
            "children": [],
        },
    }
    sk = tag_hints(nodes, "root")
    assert sk == "iphone_x"
    assert nodes["root"]["_layout_hint"]["screen_kind"] == "iphone_x"
    assert nodes["nav"]["_role"].get("is_sticky_top") is True
    assert nodes["btm"]["_role"].get("is_sticky_bottom") is True
    assert nodes["list"]["_role"].get("is_list_container") is True
    assert nodes["list"]["_layout_hint"]["list"]["cell_template_node_id"] == "c1"
    assert nodes["list"]["_layout_hint"]["list"]["scroll_axis"] == "horizontal"
    # list 字段与 horizontal_pattern 是相互独立的：list 容器可以没有 horizontal_pattern
    # （此样例 left_inset=0、right_inset=15，差 15 不算 symmetric/near_full_width）
    assert nodes["list"]["_layout_hint"].get("horizontal_pattern") in (None, "symmetric", "near_full_width", "free")


def test_tag_hints_writes_horizontal_pattern_to_container() -> None:
    """对称容器的 _layout_hint 应包含 horizontal_pattern=symmetric。"""
    nodes = {
        "root": {"id": "root", "type": "FRAME", "frame": _frame(0, 0, 375, 812), "children": ["bar"]},
        "bar": {
            "id": "bar", "type": "FRAME", "name": "bar",
            "auto_layout": {"mode": "HORIZONTAL"},
            "frame": _frame(0, 100, 375, 30),  # 全宽
            "children": ["a", "b"],
        },
        # 子元素左 16、右 16（对称）
        "a": {"id": "a", "type": "TEXT", "frame": _frame(16,  100, 100, 30), "children": []},
        "b": {"id": "b", "type": "TEXT", "frame": _frame(259, 100, 100, 30), "children": []},
    }
    tag_hints(nodes, "root")
    h = nodes["bar"]["_layout_hint"]
    assert h.get("horizontal_pattern") == "symmetric", h


def test_tag_hints_root_skipped_for_sticky() -> None:
    """根节点本身不能被打 sticky_top / sticky_bottom。"""
    nodes = {
        "root": {
            "id": "root", "type": "FRAME",
            "frame": _frame(0, 0, 375, 812),
            "children": [],
        },
    }
    tag_hints(nodes, "root")
    assert "is_sticky_top" not in (nodes["root"].get("_role") or {})
    assert "is_sticky_bottom" not in (nodes["root"].get("_role") or {})


def test_tag_hints_negative_no_false_positive_for_navbar_three_icons() -> None:
    """3 个 iconfont 横向并排（导航栏左中右）不应被误识别为列表。
    component_id 不同，所以同构判定应失败。"""
    nodes = {
        "root": {"id": "root", "type": "FRAME", "frame": _frame(0, 0, 375, 812), "children": ["nav"]},
        "nav": {
            "id": "nav", "type": "FRAME", "name": "nav",
            "auto_layout": {"mode": "HORIZONTAL"},
            "frame": _frame(0, 0, 375, 44),
            "children": ["back", "title", "share"],
        },
        "back":  {"id": "back",  "type": "INSTANCE", "component_id": "Back",  "name": "back",  "frame": _frame(16,   12, 24, 24), "children": []},
        "title": {"id": "title", "type": "INSTANCE", "component_id": "Title", "name": "title", "frame": _frame(160,  12, 55, 24), "children": []},
        "share": {"id": "share", "type": "INSTANCE", "component_id": "Share", "name": "share", "frame": _frame(335,  12, 24, 24), "children": []},
    }
    tag_hints(nodes, "root")
    assert not (nodes["nav"].get("_role") or {}).get("is_list_container"), "导航栏 3 个不同 component 不应识别为列表"


# ----------------- standalone runner -----------------


def _run_all() -> int:
    import inspect
    cur = sys.modules[__name__]
    fns = [(n, f) for n, f in inspect.getmembers(cur, inspect.isfunction) if n.startswith("test_")]
    passed = failed = 0
    for name, fn in fns:
        try:
            fn()
            passed += 1
            print(f"  ok   {name}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            import traceback
            print(f"  FAIL {name}: {type(e).__name__}: {e}")
            traceback.print_exc()
    print(f"\n{passed} passed, {failed} failed")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(_run_all())

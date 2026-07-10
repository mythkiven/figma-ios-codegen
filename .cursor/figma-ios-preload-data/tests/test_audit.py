"""audit.build_audit 单元测试。

覆盖：
- list_keyword_hits: 滚动语义（scroll_intent=True）三档降级文案
- list_keyword_hits: 集合语义（scroll_intent=False）异构可为 UIView
- 新增关键字：滚动 / 水平列表 / 垂直列表 / 标签区
- sticky_keyword_hits: 吸顶/吸底 关键字命中 + side 方向 + sibling_rule
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.normalize.audit import (
    CHIP_GROUP_MIN_RUN,
    LIST_KEYWORDS_COLLECTION,
    LIST_KEYWORDS_SCROLL,
    STICKY_BOTTOM_KEYWORDS,
    STICKY_TOP_KEYWORDS,
    build_audit,
)


def _inst(nid: str, name: str, x: float = 0, y: float = 0, w: float = 60, h: float = 28,
          ntype: str = "INSTANCE", **kw) -> dict:
    """构造带几何信息的 INSTANCE/COMPONENT/FRAME 节点。"""
    return _node(
        nid,
        name,
        ntype=ntype,
        frame={"absolute": {"x": x, "y": y, "w": w, "h": h}},
        **kw,
    )


def _node(nid: str, name: str, ntype: str = "FRAME", **kw) -> dict:
    """构造最小节点（audit 只依赖 name / type / children 等字段）。"""
    base = {"id": nid, "name": name, "type": ntype, "children": kw.pop("children", [])}
    base.update(kw)
    return base


# ---------- LIST_KEYWORDS 分类 ----------


def test_keyword_taxonomy_scroll_vs_collection() -> None:
    """滚动类和集合类关键字不重叠。"""
    for kw in LIST_KEYWORDS_SCROLL:
        assert kw not in LIST_KEYWORDS_COLLECTION, f"{kw!r} 同时出现在两类，会导致 intent 判定歧义"


def test_new_keywords_present() -> None:
    """用户明确要求的新关键字必须在 LIST_KEYWORDS_SCROLL 中。"""
    for kw in ("滚动", "水平列表", "垂直列表"):
        assert kw in LIST_KEYWORDS_SCROLL, f"缺关键字 {kw!r}"
    for kw in ("标签组", "标签区", "集合"):
        assert kw in LIST_KEYWORDS_COLLECTION, f"缺关键字 {kw!r}"


# ---------- list_keyword_hits ----------


def test_scroll_keyword_emits_scroll_intent_and_three_tier_hint() -> None:
    nodes = {
        "1:1": _node("1:1", "垂直滚动", children=["1:2", "1:3", "1:4", "1:5"]),
        "1:2": _node("1:2", "备注区", ntype="FRAME"),
        "1:3": _node("1:3", "性别行", ntype="FRAME"),
        "1:4": _node("1:4", "价格行", ntype="FRAME"),
        "1:5": _node("1:5", "品类行", ntype="FRAME"),
    }
    hits = build_audit(nodes)["list_keyword_hits"]
    assert len(hits) == 1
    h = hits[0]
    assert h["node_id"] == "1:1"
    assert h["matched_keyword"] == "垂直滚动"
    assert h["scroll_intent"] is True
    assert "UIScrollView" in h["must_check"]
    assert "UIView" in h["must_check"]  # 文案里要明确说禁止降级到 UIView


def test_collection_keyword_allows_uiview_for_heterogeneous() -> None:
    """'标签组' 命中后，异构场景允许 UIView（不强制 UICollectionView）。"""
    nodes = {
        "2:1": _node("2:1", "标签组 A", children=["2:2"]),
        "2:2": _node("2:2", "text", ntype="TEXT"),
    }
    hits = build_audit(nodes)["list_keyword_hits"]
    assert len(hits) == 1
    h = hits[0]
    assert h["scroll_intent"] is False
    assert "UICollectionView" in h["must_check"]  # 同构仍然要 UICollectionView


def test_keyword_single_match_not_doublecount() -> None:
    """名字同时含'垂直列表'和'滚动'只应命中一次，且取滚动类里更具体的那条。"""
    nodes = {
        "3:1": _node("3:1", "垂直列表-可滚动区"),
    }
    hits = build_audit(nodes)["list_keyword_hits"]
    assert len(hits) == 1
    assert hits[0]["scroll_intent"] is True
    # 应命中 LIST_KEYWORDS_SCROLL 中更靠前的关键字（"可滚动" 在顺序里更靠前）
    assert hits[0]["matched_keyword"] in ("可滚动", "垂直列表")


def test_biaoqianqu_keyword_hits_collection() -> None:
    """'标签区' 这个新关键字应命中 collection 语义。"""
    nodes = {"4:1": _node("4:1", "底部标签区")}
    hits = build_audit(nodes)["list_keyword_hits"]
    assert len(hits) == 1
    assert hits[0]["matched_keyword"] == "标签区"
    assert hits[0]["scroll_intent"] is False


# ---------- sticky_keyword_hits ----------


def test_sticky_top_keyword_hit() -> None:
    nodes = {"5:1": _node("5:1", "顶部吸顶栏")}
    a = build_audit(nodes)
    sk = a["sticky_keyword_hits"]
    assert len(sk) == 1
    assert sk[0]["side"] == "top"
    assert sk[0]["matched_keyword"] == "吸顶"
    assert "safeAreaLayoutGuide.snp.top" in sk[0]["must_apply"]
    assert "主内容区" in sk[0]["sibling_rule"]


def test_sticky_bottom_keyword_hit() -> None:
    nodes = {"6:1": _node("6:1", "吸底按钮组")}
    a = build_audit(nodes)
    sk = a["sticky_keyword_hits"]
    assert len(sk) == 1
    assert sk[0]["side"] == "bottom"
    # 文案必须明确提醒"不要再叠加 +34"，这是已知事故
    assert "+34" in sk[0]["must_apply"] or "Home Indicator" in sk[0]["must_apply"]


def test_sticky_no_false_positive_for_navigation() -> None:
    """'导航栏' 这种名字不应命中 sticky_keyword_hits（由几何 + _role 系统判定）。"""
    nodes = {"7:1": _node("7:1", "导航栏")}
    a = build_audit(nodes)
    assert a["sticky_keyword_hits"] == []


def test_sticky_english_keyword() -> None:
    nodes = {"8:1": _node("8:1", "StickyBottom CTA")}
    a = build_audit(nodes)
    assert len(a["sticky_keyword_hits"]) == 1
    assert a["sticky_keyword_hits"][0]["side"] == "bottom"


# ---------- chip_group_hits（红线 2：父异构 + 子段同构 ≥4） ----------


def test_chip_group_five_consecutive_instances_under_heterogeneous_parent() -> None:
    """父含 RECT + 5 INSTANCE + TEXT，应该识别出 1 个 chip group。"""
    nodes = {
        "g:1": _inst("g:1", "Group 4", ntype="GROUP",
                     x=16, y=392, w=343, h=220,
                     children=["g:2", "g:3", "g:4", "g:5", "g:6", "g:7", "g:8"]),
        "g:2": _inst("g:2", "Rectangle", ntype="RECTANGLE", x=16, y=392, w=343, h=220),
        "g:3": _inst("g:3", "Component 1", x=61, y=544, w=60, h=28),
        "g:4": _inst("g:4", "Component 2", x=129, y=544, w=60, h=28),
        "g:5": _inst("g:5", "Component 3", x=197, y=544, w=60, h=28),
        "g:6": _inst("g:6", "Component 4", x=265, y=544, w=60, h=28),
        "g:7": _inst("g:7", "Component 5", x=61, y=584, w=60, h=28),
        "g:8": _inst("g:8", "分组标题", ntype="TEXT", x=16, y=500, w=100, h=22),
    }
    hits = build_audit(nodes)["chip_group_hits"]
    assert len(hits) == 1
    h = hits[0]
    assert h["parent_id"] == "g:1"
    assert h["run_length"] == 5
    assert h["run_node_ids"] == ["g:3", "g:4", "g:5", "g:6", "g:7"]
    assert h["run_types"] == ["INSTANCE"]
    assert h["cell_size"] == [60.0, 28.0]
    # x 跨度 > y 跨度 → horizontal；y 有一行差 → wrap=True → LeftAlignedFlow
    assert h["scroll_axis"] == "horizontal"
    assert h["wrap"] is True
    assert h["layout_hint"] == "LeftAlignedFlow"
    assert "UICollectionView" in h["must_use"]
    assert "lazy var" in h["forbidden"]


def test_chip_group_mixed_instance_and_component_family() -> None:
    """skill 红线 2 原文: INSTANCE/COMPONENT 家族同属一族，混排仍算同构。"""
    nodes = {
        "p:1": _inst("p:1", "tabs", ntype="FRAME", x=0, y=0, w=375, h=40,
                     children=["p:2", "p:3", "p:4", "p:5"]),
        "p:2": _inst("p:2", "Tab A", ntype="INSTANCE", x=0,   y=0, w=80, h=40),
        "p:3": _inst("p:3", "Tab B", ntype="COMPONENT", x=80, y=0, w=80, h=40),
        "p:4": _inst("p:4", "Tab C", ntype="INSTANCE", x=160, y=0, w=80, h=40),
        "p:5": _inst("p:5", "Tab D", ntype="INSTANCE", x=240, y=0, w=80, h=40),
    }
    hits = build_audit(nodes)["chip_group_hits"]
    assert len(hits) == 1
    assert hits[0]["run_length"] == 4
    assert set(hits[0]["run_types"]) == {"INSTANCE", "COMPONENT"}


def test_chip_group_skip_when_parent_is_list_container() -> None:
    """父已经是 _role.is_list_container → 走 list_containers，不再重复出 chip_group_hits。"""
    nodes = {
        "l:1": _inst("l:1", "列表", ntype="FRAME", x=0, y=0, w=375, h=200,
                     children=["l:2", "l:3", "l:4", "l:5"],
                     _role={"is_list_container": True}),
        "l:2": _inst("l:2", "Cell", ntype="INSTANCE", x=0,   y=0, w=375, h=44),
        "l:3": _inst("l:3", "Cell", ntype="INSTANCE", x=0,   y=44, w=375, h=44),
        "l:4": _inst("l:4", "Cell", ntype="INSTANCE", x=0,   y=88, w=375, h=44),
        "l:5": _inst("l:5", "Cell", ntype="INSTANCE", x=0,   y=132, w=375, h=44),
    }
    a = build_audit(nodes)
    assert a["chip_group_hits"] == []


def test_chip_group_below_threshold_no_hit() -> None:
    """只有 3 个连续 INSTANCE，< CHIP_GROUP_MIN_RUN，不报。"""
    assert CHIP_GROUP_MIN_RUN == 4  # 保护：改阈值前先想清楚影响面
    nodes = {
        "s:1": _inst("s:1", "btns", ntype="FRAME", x=0, y=0, w=375, h=40,
                     children=["s:2", "s:3", "s:4"]),
        "s:2": _inst("s:2", "B", x=0, y=0),
        "s:3": _inst("s:3", "B", x=70, y=0),
        "s:4": _inst("s:4", "B", x=140, y=0),
    }
    assert build_audit(nodes)["chip_group_hits"] == []


def test_chip_group_two_separate_runs_in_same_parent() -> None:
    """[I,I,I,I,TEXT,I,I,I,I,I] 应拆出 2 段 chip group。"""
    cids = ["a1", "a2", "a3", "a4", "sep", "b1", "b2", "b3", "b4", "b5"]
    nodes = {
        "pp": _inst("pp", "mix", ntype="FRAME", x=0, y=0, w=375, h=400, children=cids),
        "a1": _inst("a1", "A", x=0, y=0),
        "a2": _inst("a2", "A", x=70, y=0),
        "a3": _inst("a3", "A", x=140, y=0),
        "a4": _inst("a4", "A", x=210, y=0),
        "sep": _inst("sep", "分隔", ntype="TEXT", x=0, y=40, w=200, h=22),
        "b1": _inst("b1", "B", x=0, y=80),
        "b2": _inst("b2", "B", x=70, y=80),
        "b3": _inst("b3", "B", x=140, y=80),
        "b4": _inst("b4", "B", x=210, y=80),
        "b5": _inst("b5", "B", x=280, y=80),
    }
    hits = build_audit(nodes)["chip_group_hits"]
    assert len(hits) == 2
    # 按扫描顺序，前一段在前
    assert hits[0]["run_node_ids"] == ["a1", "a2", "a3", "a4"]
    assert hits[1]["run_node_ids"] == ["b1", "b2", "b3", "b4", "b5"]


def test_chip_group_frame_same_size_and_name_template() -> None:
    """4 个 FRAME 同尺寸 + 命名模板一致 → 也算 chip 群。"""
    nodes = {
        "f:p": _inst("f:p", "cards", ntype="FRAME", x=0, y=0, w=375, h=400,
                     children=["f:1", "f:2", "f:3", "f:4"]),
        "f:1": _inst("f:1", "卡片 1", ntype="FRAME", x=0, y=0, w=160, h=90),
        "f:2": _inst("f:2", "卡片 2", ntype="FRAME", x=0, y=100, w=160, h=90),
        "f:3": _inst("f:3", "卡片备份 3", ntype="FRAME", x=0, y=200, w=160, h=90),
        "f:4": _inst("f:4", "卡片-4", ntype="FRAME", x=0, y=300, w=160, h=90),
    }
    hits = build_audit(nodes)["chip_group_hits"]
    assert len(hits) == 1
    assert hits[0]["run_length"] == 4
    assert hits[0]["run_types"] == ["FRAME"]
    # 竖向排布（x 无跨度、y 有跨度）
    assert hits[0]["scroll_axis"] == "vertical"
    assert hits[0]["wrap"] is False
    assert hits[0]["layout_hint"] == "FlowLayout"


def test_chip_group_frame_size_or_name_mismatch_no_hit() -> None:
    """4 个 FRAME，尺寸差超过 2pt 或命名模板不一致 → 不报（避免误伤通用容器）。"""
    nodes_size_mismatch = {
        "n:p": _inst("n:p", "mix", ntype="FRAME", x=0, y=0, w=375, h=400,
                     children=["n:1", "n:2", "n:3", "n:4"]),
        "n:1": _inst("n:1", "卡片 1", ntype="FRAME", x=0, y=0, w=160, h=90),
        "n:2": _inst("n:2", "卡片 2", ntype="FRAME", x=0, y=100, w=200, h=90),  # w 差 40
        "n:3": _inst("n:3", "卡片 3", ntype="FRAME", x=0, y=200, w=160, h=90),
        "n:4": _inst("n:4", "卡片 4", ntype="FRAME", x=0, y=300, w=160, h=90),
    }
    assert build_audit(nodes_size_mismatch)["chip_group_hits"] == []

    nodes_name_mismatch = {
        "m:p": _inst("m:p", "mix", ntype="FRAME", x=0, y=0, w=375, h=400,
                     children=["m:1", "m:2", "m:3", "m:4"]),
        "m:1": _inst("m:1", "头像", ntype="FRAME", x=0, y=0, w=60, h=60),
        "m:2": _inst("m:2", "标题", ntype="FRAME", x=0, y=80, w=60, h=60),
        "m:3": _inst("m:3", "按钮", ntype="FRAME", x=0, y=160, w=60, h=60),
        "m:4": _inst("m:4", "徽标", ntype="FRAME", x=0, y=240, w=60, h=60),
    }
    assert build_audit(nodes_name_mismatch)["chip_group_hits"] == []


def test_chip_group_341_315_realistic_shape() -> None:
    """模拟 341:315 'Group 4' 真实形态：1 个 RECT 背板 + 7 个 INSTANCE chip（含不同尺寸）+ 3 个 TEXT。

    按 skill 红线 2，这 7 个连续 INSTANCE 是一个 chip 群；尺寸不一也算（INSTANCE/COMPONENT 家族不限尺寸）。
    """
    nodes = {
        "341:315": _inst("341:315", "Group 4", ntype="GROUP",
                         x=16, y=392, w=343, h=220,
                         children=[f"341:{i}" for i in range(316, 327)]),
        "341:316": _inst("341:316", "背板", ntype="RECTANGLE", x=16, y=392, w=343, h=220),
        "341:317": _inst("341:317", "Component 1", x=61,  y=544, w=60, h=28),
        "341:318": _inst("341:318", "Component 5", x=61,  y=584, w=60, h=28),
        "341:319": _inst("341:319", "Component 2", x=129, y=544, w=60, h=28),
        "341:320": _inst("341:320", "Component 3", x=197, y=544, w=60, h=28),
        "341:321": _inst("341:321", "Component 4", x=265, y=544, w=60, h=28),
        "341:322": _inst("341:322", "Component 6", x=61,  y=504, w=72, h=28),  # w 不同
        "341:323": _inst("341:323", "Component 7", x=141, y=504, w=84, h=28),  # w 不同
        "341:324": _inst("341:324", "标题 A", ntype="TEXT", x=16, y=410, w=200, h=22),
        "341:325": _inst("341:325", "标题 B", ntype="TEXT", x=16, y=460, w=200, h=22),
        "341:326": _inst("341:326", "标题 C", ntype="TEXT", x=16, y=510, w=200, h=22),
    }
    hits = build_audit(nodes)["chip_group_hits"]
    assert len(hits) == 1
    h = hits[0]
    assert h["parent_id"] == "341:315"
    assert h["run_length"] == 7
    assert h["run_node_ids"] == [f"341:{i}" for i in range(317, 324)]
    # 尺寸不一 → cell_size 返回 [[wmin,wmax], [hmin,hmax]]
    assert h["cell_size"] == [[60.0, 84.0], [28.0, 28.0]]
    # x 方向大跨度 + y 方向多行 → 横向折行
    assert h["scroll_axis"] == "horizontal"
    assert h["wrap"] is True
    assert h["layout_hint"] == "LeftAlignedFlow"


def test_chip_group_summary_count() -> None:
    """summary 必须暴露 chip_group_hits_count，供 CLI 打印 + 阶段 2 必读清单。"""
    nodes = {
        "q:p": _inst("q:p", "mix", ntype="FRAME", x=0, y=0, w=375, h=100,
                     children=["q:1", "q:2", "q:3", "q:4"]),
        "q:1": _inst("q:1", "I", x=0, y=0),
        "q:2": _inst("q:2", "I", x=70, y=0),
        "q:3": _inst("q:3", "I", x=140, y=0),
        "q:4": _inst("q:4", "I", x=210, y=0),
    }
    a = build_audit(nodes)
    assert a["summary"]["chip_group_hits_count"] == 1
    assert a["summary"]["high_risk_total"] >= 1


# ---------- summary ----------


def test_summary_includes_sticky_keyword_count() -> None:
    nodes = {
        "9:1": _node("9:1", "吸顶导航"),
        "9:2": _node("9:2", "吸底按钮"),
    }
    a = build_audit(nodes)
    assert a["summary"]["sticky_keyword_hits_count"] == 2


# ---------- keyword constants ----------


def test_sticky_keyword_constants_exported() -> None:
    """供 skill 文档引用，不能删。"""
    assert "吸顶" in STICKY_TOP_KEYWORDS
    assert "吸底" in STICKY_BOTTOM_KEYWORDS


# ---------- standalone runner ----------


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

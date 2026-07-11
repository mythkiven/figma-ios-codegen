"""comment_matcher 单元测试。

覆盖：
- _bbox_candidates：命中/边缘/外/scope 限制
- _boost_by_keyword：iconfont 加权 50x、color 加权 3x、rotation 加权 5x、semantic 1.5x
- _find_iconfont_ancestor：从 VECTOR 子节点跳到 iconfont INSTANCE 父
- _judge_confidence：4 档判定全覆盖
- match_all：端到端集成（含 unmatched / 安全检查 / by_node 反向索引）
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.match.comment_matcher import (
    _bbox_candidates,
    _boost_by_keyword,
    _find_iconfont_ancestor,
    _judge_confidence,
    _nearest_fallback,
    match_all,
)


# 工具
def _frame(x: float, y: float, w: float, h: float) -> dict:
    return {"absolute": {"x": x, "y": y, "w": w, "h": h}}


# ----------------- _bbox_candidates -----------------


def test_bbox_hit_includes_node() -> None:
    nodes = {
        "root": {"id": "root", "type": "FRAME", "frame": _frame(0, 0, 375, 812), "children": ["a"]},
        "a":    {"id": "a",    "type": "INSTANCE", "frame": _frame(10, 10, 100, 100), "children": []},
    }
    out = _bbox_candidates(50, 50, nodes, "root")
    nids = {c["node_id"] for c in out}
    assert "a" in nids


def test_bbox_miss_excludes_node() -> None:
    nodes = {
        "root": {"id": "root", "type": "FRAME", "frame": _frame(0, 0, 375, 812), "children": ["a"]},
        "a":    {"id": "a",    "type": "INSTANCE", "frame": _frame(10, 10, 100, 100), "children": []},
    }
    out = _bbox_candidates(500, 500, nodes, "root")
    assert all(c["node_id"] != "a" for c in out)


def test_bbox_smaller_node_scores_higher() -> None:
    """小节点（面积小）得分高，便于优先匹配 iconfont 这种小元素。"""
    nodes = {
        "root":  {"id": "root", "type": "FRAME", "frame": _frame(0, 0, 1000, 1000), "children": ["big", "small"]},
        "big":   {"id": "big",   "type": "FRAME",    "frame": _frame(0, 0, 1000, 1000), "children": []},
        "small": {"id": "small", "type": "INSTANCE", "frame": _frame(40, 40, 24, 24),   "children": []},
    }
    out = {c["node_id"]: c["score"] for c in _bbox_candidates(50, 50, nodes, "root")}
    assert out["small"] > out["big"], out


def test_bbox_scope_limits_to_subtree() -> None:
    """评论 raw_node_id 指定画板时，bbox 只在该画板子树内匹配。"""
    nodes = {
        "page1": {"id": "page1", "type": "FRAME", "frame": _frame(0, 0, 375, 812), "children": ["a"]},
        "a":     {"id": "a",     "type": "INSTANCE", "parent_id": "page1",
                  "frame": _frame(0, 0, 100, 100), "children": []},
        "page2": {"id": "page2", "type": "FRAME", "frame": _frame(0, 0, 375, 812), "children": ["b"]},
        "b":     {"id": "b",     "type": "INSTANCE", "parent_id": "page2",
                  "frame": _frame(0, 0, 100, 100), "children": []},
    }
    out = {c["node_id"] for c in _bbox_candidates(50, 50, nodes, "page1")}
    assert "a" in out
    assert "b" not in out, "scope 应该只覆盖 page1 子树"


# ----------------- _boost_by_keyword -----------------


def _candidate(nid: str, score: float, ntype: str = "INSTANCE", name: str = "") -> dict:
    return {
        "node_id": nid,
        "score": score,
        "reasons": ["bbox_hit"],
        "_node_type": ntype,
        "_node_name": name,
    }


def test_boost_iconfont_keyword_50x() -> None:
    """iconfont/icon_correction tag 命中时，is_iconfont 节点得 50x 加权。"""
    nodes = {
        "n1": {"id": "n1", "_role": {"is_iconfont": True}},
        "n2": {"id": "n2", "_role": {}},
    }
    cands = [_candidate("n1", 1.0), _candidate("n2", 5.0)]
    comment = {"parsed": {"tags": ["iconfont"]}}
    out = _boost_by_keyword(comment, cands, nodes)
    by_id = {c["node_id"]: c for c in out}
    assert by_id["n1"]["score"] == 50.0 * 1.5  # 50x iconfont + 1.5x semantic INSTANCE
    assert "iconfont_keyword_boost" in by_id["n1"]["reasons"]


def test_boost_redirects_to_iconfont_ancestor() -> None:
    """评论命中 VECTOR 子节点，但 tag 含 iconfont → 应回跳到 iconfont 祖先。"""
    nodes = {
        "icon":  {"id": "icon",  "type": "INSTANCE", "_role": {"is_iconfont": True},
                  "parent_id": None, "children": ["v"]},
        "v":     {"id": "v",     "type": "VECTOR",   "_role": {}, "parent_id": "icon", "children": []},
    }
    cands = [_candidate("v", 1.0, ntype="VECTOR")]
    comment = {"parsed": {"tags": ["iconfont"]}}
    out = _boost_by_keyword(comment, cands, nodes)
    nids = {c["node_id"] for c in out}
    assert "icon" in nids, f"应重定向到 iconfont 父节点 icon；实际 {nids}"


def test_boost_color_3x_when_node_has_fills() -> None:
    nodes = {
        "n1": {"id": "n1", "_role": {}, "fills": [{"type": "SOLID"}]},
    }
    cands = [_candidate("n1", 2.0, ntype="RECTANGLE")]
    comment = {"parsed": {"tags": ["color"]}}
    out = _boost_by_keyword(comment, cands, nodes)
    # 期待：3x color * 1.5x semantic = 4.5x → 9.0
    assert out[0]["score"] == 2.0 * 3 * 1.5
    assert "has_color" in out[0]["reasons"]


def test_boost_rotation_5x_when_node_has_rotation() -> None:
    nodes = {
        "n1": {"id": "n1", "_role": {}, "rotation": 90},
    }
    cands = [_candidate("n1", 2.0, ntype="VECTOR")]
    comment = {"parsed": {"tags": ["rotation"]}}
    out = _boost_by_keyword(comment, cands, nodes)
    assert out[0]["score"] == 2.0 * 5 * 1.5  # rotation + semantic
    assert "has_rotation" in out[0]["reasons"]


def test_boost_semantic_node_1_5x() -> None:
    """语义节点（INSTANCE/TEXT/VECTOR/RECTANGLE/BOOLEAN_OPERATION）得 1.5x。"""
    nodes = {"n1": {"id": "n1", "_role": {}}, "n2": {"id": "n2", "_role": {}}}
    cands = [_candidate("n1", 2.0, ntype="TEXT"), _candidate("n2", 2.0, ntype="FRAME")]
    out = {c["node_id"]: c for c in _boost_by_keyword({"parsed": {"tags": []}}, cands, nodes)}
    assert out["n1"]["score"] == 2.0 * 1.5
    assert out["n2"]["score"] == 2.0  # FRAME 不是 semantic，不加权


def test_boost_dedup_keeps_highest_score() -> None:
    """重定向后多个候选指向同一个父节点 → 只保留最高分。"""
    nodes = {
        "icon": {"id": "icon", "type": "INSTANCE", "_role": {"is_iconfont": True}, "parent_id": None, "children": ["v1", "v2"]},
        "v1":   {"id": "v1", "type": "VECTOR", "_role": {}, "parent_id": "icon", "children": []},
        "v2":   {"id": "v2", "type": "VECTOR", "_role": {}, "parent_id": "icon", "children": []},
    }
    cands = [_candidate("v1", 1.0, ntype="VECTOR"), _candidate("v2", 5.0, ntype="VECTOR")]
    out = _boost_by_keyword({"parsed": {"tags": ["iconfont"]}}, cands, nodes)
    icon_cands = [c for c in out if c["node_id"] == "icon"]
    assert len(icon_cands) == 1
    # v2 分数高（5.0 → boost 后），应保留
    assert icon_cands[0]["score"] >= 5.0 * 50


# ----------------- _find_iconfont_ancestor -----------------


def test_find_iconfont_ancestor_one_level() -> None:
    nodes = {
        "icon": {"_role": {"is_iconfont": True}, "parent_id": None},
        "v":    {"_role": {}, "parent_id": "icon"},
    }
    assert _find_iconfont_ancestor("v", nodes) == "icon"


def test_find_iconfont_ancestor_multi_level() -> None:
    nodes = {
        "root": {"_role": {}, "parent_id": None},
        "icon": {"_role": {"is_iconfont": True}, "parent_id": "root"},
        "g":    {"_role": {}, "parent_id": "icon"},
        "v":    {"_role": {}, "parent_id": "g"},
    }
    assert _find_iconfont_ancestor("v", nodes) == "icon"


def test_find_iconfont_ancestor_not_found() -> None:
    nodes = {
        "root": {"_role": {}, "parent_id": None},
        "frame": {"_role": {}, "parent_id": "root"},
        "v":    {"_role": {}, "parent_id": "frame"},
    }
    assert _find_iconfont_ancestor("v", nodes) is None


def test_find_iconfont_ancestor_self() -> None:
    nodes = {"icon": {"_role": {"is_iconfont": True}, "parent_id": None}}
    assert _find_iconfont_ancestor("icon", nodes) == "icon"


def test_find_iconfont_ancestor_handles_orphan() -> None:
    """parent_id 指向不存在的节点 → 不死循环，返回 None。"""
    nodes = {"v": {"_role": {}, "parent_id": "ghost"}}
    assert _find_iconfont_ancestor("v", nodes) is None


# ----------------- _judge_confidence -----------------


def test_confidence_unmatched_when_no_candidates_handled_outside() -> None:
    """空 candidates 列表是匹配前置阶段处理，judge 不会被调用。这里仅确认空 reasons 不崩。"""
    best = {"node_id": "n1", "score": 1.0, "reasons": []}
    res = _judge_confidence(best, [best, {"node_id": "n2", "score": 0.5, "reasons": []}],
                            {"raw_node_id": ""}, {"n1": {}, "n2": {}})
    assert res in ("high", "medium", "low")


def test_confidence_high_top1_double_top2() -> None:
    best = {"node_id": "n1", "score": 100, "reasons": []}
    second = {"node_id": "n2", "score": 30, "reasons": []}
    res = _judge_confidence(best, [best, second], {"raw_node_id": "1:280"}, {"n1": {}, "n2": {}})
    assert res == "high"


def test_confidence_medium_top1_1_3x_top2() -> None:
    best = {"node_id": "n1", "score": 13, "reasons": []}
    second = {"node_id": "n2", "score": 10, "reasons": []}
    res = _judge_confidence(best, [best, second], {"raw_node_id": "1:280"}, {"n1": {}, "n2": {}})
    assert res == "medium"


def test_confidence_low_close_scores() -> None:
    best = {"node_id": "n1", "score": 11, "reasons": []}
    second = {"node_id": "n2", "score": 10, "reasons": []}
    res = _judge_confidence(best, [best, second], {"raw_node_id": "1:280"}, {"n1": {}, "n2": {}})
    assert res == "low"


def test_confidence_high_when_keyword_boost_and_iconfont_role_15x() -> None:
    """关键词 boost + iconfont role + 1.5x 倍率 → high。"""
    best = {"node_id": "n1", "score": 30, "reasons": ["iconfont_keyword_boost"]}
    second = {"node_id": "n2", "score": 19, "reasons": []}
    nodes = {"n1": {"_role": {"is_iconfont": True}}, "n2": {}}
    res = _judge_confidence(best, [best, second], {"raw_node_id": "1:280"}, nodes)
    assert res == "high"


def test_confidence_medium_single_candidate() -> None:
    best = {"node_id": "n1", "score": 1.0, "reasons": ["bbox_hit"]}
    res = _judge_confidence(best, [best], {"raw_node_id": "1:280"}, {"n1": {}})
    assert res == "medium"


def test_confidence_high_single_candidate_with_keyword_and_scope() -> None:
    """单候选 + keyword boost + raw_node_id 在 scope → high。"""
    best = {"node_id": "n1", "score": 50, "reasons": ["iconfont_keyword_boost"]}
    nodes = {"n1": {"_role": {"is_iconfont": True}}}
    res = _judge_confidence(best, [best], {"raw_node_id": "1:280"}, nodes)
    assert res == "high"


def test_confidence_medium_single_candidate_no_scope() -> None:
    best = {"node_id": "n1", "score": 50, "reasons": ["iconfont_keyword_boost"]}
    res = _judge_confidence(best, [best], {"raw_node_id": ""}, {"n1": {"_role": {"is_iconfont": True}}})
    assert res == "medium"


# ----------------- _nearest_fallback -----------------


def test_nearest_fallback_picks_within_radius() -> None:
    nodes = {
        "n1": {"id": "n1", "type": "INSTANCE", "frame": _frame(40, 40, 20, 20)},
        "n2": {"id": "n2", "type": "INSTANCE", "frame": _frame(200, 200, 20, 20)},
    }
    out = _nearest_fallback(50, 50, nodes, "", radius=80)
    nids = {c["node_id"] for c in out}
    assert "n1" in nids
    assert "n2" not in nids


def test_nearest_fallback_skips_non_semantic() -> None:
    nodes = {
        "frame": {"id": "frame", "type": "FRAME", "frame": _frame(40, 40, 20, 20)},
    }
    out = _nearest_fallback(50, 50, nodes, "", radius=80)
    assert out == []


# ----------------- match_all 端到端 -----------------


def _comment(cid: str, msg: str, x: float, y: float, raw_node_id: str = "root") -> dict:
    return {
        "id": cid,
        "message": msg,
        "user": {"handle": "tester"},
        "created_at": "2026-04-20T00:00:00Z",
        "resolved_at": None,
        "client_meta": {
            "node_id": raw_node_id,
            "node_offset": {"x": x, "y": y},
        },
    }


def _build_simple_design() -> dict:
    """测试场景：1 个画板 + 1 个 iconfont（含 1 个 VECTOR 子节点）+ 1 个 TEXT。"""
    return {
        "root": {"id": "root", "type": "FRAME", "frame": _frame(0, 0, 375, 812),
                 "parent_id": None, "children": ["icon", "txt"]},
        "icon": {"id": "icon", "type": "INSTANCE", "_role": {"is_iconfont": True},
                 "frame": _frame(16, 50, 24, 24), "parent_id": "root", "children": ["v"]},
        "v":    {"id": "v", "type": "VECTOR", "_role": {},
                 "frame": _frame(18, 52, 20, 20), "parent_id": "icon", "children": []},
        "txt":  {"id": "txt", "type": "TEXT",
                 "frame": _frame(50, 100, 100, 30), "parent_id": "root", "children": []},
    }


def test_match_all_iconfont_correction_flow() -> None:
    """评论坐标在 VECTOR 上、消息含 iconfont → 应回跳到 iconfont 父节点。"""
    nodes = _build_simple_design()
    comments = [_comment("c1", "应该用 icon_close_24", 28, 62)]
    res = match_all(comments, nodes)

    rec = res["comments"]["c1"]
    assert rec["match"]["best_node_id"] == "icon", rec["match"]
    assert "icon" in res["by_node"]
    assert "c1" in res["by_node"]["icon"]
    # parsed 已注入
    assert rec["parsed"]["iconfont_name"] == "icon_close_24"
    assert "iconfont" in rec["parsed"]["tags"]


def test_match_all_text_comment_picks_text_node() -> None:
    nodes = _build_simple_design()
    comments = [_comment("c1", "字体改大", 80, 110)]
    res = match_all(comments, nodes)
    assert res["comments"]["c1"]["match"]["best_node_id"] == "txt"


def test_match_all_unmatched_when_no_offset() -> None:
    """评论没坐标 → unmatched。"""
    nodes = _build_simple_design()
    comments = [{
        "id": "c1", "message": "全局评论",
        "user": {"handle": "x"}, "created_at": "2026-04-20T00:00:00Z",
        "resolved_at": None, "client_meta": {},
    }]
    res = match_all(comments, nodes)
    assert res["comments"]["c1"]["match"]["best_node_id"] is None
    assert res["comments"]["c1"]["match"]["confidence"] == "unmatched"
    assert "c1" in res["unmatched"]


def test_match_all_safety_checker_blocks_message() -> None:
    """safety_checker 标记 is_safe=False 时，仍走匹配；记录 blocked_reason。"""
    nodes = _build_simple_design()
    comments = [_comment("c1", "字体改大", 80, 110)]

    def checker(msg: str):
        return False, "contains_blocked_keyword"

    res = match_all(comments, nodes, safety_checker=checker)
    rec = res["comments"]["c1"]
    assert rec["is_safe"] is False
    assert rec["blocked_reason"] == "contains_blocked_keyword"


def test_match_all_far_away_falls_back_to_nearest() -> None:
    """评论钉在 txt 上：offset 相对 txt，bbox 外但在最近半径内 → nearest_fallback。"""
    nodes = _build_simple_design()
    # txt absolute=(50,100,100,30)；相对 offset (110,15) → abs (160,115)
    # 距中心 (100,115) = 60 < 80
    comments = [_comment("c1", "随便的评论", 110, 15, raw_node_id="txt")]
    res = match_all(comments, nodes)
    rec = res["comments"]["c1"]
    assert rec["match"]["best_node_id"] == "txt"
    assert rec["absolute_point"] == {"x": 160.0, "y": 115.0}
    reasons = rec["match"]["candidates"][0]["reasons"]
    assert any("nearest_neighbor" in r for r in reasons), reasons


def test_match_all_offset_relative_to_child_anchor() -> None:
    """钉在 icon 上的相对 offset，应换算成绝对坐标再命中。"""
    nodes = _build_simple_design()
    # icon at (16,50); offset (12,12) → abs (28,62) 落在 VECTOR / icon 内
    comments = [_comment("c1", "应该用 icon_close_24", 12, 12, raw_node_id="icon")]
    res = match_all(comments, nodes)
    assert res["comments"]["c1"]["match"]["best_node_id"] == "icon"
    assert res["comments"]["c1"]["absolute_point"] == {"x": 28.0, "y": 62.0}


def test_match_all_user_handle_extracted() -> None:
    nodes = _build_simple_design()
    comments = [_comment("c1", "字体改大", 80, 110)]
    res = match_all(comments, nodes)
    assert res["comments"]["c1"]["user"] == "tester"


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

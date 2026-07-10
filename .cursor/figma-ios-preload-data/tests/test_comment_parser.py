"""comment_parser 单元测试。

覆盖：
- 8 种 tag 关键词命中（iconfont / icon_correction / color / color_correction
  / rotation / font / interaction / layout）
- iconfont_name 正则的边界
- color 提取：hex 6/8 位、rgba/rgb
- general 兜底
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.match.comment_parser import parse_comment


# ----------------- tag 命中 -----------------


def test_tag_iconfont_explicit() -> None:
    p = parse_comment("这个是 iconfont icon_back_24")
    assert "iconfont" in p["tags"]
    assert p["iconfont_name"] == "icon_back_24"


def test_tag_icon_correction_chinese() -> None:
    for msg in ("这个是 icon_next_12", "应该用 icon_help_18", "修正为 icon_close_24", "修改为 icon_share_24"):
        p = parse_comment(msg)
        assert "icon_correction" in p["tags"], (msg, p["tags"])


def test_tag_color_keyword() -> None:
    p = parse_comment("这里的颜色应该改为 #FFFFFF")
    assert "color" in p["tags"]
    assert "color_correction" in p["tags"]
    assert p.get("color") == "#FFFFFF"


def test_tag_rotation_variants() -> None:
    for msg in ("此 iconfont 不应该旋转", "这个 icon 不要旋转", "保持原始方向", "不处理旋转"):
        p = parse_comment(msg)
        assert "rotation" in p["tags"], (msg, p["tags"])


def test_tag_font_layout_interaction() -> None:
    assert "font" in parse_comment("字体改为 PingFang")["tags"]
    assert "layout" in parse_comment("这里需要居中")["tags"]
    assert "interaction" in parse_comment("点击跳转到详情页")["tags"]


def test_tag_general_fallback() -> None:
    """没有任何关键词命中 → tags = ['general']。"""
    p = parse_comment("随便写点啥都没有意义")
    assert p["tags"] == ["general"]


# ----------------- iconfont_name 提取 -----------------


def test_iconfont_name_with_size() -> None:
    p = parse_comment("应该用 icon_im_linkman_24")
    assert p["iconfont_name"] == "icon_im_linkman_24"


def test_iconfont_name_no_size_suffix() -> None:
    """命名没尺寸后缀也提取（_ICONFONT_NAME_RE 第二个分支）。"""
    p = parse_comment("应该用 icon_back")
    # 注意：icon_back 也匹配 icon_[a-z0-9_]+
    assert p["iconfont_name"] == "icon_back"


def test_iconfont_name_only_extracted_for_iconfont_tags() -> None:
    """只有 tag 含 iconfont/icon_correction 才填 iconfont_name。"""
    p = parse_comment("这个布局对齐有问题")
    assert "iconfont_name" not in p


# ----------------- color 提取 -----------------


def test_color_hex_6_digits() -> None:
    p = parse_comment("颜色 #1d9aff")
    assert p["color"] == "#1d9aff"


def test_color_hex_8_digits() -> None:
    """带 alpha 通道的 8 位 hex。"""
    p = parse_comment("颜色 #1D9AFFCC")
    assert p["color"] == "#1D9AFFCC"


def test_color_rgba() -> None:
    p = parse_comment("颜色 rgba(29,154,255,0.9)")
    assert p["color"] == "rgba(29,154,255,0.9)"


def test_color_rgb() -> None:
    p = parse_comment("颜色 rgb(255, 0, 0)")
    assert p["color"] == "rgb(255, 0, 0)"


def test_color_priority_hex_over_rgba() -> None:
    """同时出现 hex 和 rgba → 取 hex（代码顺序：先查 hex）。"""
    p = parse_comment("改为 #FFFFFF 或 rgba(0,0,0,1)")
    assert p["color"] == "#FFFFFF"


def test_color_tag_auto_added_when_value_present() -> None:
    """评论里只有颜色值、没有"颜色"关键词，也会标 color tag。"""
    p = parse_comment("用 #ff0000 这个值")
    assert "color" in p["tags"]


# ----------------- 多 tag 同时命中 -----------------


def test_multiple_tags_simultaneously() -> None:
    p = parse_comment("应该用 icon_close_24 颜色改为 #FFFFFF")
    assert "icon_correction" in p["tags"]
    assert "iconfont" in p["tags"]  # 关键词 icon_ 命中
    assert "color" in p["tags"]
    assert "color_correction" in p["tags"]
    assert p["iconfont_name"] == "icon_close_24"
    assert p["color"] == "#FFFFFF"


def test_case_insensitive_keywords() -> None:
    """color / font 等英文关键词大小写不敏感。"""
    p = parse_comment("Change Color to red")
    assert "color" in p["tags"]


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
            print(f"  FAIL {name}: {type(e).__name__}: {e}")
    print(f"\n{passed} passed, {failed} failed")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(_run_all())

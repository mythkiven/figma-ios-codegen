"""iconfont 命名识别单元测试。无 API 依赖。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.normalize.iconfont_detector import (
    detect_iconfont,
    iconfont_host_binding,
    is_iconfont_library,
)


def _ok(name: str, expect_symbol: str, expect_size: int, source: str = None):
    info = detect_iconfont(name)
    assert info is not None, f"应识别 iconfont: {name}"
    assert info["symbol"] == expect_symbol, f"{name}: symbol 期望 {expect_symbol}，实际 {info['symbol']}"
    assert info.get("size_hint") == expect_size, f"{name}: size 期望 {expect_size}，实际 {info.get('size_hint')}"
    if source:
        assert info.get("source") == source
    # 宿主映射 3 个字段必须同时出现（不允许遗漏，否则阶段 2 又要回归 LLM 自拼）
    for key in ("lib_hint", "objc_property", "font_call"):
        assert key in info, f"{name}: 缺失预算字段 {key}"
    print(
        f"  ✅ iconfont: '{name}' → {info['symbol']} "
        f"(size={info['size_hint']}, source={info['source']}, "
        f"lib={info['lib_hint']}, prop={info['objc_property']})"
    )


def _no(name: str, reason: str = ""):
    info = detect_iconfont(name)
    assert info is None, f"不应识别为 iconfont: {name}（实际识别为 {info}）"
    print(f"  ✅ 非 iconfont: '{name}'  ({reason})")


def _lib(name: str):
    assert is_iconfont_library(name), f"应识别为 iconfont 集合: {name}"
    assert detect_iconfont(name) is None, f"集合不应同时识别为 iconfont: {name}"
    print(f"  ✅ iconfont 集合: '{name}'")


def _no_lib(name: str):
    assert not is_iconfont_library(name), f"不应识别为 iconfont 集合: {name}"


def test_explicit():
    print("\n[显式 iconfont/ 前缀]")
    _ok("iconfont/icon_back_24", "icon_back_24", 24, "explicit")
    _ok("iconfont_icon_back_24", "icon_back_24", 24, "explicit")
    _ok("24/iconfont/icon_back", "icon_back", 24, "explicit")
    _ok("24/iconfont_icon_back", "icon_back", 24, "explicit")


def test_implicit():
    print("\n[隐式 icon_xxx_NN 命名]")
    _ok("icon_back_24", "icon_back_24", 24, "implicit")
    _ok("icon_delete_12", "icon_delete_12", 12, "implicit")
    _ok("icon_link_24", "icon_link_24", 24, "implicit")
    _ok("icon_home_next_12", "icon_home_next_12", 12, "implicit")
    _ok("icon_im_linkman_24", "icon_im_linkman_24", 24, "implicit")
    _ok("icon_mine_more_24", "icon_mine_more_24", 24, "implicit")
    _ok("icon_stick_24", "icon_stick_24", 24, "implicit")
    _ok("icon_search_18", "icon_search_18", 18, "implicit")


def test_libraries():
    print("\n[iconfont 集合容器（不识别为 iconfont，标 library）]")
    _lib("iconfont_24")
    _lib("iconfont_18")
    _lib("iconfont_24/24")
    _lib("iconfont_18/18")
    _lib("iconfont/24")
    _lib("iconfont/18")


def test_variants():
    print("\n[COMPONENT 变体（穿透：不识别这些节点本身）]")
    _no("24, order", "COMPONENT 变体名，等子节点识别")
    _no("24, loading", "COMPONENT 变体名")
    _no("24, icon_im_linkman_24", "COMPONENT 变体名（穿透到内部 INSTANCE）")
    _no("24, icon_mine_more_24", "COMPONENT 变体名")
    _no("24, icon_stick_24", "COMPONENT 变体名")


def test_negatives():
    print("\n[其它非 iconfont]")
    _no("矩形", "中文普通命名")
    _no("Group 1", "默认编组")
    _no("路径", "矢量路径")
    _no("形状结合", "布尔运算")
    _no("背景", "普通元素")
    _no("icon_only_no_size", "缺尺寸后缀")
    _no("icon_back_99", "尺寸非常用值")
    _no("18", "纯尺寸节点（命名空间中间层）")


def test_host_binding():
    print("\n[宿主映射：lib_hint / objc_property / font_call]")

    # YR 默认主库
    yr = iconfont_host_binding("icon_next_12", 12)
    assert yr["lib_hint"] == "YR", yr
    assert yr["objc_property"] == "iconIcon_next_12", yr
    assert yr["font_call"] == "YRIconFont.newIconFont(withSize: 12)", yr
    print(f"  ✅ YR: icon_next_12 → {yr['objc_property']} / {yr['font_call']}")

    # CR：cr_ 前缀 → CRIconFont，属性前缀仍是 icon
    cr = iconfont_host_binding("cr_icon_people_12", 12)
    assert cr["lib_hint"] == "CR", cr
    assert cr["objc_property"] == "iconCr_icon_people_12", cr
    assert cr["font_call"] == "CRIconFont.iconFont(withSize: 12)", cr
    print(f"  ✅ CR: cr_icon_people_12 → {cr['objc_property']}")

    # BX：bx_ 前缀 → 属性前缀 bx_icon（比 YR/CR 多一层）
    bx = iconfont_host_binding("bx_iconfont_14_arrow_left", 14)
    assert bx["lib_hint"] == "BX", bx
    assert bx["objc_property"] == "bx_iconBx_iconfont_14_arrow_left", bx
    assert bx["font_call"] == "BXIconFont.iconFont(withSize: 14)", bx
    print(f"  ✅ BX: bx_iconfont_14_arrow_left → {bx['objc_property']}")

    # BX nav 场景，确保保留所有字符
    bx_nav = iconfont_host_binding("bx_iconfont_nav_30_back", 30)
    assert bx_nav["objc_property"] == "bx_iconBx_iconfont_nav_30_back", bx_nav

    # 缺 size_hint 时仍应产出字段，但 font_call 留 <size> 占位
    fallback = iconfont_host_binding("icon_only")
    assert fallback["font_call"].endswith("<size>)"), fallback
    assert fallback["lib_hint"] == "YR"

    # 空 symbol → 空 dict（不产出错误字段）
    assert iconfont_host_binding("") == {}
    assert iconfont_host_binding("   ") == {}
    print("  ✅ 空 symbol 返回空 dict")


def main():
    test_explicit()
    test_implicit()
    test_libraries()
    test_variants()
    test_negatives()
    test_host_binding()
    print("\n🎉 全部 iconfont 命名识别用例通过\n")


if __name__ == "__main__":
    main()

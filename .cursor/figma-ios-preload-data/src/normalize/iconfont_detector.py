"""iconfont 命名约定识别。

支持的命名格式（不区分大小写）：

[识别为 iconfont]
显式（最高置信度）—— 含 `iconfont/` 或 `iconfont_` 前缀：
- iconfont/icon_back_24
- iconfont_icon_back_24
- 24/iconfont/icon_back
- 24/iconfont_icon_back

隐式（约定）—— 节点名直接是 icon_<语义>_<尺寸>：
- icon_back_24
- icon_delete_12
- icon_link_24
- icon_home_next_12
- icon_im_linkman_24

[不识别为 iconfont，但标记 is_iconfont_library]
集合容器 —— 设计师用来组织一套图标的命名空间：
- iconfont_24             （iconfont 集合，按尺寸分组）
- iconfont_18
- iconfont_18/18          （多级命名空间）

[不识别为 iconfont，由内部子节点承担识别]
COMPONENT 变体命名 —— 形如 "<size>, <name>" 或 "Property=Value, ..."：
- 24, icon_im_linkman_24
- 24, order
- 24, loading
"""

from __future__ import annotations

import re
from typing import Any

from .colors import first_solid_color


_EXPLICIT_PATTERNS = [
    re.compile(r"^iconfont[/_](?P<sym>.+)$", re.IGNORECASE),
    re.compile(r"^(?P<size>\d+)/iconfont[/_](?P<sym>.+)$", re.IGNORECASE),
]

_VALID_SIZES = "8|10|12|14|16|18|20|24|28|32|36|40|48|56|64"

# icon_<word>(_<word>)*_<size>
_IMPLICIT_PATTERN = re.compile(
    rf"^(?P<sym>icon_[a-z0-9]+(?:_[a-z0-9]+)*?_(?P<size>{_VALID_SIZES}))$",
    re.IGNORECASE,
)

# 集合命名空间：iconfont_24 / iconfont_24/24 / 24/iconfont_24 等，但不含具体 icon_
_LIBRARY_PATTERN = re.compile(
    rf"^(?:\d+/)?iconfont(?:[/_](?:{_VALID_SIZES}))+$",
    re.IGNORECASE,
)
# 单节 iconfont_NN（如 iconfont_24, iconfont_18）
_LIBRARY_SIMPLE_PATTERN = re.compile(
    rf"^iconfont[/_](?:{_VALID_SIZES})$",
    re.IGNORECASE,
)
# 纯尺寸节点（命名空间中间层），如 "18", "24"
_PURE_SIZE_PATTERN = re.compile(rf"^(?:{_VALID_SIZES})$")

# COMPONENT 变体命名：以 "<NN>," 或 "Property=Value," 开头
_VARIANT_PATTERN = re.compile(
    rf"^(?:(?:{_VALID_SIZES})|[A-Za-z_][\w\s]*=[^,]+)\s*,\s*.+$"
)

_SIZE_FROM_NAME = re.compile(r"_(\d{2,3})$")


def iconfont_host_binding(symbol: str, size_hint: int | None = None) -> dict[str, str]:
    """Pre-compute host iconfont library hint + OC property name + Swift font call.

    目的：把 `figma-ios-PROJECT_BINDING.md §3` 的帕斯卡化 / 库选择规则沉淀为脚本，
    让阶段 2 LLM 不再自己拼属性名（历史上高频出错）。

    规则（与 figma-ios-PROJECT_BINDING §3 一致）：
      - symbol 以 `bx_` 开头 → BXIconFont；属性前缀 `bx_icon`
      - symbol 以 `cr_` 开头 → CRIconFont；属性前缀 `icon`
      - 其余（默认主库） → YRIconFont；属性前缀 `icon`
      - 帕斯卡化：symbol 首字母大写，其余字符（含下划线/数字）原样保留，拼到前缀后
      - 字体类方法：CR/BX 为 `iconFont(withSize:)`；YR 为 `newIconFont(withSize:)`（主库 Swift 桥接名不同）

    Args:
      symbol: iconfont 标识，例如 "icon_next_12" / "bx_iconfont_nav_30_back"
      size_hint: 尺寸（命名里解析出来的）；缺失时 font_call 中留占位 `<size>`

    Returns:
      {"lib_hint": "YR"|"CR"|"BX", "objc_property": "<prop_name>", "font_call": "<swift>"}
      symbol 为空时返回空 dict。
    """
    s = (symbol or "").strip()
    if not s:
        return {}
    if s.startswith("bx_"):
        lib = "BX"
        prop = "bx_icon" + (s[0].upper() + s[1:])
    elif s.startswith("cr_"):
        lib = "CR"
        prop = "icon" + (s[0].upper() + s[1:])
    else:
        lib = "YR"
        prop = "icon" + (s[0].upper() + s[1:])
    cls = f"{lib}IconFont"
    size_part = str(size_hint) if size_hint else "<size>"
    font_method = "newIconFont" if lib == "YR" else "iconFont"
    return {
        "lib_hint": lib,
        "objc_property": prop,
        "font_call": f"{cls}.{font_method}(withSize: {size_part})",
    }


def detect_iconfont(name: str, fills: list[dict[str, Any]] | None = None) -> dict[str, Any] | None:
    """识别单个图标，返回 iconfont 元数据；非图标返回 None。"""
    if not name:
        return None
    n = name.strip()

    if _is_library(n) or _is_variant(n):
        return None

    for pattern in _EXPLICIT_PATTERNS:
        m = pattern.match(n)
        if not m:
            continue
        symbol = m.group("sym").strip().strip("/_")
        if not symbol:
            continue
        if _is_library(symbol) or _PURE_SIZE_PATTERN.match(symbol):
            continue

        size_hint: int | None = None
        if "size" in m.groupdict() and m.group("size"):
            size_hint = int(m.group("size"))
        else:
            size_match = _SIZE_FROM_NAME.search(symbol)
            if size_match:
                size_hint = int(size_match.group(1))

        return _build_info(symbol, size_hint, fills, source="explicit")

    m = _IMPLICIT_PATTERN.match(n)
    if m:
        symbol = m.group("sym")
        size_hint = int(m.group("size"))
        return _build_info(symbol, size_hint, fills, source="implicit")

    return None


def is_iconfont_library(name: str) -> bool:
    """识别 iconfont 集合容器（如 iconfont_24, iconfont_18/18）。"""
    if not name:
        return False
    return _is_library(name.strip())


def _is_library(name: str) -> bool:
    return bool(_LIBRARY_SIMPLE_PATTERN.match(name) or _LIBRARY_PATTERN.match(name))


def _is_variant(name: str) -> bool:
    return bool(_VARIANT_PATTERN.match(name))


def _build_info(
    symbol: str,
    size_hint: int | None,
    fills: list[dict[str, Any]] | None,
    source: str,
) -> dict[str, Any]:
    info: dict[str, Any] = {"symbol": symbol, "source": source}
    if size_hint is not None:
        info["size_hint"] = size_hint
    if fills:
        color = first_solid_color(fills)
        if color:
            info["color"] = color
    info.update(iconfont_host_binding(symbol, size_hint))
    return info

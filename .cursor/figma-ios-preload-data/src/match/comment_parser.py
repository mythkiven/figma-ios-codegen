"""评论文本结构化解析（轻量规则，不依赖大模型）。"""

from __future__ import annotations

import re
from typing import Any


_ICONFONT_NAME_RE = re.compile(r"icon[_a-z0-9]+_\d+|icon_[a-z0-9_]+", re.IGNORECASE)
_HEX_COLOR_RE = re.compile(r"#[0-9a-fA-F]{6,8}")
_RGBA_RE = re.compile(r"rgba?\([^)]+\)", re.IGNORECASE)


_TAG_RULES: list[tuple[str, list[str]]] = [
    ("iconfont", ["iconfont", "icon_"]),
    ("icon_correction", ["这个是", "应该是", "应该用", "修正为", "修改为"]),
    ("color", ["颜色", "color"]),
    ("color_correction", ["改为", "改成"]),
    ("rotation", ["不旋转", "不应该旋转", "保持原始方向", "不要旋转", "不处理旋转"]),
    ("font", ["字体", "font"]),
    ("interaction", ["点击", "弹窗", "跳转"]),
    ("layout", ["布局", "居中", "对齐"]),
]


def parse_comment(message: str) -> dict[str, Any]:
    msg_lower = message.lower()

    tags: list[str] = []
    for tag, keywords in _TAG_RULES:
        for kw in keywords:
            if kw.lower() in msg_lower:
                tags.append(tag)
                break

    if _HEX_COLOR_RE.search(message) or _RGBA_RE.search(message):
        if "color" not in tags:
            tags.append("color")

    parsed: dict[str, Any] = {"tags": tags or ["general"]}

    if "iconfont" in tags or "icon_correction" in tags:
        m = _ICONFONT_NAME_RE.search(message)
        if m:
            parsed["iconfont_name"] = m.group()

    color_match = _HEX_COLOR_RE.search(message)
    if color_match:
        hex_value = color_match.group()
        if not hex_value.startswith("#"):
            hex_value = "#" + hex_value
        parsed["color"] = hex_value
    else:
        rgba_match = _RGBA_RE.search(message)
        if rgba_match:
            parsed["color"] = rgba_match.group()

    return parsed

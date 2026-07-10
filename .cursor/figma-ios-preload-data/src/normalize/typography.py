"""TEXT 节点字体规范化。"""

from __future__ import annotations

from typing import Any


def normalize_font(style: dict[str, Any]) -> dict[str, Any]:
    """Figma TEXT.style → 标准 Font 对象。"""
    font: dict[str, Any] = {
        "family": style.get("fontFamily", ""),
        "size": style.get("fontSize", 0),
    }

    if "fontPostScriptName" in style and style["fontPostScriptName"]:
        font["post_script_name"] = style["fontPostScriptName"]
    if "fontWeight" in style:
        font["weight"] = int(style["fontWeight"])
    if "letterSpacing" in style and style["letterSpacing"]:
        font["letter_spacing"] = style["letterSpacing"]

    line_height: dict[str, Any] = {}
    if "lineHeightPx" in style:
        line_height["px"] = style["lineHeightPx"]
    if "lineHeightPercent" in style:
        line_height["percent"] = style["lineHeightPercent"]
    if "lineHeightUnit" in style:
        line_height["unit"] = style["lineHeightUnit"]
    if line_height:
        font["line_height"] = line_height

    if "textAlignHorizontal" in style:
        font["align_horizontal"] = style["textAlignHorizontal"]
    if "textAlignVertical" in style:
        font["align_vertical"] = style["textAlignVertical"]
    if style.get("textDecoration") and style["textDecoration"] != "NONE":
        font["decoration"] = style["textDecoration"]
    if style.get("textCase") and style["textCase"] != "ORIGINAL":
        font["case"] = style["textCase"]

    return font

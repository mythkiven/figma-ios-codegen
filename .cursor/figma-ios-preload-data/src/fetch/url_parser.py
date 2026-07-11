"""解析 Figma URL，提取 fileKey 和 nodeId。"""

from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import parse_qs, urlparse


@dataclass
class FigmaURL:
    file_key: str
    node_id: str | None
    file_name: str | None
    raw_url: str
    kind: str = "design"


URL_PATTERN = re.compile(
    r"^https?://(?:www\.)?figma\.com/"
    r"(?P<kind>design|file|board|make)/"
    r"(?P<file_key>[A-Za-z0-9]+)"
    r"(?:/branch/(?P<branch_key>[A-Za-z0-9]+))?"
    r"(?:/(?P<file_name>[^/?#]+))?"
)

_SUPPORTED_KINDS = frozenset({"design", "file"})


def parse_url(url: str) -> FigmaURL:
    """支持 design / file（含 branch）。不支持 FigJam board / Figma Make。"""
    m = URL_PATTERN.match(url)
    if not m:
        raise ValueError(f"无法识别的 Figma URL: {url}")

    kind = m.group("kind")
    if kind not in _SUPPORTED_KINDS:
        raise ValueError(
            f"不支持的 Figma URL 类型: {kind!r}。"
            f"当前仅支持 figma.com/design/... 与 figma.com/file/...，"
            f"不支持 FigJam (board) 与 Figma Make。"
            f"\n当前 URL: {url}"
        )

    file_key = m.group("branch_key") or m.group("file_key")
    file_name = m.group("file_name")

    parsed = urlparse(url)
    qs = parse_qs(parsed.query)
    node_id_raw = qs.get("node-id", [None])[0]
    node_id = node_id_raw.replace("-", ":") if node_id_raw else None

    return FigmaURL(
        file_key=file_key,
        node_id=node_id,
        file_name=file_name,
        raw_url=url,
        kind=kind,
    )

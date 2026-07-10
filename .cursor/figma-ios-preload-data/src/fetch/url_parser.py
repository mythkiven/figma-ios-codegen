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


URL_PATTERN = re.compile(
    r"^https?://(?:www\.)?figma\.com/"
    r"(?P<kind>design|file|board|make)/"
    r"(?P<file_key>[A-Za-z0-9]+)"
    r"(?:/branch/(?P<branch_key>[A-Za-z0-9]+))?"
    r"(?:/(?P<file_name>[^/?#]+))?"
)


def parse_url(url: str) -> FigmaURL:
    """支持以下格式：
    - https://www.figma.com/design/{fileKey}/{name}?node-id={nodeId}
    - https://www.figma.com/file/{fileKey}/{name}?node-id={nodeId}
    - https://www.figma.com/design/{fileKey}/branch/{branchKey}/{name}
    """
    m = URL_PATTERN.match(url)
    if not m:
        raise ValueError(f"无法识别的 Figma URL: {url}")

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
    )

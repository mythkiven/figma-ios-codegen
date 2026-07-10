"""评论采集器。"""

from __future__ import annotations

from typing import Any

from .api_client import FigmaAPIClient


def fetch_comments(client: FigmaAPIClient, file_key: str) -> list[dict[str, Any]]:
    response = client.get_comments(file_key)
    return response.get("comments", [])

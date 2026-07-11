"""图片下载（截图 + 切图）。"""

from __future__ import annotations

import logging
import urllib.request
from pathlib import Path
from typing import Any

from .api_client import FigmaAPIClient

log = logging.getLogger(__name__)


def fetch_screenshot(
    client: FigmaAPIClient,
    file_key: str,
    node_id: str,
    output_path: Path,
    scale: int = 1,
) -> Path | None:
    """生成并下载设计稿截图。"""
    response = client.get_image_urls(file_key, [node_id], scale=scale, format="png")
    images = response.get("images", {})
    url = images.get(node_id)
    if not url:
        log.warning("截图 URL 为空: node_id=%s", node_id)
        return None
    return _download(url, output_path)


def fetch_asset_urls(
    client: FigmaAPIClient,
    file_key: str,
    node_ids: list[str],
    scale: float = 4.0,
    format: str = "png",
) -> dict[str, str | None]:
    """批量获取切图 URL。返回 {node_id: url|None}。"""
    if not node_ids:
        return {}
    response = client.get_image_urls(file_key, node_ids, scale=scale, format=format)
    return response.get("images", {})


def download_to_file(url: str, output_path: Path) -> Path | None:
    return _download(url, output_path)


def _download(url: str, output_path: Path) -> Path | None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with urllib.request.urlopen(url, timeout=60) as resp:
            content = resp.read()
        output_path.write_bytes(content)
        return output_path
    except Exception as e:
        log.warning("下载失败 %s: %s", url, e)
        return None

"""Variables 采集器。注意：仅 Enterprise 计划可用，普通账号会 403。"""

from __future__ import annotations

import logging
from typing import Any

from .api_client import FigmaAPIClient, FigmaAPIError

log = logging.getLogger(__name__)


def fetch_variables(client: FigmaAPIClient, file_key: str) -> dict[str, Any] | None:
    """非企业账号会 403，吞掉异常返回 None。"""
    try:
        return client.get_local_variables(file_key)
    except FigmaAPIError as e:
        if e.status in (403, 404):
            log.info("Variables API 不可用 (status=%d)，跳过。", e.status)
            return None
        raise

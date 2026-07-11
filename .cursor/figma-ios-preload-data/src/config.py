"""配置加载。优先级：环境变量 > config.json"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = PROJECT_ROOT / "config.json"


class Config:
    def __init__(self, data: dict[str, Any]):
        self._data = data

        tokens: list[str] = []
        env_tokens = os.environ.get("FIGMA_TOKENS", "").strip()
        if env_tokens:
            tokens = [t.strip() for t in env_tokens.split(",") if t.strip()]
        else:
            for k, v in os.environ.items():
                if k == "FIGMA_TOKEN" or (k.startswith("FIGMA_TOKEN") and k[len("FIGMA_TOKEN"):].isdigit()):
                    if v.strip():
                        tokens.append(v.strip())
        if not tokens:
            tokens = list(data.get("figma_tokens") or [])
            single = data.get("figma_token")
            if single and single not in tokens:
                tokens.insert(0, single)

        self.figma_tokens: list[str] = [t for t in tokens if t]
        self.api_base_url: str = data.get("api_base_url", "https://api.figma.com")
        self.request_timeout: int = int(data.get("request_timeout_seconds", 30))
        self.request_retry: int = int(data.get("request_retry_count", 3))
        self.cache_dir: Path = PROJECT_ROOT / data.get("cache_dir", "cache")
        self.default_screenshot_scale: int = int(data.get("default_screenshot_scale", 1))
        # 历史字段：iOS 固定拉 @2x+@3x，不读此值；保留仅为兼容旧 config.json
        self.asset_download_scale: int = int(data.get("asset_download_scale", 4))
        # 缓存上限（字节）。0 = 不限制；超出时按最近访问时间 LRU 淘汰旧 versionHash 子目录。
        self.cache_max_bytes: int = int(data.get("cache_max_bytes", 2 * 1024 * 1024 * 1024))
        # 后端下发图片 mock 时统一用的真实可访问 URL。
        # 用途：fills 含 IMAGE 但未 export 的节点 / 设计稿表现为图片但本地无切图的场景，
        # 生成 Swift 代码时用 sd_setImage 加载这个 URL，避免占位 nil 或写过期的 figma S3 URL。
        # 业务接入后用真实接口下发的 URL 替换。
        self.default_mock_image_url: str = str(
            data.get("default_mock_image_url")
            or "https://picsum.photos/200"
        )

        if not self.figma_tokens:
            raise RuntimeError(
                f"FIGMA_TOKEN 未配置。请在 {CONFIG_PATH} 设置 figma_tokens 数组，"
                f"或导出环境变量 FIGMA_TOKEN / FIGMA_TOKEN1 / FIGMA_TOKEN2 / ..."
            )

        self.cache_dir.mkdir(parents=True, exist_ok=True)

    @property
    def figma_token(self) -> str:
        """向后兼容：返回第一个 token。"""
        return self.figma_tokens[0]


_cached: Config | None = None


def load_config() -> Config:
    global _cached
    if _cached is not None:
        return _cached

    if not CONFIG_PATH.exists():
        raise RuntimeError(f"配置文件不存在: {CONFIG_PATH}")

    with open(CONFIG_PATH, encoding="utf-8") as f:
        data = json.load(f)

    _cached = Config(data)
    return _cached

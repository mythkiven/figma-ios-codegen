"""Figma REST API 客户端。负责 token 池调度、重试、错误处理。"""

from __future__ import annotations

import json
import logging
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from ..config import CONFIG_PATH, PROJECT_ROOT, load_config
from .token_pool import get_token_pool

log = logging.getLogger(__name__)

_RAW_LOG_MAX = 8000


def _snip_for_log(text: str, max_len: int = _RAW_LOG_MAX) -> str:
    """避免限流/错误 HTML 把日志刷爆。"""
    if len(text) <= max_len:
        return text
    return f"{text[:max_len]}…(truncated, total {len(text)} chars)"


def _parse_retry_after_seconds(raw: str) -> float | None:
    """解析 Retry-After（秒数字）；无法解析则返回 None（用池默认冷却）。"""
    if not raw:
        return None
    try:
        return max(1.0, float(raw.strip()))
    except ValueError:
        return None


class FigmaAPIError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(f"Figma API error [{status}]: {message}")
        self.status = status
        self.message = message


class FigmaAPIClient:
    def __init__(self) -> None:
        cfg = load_config()
        self.base_url = cfg.api_base_url.rstrip("/")
        self.timeout = cfg.request_timeout
        # 重试上限 = 配置值 + token 数（每个 token 允许尝试一次后再走 retry 轮）
        self.retry = cfg.request_retry + len(cfg.figma_tokens)
        self.pool = get_token_pool()
        
        # 加载路径代理配置（可选）
        self.path_mappings = self._load_proxy_config()

    def _load_proxy_config(self) -> dict[str, str]:
        """加载路径映射：先读 config.json 的 path_mappings，再用 proxy_config.json 覆盖。

        说明：历史上仅支持 proxy_config.json；不少同事把 path_mappings 写在 config.json
        （与 figma_tokens 同文件），导致误以为 Phase1 会走缓存代理但实际未生效。
        合并后两处任一配置即可；同一 key 以 proxy_config.json 为准。

        返回 {"/v1/files/": "http://proxy:28543/v1/files/", ...}
        """
        # 与 load_config() 使用同一 PROJECT_ROOT，避免「代码在 A 目录、误以为读了 B 目录 config」
        merged: dict[str, str] = {}

        def _merge_from(path: Path, label: str) -> None:
            nonlocal merged
            if not path.is_file():
                return
            try:
                with open(path, encoding="utf-8") as f:
                    data = json.load(f)
                raw = data.get("path_mappings") or {}
                if not isinstance(raw, dict):
                    return
                for k, v in raw.items():
                    key = str(k)
                    # 跳过注释键；只接受以 / 开头的 REST 路径前缀
                    if key.startswith("_") or not key.startswith("/"):
                        continue
                    if v:
                        merged[key] = str(v)
            except Exception as e:
                log.warning("加载 %s 的 path_mappings 失败: %s", label, e)

        try:
            # 1) config.json（与 load_config 使用的 CONFIG_PATH 为同一文件）
            _merge_from(CONFIG_PATH, "config.json")
            before_proxy = dict(merged)

            # 2) proxy_config.json 覆盖同名 key
            proxy_file = PROJECT_ROOT / "proxy_config.json"
            if proxy_file.is_file():
                with open(proxy_file, encoding="utf-8") as f:
                    pcfg = json.load(f)
                pm = pcfg.get("path_mappings") or {}
                if isinstance(pm, dict):
                    for k, v in pm.items():
                        key = str(k)
                        if key.startswith("_") or not key.startswith("/"):
                            continue
                        if v:
                            merged[key] = str(v)

            active_mappings = {k: v for k, v in merged.items() if v}
            if active_mappings:
                log.info(
                    "已加载路径代理 path_mappings: %s (config.json=%s, proxy_config.json=%s)",
                    list(active_mappings.keys()),
                    bool(before_proxy),
                    proxy_file.is_file(),
                )
                if "/v1/images/" not in active_mappings:
                    log.info(
                        "/v1/images/* 未走代理（可选）：在 path_mappings 增加 "
                        "\"/v1/images/\": \"http://<proxy>/v1/images/\" 即可启用；"
                        "默认直连 api_base_url，截图/切图不经中间层"
                    )
            else:
                log.info(
                    "path_mappings 未配置：/v1/files/* 与 /v1/images/* 将直连 api_base_url=%s "
                    "（若在 config.json 配置了 path_mappings 仍出现本行，请确认运行的是本目录下的 figma-ios-preload-data）",
                    load_config().api_base_url,
                )
            return active_mappings
        except Exception as e:
            log.warning("加载 path_mappings 失败（将直连 api_base_url）: %s", e)
            return {}

    def _build_url(self, path: str) -> str:
        """根据路径映射配置构造最终 URL。
        
        如果路径匹配某个映射的 key，使用映射的 value 替换 base_url。
        否则使用默认的 base_url。
        
        例如:
          path = "/v1/files/xxx"
          mapping = {"/v1/files/": "http://proxy:28543/v1/files/"}
          → return "http://proxy:28543/v1/files/xxx"
        """
        for path_prefix, proxy_base in self.path_mappings.items():
            if path.startswith(path_prefix):
                # 找到匹配的映射，替换 base
                # 注意：保持 proxy_base 尾部 / 的状态，与原 path 一致
                if path == path_prefix:
                    # 完全匹配（如 path="/v1/files/" 且 prefix="/v1/files/"）
                    return proxy_base
                else:
                    # 部分匹配（如 path="/v1/files/xxx" 且 prefix="/v1/files/"）
                    proxy_base = proxy_base.rstrip("/")
                    remaining = path[len(path_prefix):]
                    return f"{proxy_base}/{remaining}"
        
        # 没有匹配的映射，使用默认 base_url
        return f"{self.base_url}{path}"

    def _request(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        # 根据路径映射配置构造 URL
        url = self._build_url(path)
        if params:
            url = f"{url}?{urllib.parse.urlencode(params, safe=':;,')}"

        if path.startswith("/v1/files/"):
            log.info("Figma REST /v1/files 实际请求: %s", url)
        elif path.startswith("/v1/images/"):
            log.info("Figma REST /v1/images 实际请求: %s", url)

        last_err: Exception | None = None
        for attempt in range(1, self.retry + 1):
            token = self.pool.acquire()
            try:
                req = urllib.request.Request(url, headers={"X-Figma-Token": token})
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    body = resp.read().decode("utf-8")
                    return json.loads(body)
            except urllib.error.HTTPError as e:
                msg = e.read().decode("utf-8", errors="replace") if e.fp else str(e)
                if e.code == 429:
                    retry_after = ""
                    if e.headers:
                        retry_after = e.headers.get("Retry-After", "") or ""
                    cooldown = _parse_retry_after_seconds(retry_after)
                    log.warning(
                        "Figma API 429 | method=GET | url=%s | Retry-After=%s | "
                        "token=%s... | attempt=%d/%d | raw_body=%s",
                        url,
                        retry_after or "-",
                        token[:8],
                        attempt,
                        self.retry,
                        _snip_for_log(msg),
                    )
                    self.pool.mark_rate_limited(token, cooldown_seconds=cooldown)
                    last_err = FigmaAPIError(e.code, msg)
                    continue
                if e.code == 401:
                    # token 失效：冷却后换池内下一枚
                    log.warning(
                        "Figma API 401 | url=%s | token=%s... | attempt=%d/%d | raw_body=%s",
                        url,
                        token[:8],
                        attempt,
                        self.retry,
                        _snip_for_log(msg),
                    )
                    self.pool.mark_auth_failed(token)
                    last_err = FigmaAPIError(e.code, msg)
                    if attempt < self.retry:
                        continue
                    raise FigmaAPIError(e.code, msg) from e
                if e.code == 403:
                    # 403 多为无权限/非企业 Variables，换 token 通常无效；立即抛出由上层处理
                    raise FigmaAPIError(e.code, msg) from e
                if 500 <= e.code < 600 and attempt < self.retry:
                    backoff = 2 ** attempt
                    log.warning("Server %d, retry in %ds", e.code, backoff)
                    time.sleep(backoff)
                    last_err = FigmaAPIError(e.code, msg)
                    continue
                raise FigmaAPIError(e.code, msg) from e
            except (urllib.error.URLError, TimeoutError) as e:
                last_err = e
                if attempt < self.retry:
                    backoff = 2 ** attempt
                    log.warning("Network error %s, retry in %ds", e, backoff)
                    time.sleep(backoff)
                    continue
                raise

        if last_err:
            raise last_err
        raise RuntimeError("unreachable")

    def get_file_meta(self, file_key: str) -> dict[str, Any]:
        """轻量元信息（用于缓存指纹），depth=1 只返回画板列表。"""
        return self._request(f"/v1/files/{file_key}", {"depth": 1})

    def get_node_tree(self, file_key: str, node_id: str, geometry: str = "paths") -> dict[str, Any]:
        """获取节点完整子树（含 INSTANCE 内部、VECTOR 路径、overrides 等）。"""
        return self._request(
            f"/v1/files/{file_key}/nodes",
            {"ids": node_id, "geometry": geometry},
        )

    def get_comments(self, file_key: str) -> dict[str, Any]:
        """文件评论。"""
        return self._request(f"/v1/files/{file_key}/comments")

    def get_local_variables(self, file_key: str) -> dict[str, Any]:
        """本地 Variables 定义（含多 Mode）。需要 enterprise 权限，可能 403。"""
        return self._request(f"/v1/files/{file_key}/variables/local")

    def get_image_urls(
        self,
        file_key: str,
        node_ids: list[str],
        scale: float = 2.0,
        format: str = "png",
    ) -> dict[str, Any]:
        """请求 Figma 渲染指定节点为图片，返回 CDN URL。"""
        return self._request(
            f"/v1/images/{file_key}",
            {
                "ids": ",".join(node_ids),
                "scale": scale,
                "format": format,
            },
        )

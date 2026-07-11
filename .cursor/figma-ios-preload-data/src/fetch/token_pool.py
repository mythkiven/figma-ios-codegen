"""Figma token 池：轮询 + 429 冷却 + 自动 failover。

策略：
- 每次取下一个"未冷却"的 token（round-robin）
- 单个 token 遇到 429 时打入冷却（默认 60s）
- 所有 token 都在冷却时，等到最早恢复的那个
"""

from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass

from ..config import load_config

log = logging.getLogger(__name__)


@dataclass
class _TokenSlot:
    token: str
    cooldown_until: float = 0.0  # epoch seconds

    def is_available(self, now: float | None = None) -> bool:
        return (now or time.time()) >= self.cooldown_until

    def remaining_cooldown(self, now: float | None = None) -> float:
        return max(0.0, self.cooldown_until - (now or time.time()))


class TokenPool:
    DEFAULT_COOLDOWN_SECONDS = 60.0

    def __init__(self, tokens: list[str]):
        if not tokens:
            raise ValueError("token 池为空")
        self._slots = [_TokenSlot(t) for t in tokens]
        self._cursor = 0
        self._lock = threading.Lock()

    def acquire(self) -> str:
        """取一个可用 token。如果全部在冷却，则阻塞等到最早恢复的那个。"""
        while True:
            with self._lock:
                now = time.time()
                for _ in range(len(self._slots)):
                    slot = self._slots[self._cursor]
                    self._cursor = (self._cursor + 1) % len(self._slots)
                    if slot.is_available(now):
                        return slot.token

                wait = min(s.remaining_cooldown(now) for s in self._slots)
                masked = [f"{s.token[:8]}...(冷却 {s.remaining_cooldown(now):.0f}s)" for s in self._slots]
                log.warning(
                    "所有 token 都在限流冷却中，等待 %.1fs 后重试。状态: %s",
                    wait,
                    masked,
                )
            time.sleep(wait + 0.5)

    def mark_rate_limited(self, token: str, cooldown_seconds: float | None = None) -> None:
        cooldown = cooldown_seconds if cooldown_seconds is not None else self.DEFAULT_COOLDOWN_SECONDS
        with self._lock:
            for slot in self._slots:
                if slot.token == token:
                    slot.cooldown_until = time.time() + cooldown
                    log.warning(
                        "token %s... 标记限流，冷却 %.0fs",
                        token[:8],
                        cooldown,
                    )
                    return

    def mark_auth_failed(self, token: str, cooldown_seconds: float = 300.0) -> None:
        """401/403（鉴权失败）时冷却该 token，便于池内 failover。"""
        self.mark_rate_limited(token, cooldown_seconds=cooldown_seconds)

    def status(self) -> list[dict]:
        now = time.time()
        return [
            {
                "token_prefix": s.token[:8] + "...",
                "available": s.is_available(now),
                "cooldown_remaining_s": round(s.remaining_cooldown(now), 1),
            }
            for s in self._slots
        ]


_pool: TokenPool | None = None


def get_token_pool() -> TokenPool:
    global _pool
    if _pool is None:
        cfg = load_config()
        _pool = TokenPool(cfg.figma_tokens)
        log.info("初始化 token 池，共 %d 个 token", len(cfg.figma_tokens))
    return _pool

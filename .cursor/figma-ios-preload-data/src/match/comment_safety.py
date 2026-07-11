"""评论安全检查：拦截含可执行代码倾向的评论文案。"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Callable

from ..config import PROJECT_ROOT

log = logging.getLogger(__name__)

SafetyChecker = Callable[[str], tuple[bool, str | None]]


def resolve_security_config_path() -> Path | None:
    """查找 comment_security.json。

    优先：`.cursor/config/figma-ios-comment_security.json`（相对本包上一级）
    其次：本包根目录 `comment_security.json`
    """
    candidates = [
        PROJECT_ROOT.parent / "config" / "figma-ios-comment_security.json",
        PROJECT_ROOT / "comment_security.json",
    ]
    for p in candidates:
        if p.is_file():
            return p
    return None


def build_safety_checker(config_path: Path | None = None) -> SafetyChecker | None:
    path = config_path or resolve_security_config_path()
    if path is None:
        log.info("未找到 comment_security 配置，跳过评论安全检查")
        return None

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:
        log.warning("读取评论安全配置失败 %s: %s", path, e)
        return None

    keywords = [str(k) for k in (data.get("dangerous_keywords") or []) if k]
    if not keywords:
        return None

    log.info("已加载评论安全配置: %s (%d keywords)", path, len(keywords))

    def checker(message: str) -> tuple[bool, str | None]:
        msg = message or ""
        for kw in keywords:
            if kw and kw in msg:
                return False, f"blocked_keyword:{kw}"
        return True, None

    return checker

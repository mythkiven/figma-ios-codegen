"""跨进程构建锁：同一 fileKey+node 并发跑 CLI 时串行化，避免互删 cache 目录。"""

from __future__ import annotations

import logging
import os
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

log = logging.getLogger(__name__)

_LOCK_TIMEOUT_SECONDS = 600.0
_LOCK_POLL_SECONDS = 0.2


@contextmanager
def package_build_lock(lock_dir: Path, name: str = ".build.lock") -> Iterator[None]:
    """在 lock_dir 下对 name 加排他锁（fcntl，Unix/macOS）。

    lock_dir 通常为 cache/{fileKey}/{safe_node}/（版本目录的父级），
    这样 force_refresh 删 version 子目录时不会删掉锁文件。
    """
    lock_dir.mkdir(parents=True, exist_ok=True)
    lock_path = lock_dir / name
    fd = os.open(str(lock_path), os.O_CREAT | os.O_RDWR, 0o644)
    try:
        _acquire_exclusive(fd, lock_path)
        yield
    finally:
        try:
            _release(fd)
        finally:
            os.close(fd)


def _acquire_exclusive(fd: int, lock_path: Path) -> None:
    try:
        import fcntl
    except ImportError:
        log.warning("当前平台无 fcntl，跳过构建锁（%s）", lock_path)
        return

    deadline = time.time() + _LOCK_TIMEOUT_SECONDS
    while True:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            os.write(fd, f"pid={os.getpid()} at={time.time():.0f}\n".encode("utf-8"))
            os.fsync(fd)
            log.debug("拿到构建锁: %s", lock_path)
            return
        except BlockingIOError:
            if time.time() >= deadline:
                raise TimeoutError(
                    f"等待构建锁超时（{_LOCK_TIMEOUT_SECONDS:.0f}s）: {lock_path}\n"
                    "可能有另一进程正在生成同一画板数据包；稍后重试或检查僵尸进程。"
                )
            time.sleep(_LOCK_POLL_SECONDS)


def _release(fd: int) -> None:
    try:
        import fcntl
        fcntl.flock(fd, fcntl.LOCK_UN)
    except Exception:
        pass

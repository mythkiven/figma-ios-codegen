"""缓存读写 + 指纹计算。"""

from __future__ import annotations

import hashlib
import json
import shutil
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..config import load_config

FILE_META_TTL_SECONDS = 300


@dataclass
class CacheLocation:
    file_key: str
    node_id: str
    version_hash: str
    base_dir: Path

    @property
    def manifest_path(self) -> Path:
        return self.base_dir / "manifest.json"

    @property
    def is_ready(self) -> bool:
        return self.manifest_path.exists()


def make_version_hash(last_modified: str, node_id: str) -> str:
    return hashlib.sha1(f"{last_modified}|{node_id}".encode("utf-8")).hexdigest()[:8]


def get_cache_location(file_key: str, node_id: str, last_modified: str) -> CacheLocation:
    cfg = load_config()
    safe_node = node_id.replace(":", "-").replace(";", "_")
    version_hash = make_version_hash(last_modified, node_id)
    base = cfg.cache_dir / file_key / safe_node / version_hash
    return CacheLocation(file_key, node_id, version_hash, base)


def get_cached_file_meta(file_key: str) -> dict[str, Any] | None:
    """文件级 meta 缓存（5 分钟 TTL），用于避免对 /v1/files/{key} 的重复请求。"""
    cfg = load_config()
    path = cfg.cache_dir / file_key / "_file_meta.json"
    if not path.exists():
        return None
    try:
        cached = json.loads(path.read_text(encoding="utf-8"))
        if time.time() - cached.get("_cached_at", 0) > FILE_META_TTL_SECONDS:
            return None
        return cached.get("meta")
    except Exception:
        return None


def save_cached_file_meta(file_key: str, meta: dict[str, Any]) -> None:
    cfg = load_config()
    path = cfg.cache_dir / file_key / "_file_meta.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({"_cached_at": time.time(), "meta": meta}, ensure_ascii=False),
        encoding="utf-8",
    )


def clear(file_key: str, node_id: str | None = None) -> dict:
    cfg = load_config()
    target = cfg.cache_dir / file_key
    if node_id:
        safe_node = node_id.replace(":", "-").replace(";", "_")
        target = target / safe_node

    if not target.exists():
        return {"removed_dirs": [], "freed_bytes": 0}

    bytes_freed = sum(p.stat().st_size for p in target.rglob("*") if p.is_file())
    shutil.rmtree(target)
    return {"removed_dirs": [str(target)], "freed_bytes": bytes_freed}


def _dir_size(path: Path) -> int:
    try:
        return sum(p.stat().st_size for p in path.rglob("*") if p.is_file())
    except OSError:
        return 0


def _list_version_dirs(root: Path) -> list[Path]:
    """列出 cache_dir 下所有 versionHash 子目录。

    布局：cache_dir/{file_key}/{safe_node}/{version_hash}
    """
    out: list[Path] = []
    if not root.exists():
        return out
    for file_key_dir in root.iterdir():
        if not file_key_dir.is_dir():
            continue
        for node_dir in file_key_dir.iterdir():
            if not node_dir.is_dir():
                continue
            for ver_dir in node_dir.iterdir():
                if ver_dir.is_dir() and (ver_dir / "manifest.json").exists():
                    out.append(ver_dir)
    return out


def evict_lru(keep_dir: Path | None = None) -> dict[str, Any]:
    """按 LRU（manifest.json mtime 升序）淘汰，直到总大小 ≤ cache_max_bytes。

    Args:
        keep_dir: 本次 build 刚生成的目录，强制保留。

    Returns:
        {"removed": [paths], "freed_bytes": int, "remaining_bytes": int}
    """
    cfg = load_config()
    if cfg.cache_max_bytes <= 0:
        return {"removed": [], "freed_bytes": 0, "remaining_bytes": 0}

    versions = _list_version_dirs(cfg.cache_dir)
    sized = [(v, _dir_size(v)) for v in versions]
    total = sum(s for _, s in sized)
    if total <= cfg.cache_max_bytes:
        return {"removed": [], "freed_bytes": 0, "remaining_bytes": total}

    # 按 manifest.json 的 mtime 升序（旧的先淘汰）
    sized.sort(key=lambda x: (x[0] / "manifest.json").stat().st_mtime)

    removed: list[str] = []
    freed = 0
    keep_resolved = keep_dir.resolve() if keep_dir else None
    for ver_dir, size in sized:
        if total <= cfg.cache_max_bytes:
            break
        if keep_resolved is not None and ver_dir.resolve() == keep_resolved:
            continue
        try:
            shutil.rmtree(ver_dir)
            removed.append(str(ver_dir))
            freed += size
            total -= size
        except OSError:
            continue

    return {"removed": removed, "freed_bytes": freed, "remaining_bytes": total}

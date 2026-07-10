"""切图命名工具。

规范：img_{5位 hash}_{业务语义}
- hash：node_id 的 md5 前 5 位
- 业务语义：从节点名提取，转拼音/英文（暂用 ascii fallback）
"""

from __future__ import annotations

import hashlib
import re


_NON_ASCII_RE = re.compile(r"[^a-z0-9]+")


def asset_id_from_node_id(node_id: str) -> str:
    """节点 ID → 文件名安全的 asset ID。1:280 → 1-280；I1:343;1:342 → I1-343-1-342"""
    return node_id.replace(":", "-").replace(";", "-")


def hash_prefix(node_id: str, length: int = 5) -> str:
    return hashlib.md5(node_id.encode("utf-8")).hexdigest()[:length]


def slugify(name: str) -> str:
    """节点名 → 文件名安全的小写 slug。中文等非 ASCII 字符会被替换为 underscore。"""
    if not name:
        return "asset"
    s = name.lower().strip()
    s = _NON_ASCII_RE.sub("_", s)
    s = s.strip("_")
    return s or "asset"


def asset_name(node_id: str, original_name: str) -> str:
    """生成最终的 asset_name，例如 img_231f7_background。"""
    h = hash_prefix(node_id)
    slug = slugify(original_name)
    return f"img_{h}_{slug}"

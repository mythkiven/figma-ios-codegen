"""节点树采集器。"""

from __future__ import annotations

from typing import Any

from .api_client import FigmaAPIClient


def fetch_tree(client: FigmaAPIClient, file_key: str, node_id: str) -> dict[str, Any]:
    """获取 node_id 的完整子树（含 INSTANCE 内部、VECTOR 路径、overrides）。"""
    return client.get_node_tree(file_key, node_id)


def extract_root_document(tree_response: dict[str, Any], node_id: str) -> dict[str, Any]:
    """从 /v1/files/.../nodes 响应中提取根节点的 document。"""
    nodes = tree_response.get("nodes", {})
    entry = nodes.get(node_id)
    if entry is None:
        raise RuntimeError(f"REST API 未返回节点 {node_id}")
    document = entry.get("document")
    if document is None:
        raise RuntimeError(f"REST API 节点 {node_id} 缺少 document 字段")
    return document

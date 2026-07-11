"""切图下载与多端打包。

阶段 1 默认拉 2x（足够 iOS @2x），iOS @3x 同样 API 拉一次（不本地缩放，避免质量损失）。
后续可扩展 Android / HarmonyOS / Kuikly。

manifest.json 字段约定（与 DATA_PACKAGE_SCHEMA.md 一致）：
{
    "schema_version": "1.0.0",
    "platform": "ios",
    "scale": 4,
    "items": {
        "<node_id>": {
            "node_id": "...",
            "name": "<原始 Figma 节点名>",
            "asset_name": "img_xxxxx_xxx",
            "asset_id": "xxx-xxx",            # 文件名安全的 node_id 派生
            "imageset_path": "img_xxxxx_xxx.imageset",   # 仅 iOS
            "files": [{"scale": 2.0, "path": "..."}, ...]
        }
    }
}
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from ..fetch.api_client import FigmaAPIClient
from ..fetch.image_fetcher import download_to_file, fetch_asset_urls
from .naming import asset_id_from_node_id, asset_name

log = logging.getLogger(__name__)

MANIFEST_SCHEMA_VERSION = "1.0.0"

# 本仓正式支持 iOS；其余平台仅占位打包（密度/格式未按官方规范完整实现）
SUPPORTED_ASSET_PLATFORMS = frozenset({"ios"})
PLACEHOLDER_ASSET_PLATFORMS = frozenset({"android", "harmony", "kuikly"})


def download_assets(
    client: FigmaAPIClient,
    file_key: str,
    asset_nodes: list[dict[str, Any]],
    base_dir: Path,
    platforms: list[str],
) -> dict[str, dict[str, Any]]:
    """下载所有切图节点到 base_dir。

    Args:
        asset_nodes: 列表，每项 {"node_id": str, "name": str}
        base_dir: assets 根目录
        platforms: ["ios", "android", ...] — 非 ios 会打 placeholder 标记并打 warning

    Returns:
        {platform: manifest_dict}
    """
    if not asset_nodes:
        return {}

    unknown = [p for p in platforms if p not in SUPPORTED_ASSET_PLATFORMS | PLACEHOLDER_ASSET_PLATFORMS]
    if unknown:
        log.warning("未知 --platforms %s，已忽略", unknown)
        platforms = [p for p in platforms if p not in unknown]

    placeholders = [p for p in platforms if p in PLACEHOLDER_ASSET_PLATFORMS]
    if placeholders:
        log.warning(
            "平台 %s 仅为占位打包（非完整密度矩阵）；本仓正式支持仅 ios。"
            "对外请勿宣称 Android/Harmony/Kuikly 切图已生产就绪。",
            placeholders,
        )

    base_dir.mkdir(parents=True, exist_ok=True)
    node_ids = [n["node_id"] for n in asset_nodes]
    name_map = {n["node_id"]: n.get("name", "") for n in asset_nodes}

    log.info("拉取 %d 个切图节点的 URL...", len(node_ids))
    urls_2x = fetch_asset_urls(client, file_key, node_ids, scale=2.0, format="png")
    urls_3x = fetch_asset_urls(client, file_key, node_ids, scale=3.0, format="png") if "ios" in platforms else {}
    urls_1x = fetch_asset_urls(client, file_key, node_ids, scale=1.0, format="png") if PLACEHOLDER_ASSET_PLATFORMS & set(platforms) else {}

    manifests: dict[str, dict[str, Any]] = {}

    if "ios" in platforms:
        manifests["ios"] = _pack_ios(asset_nodes, name_map, urls_2x, urls_3x, base_dir / "ios")

    if "android" in platforms:
        manifests["android"] = _mark_placeholder(
            _pack_android(asset_nodes, name_map, urls_1x, urls_2x, base_dir / "android"),
            "android",
        )

    if "harmony" in platforms:
        manifests["harmony"] = _mark_placeholder(
            _pack_harmony(asset_nodes, name_map, urls_1x, urls_2x, base_dir / "harmony"),
            "harmony",
        )

    if "kuikly" in platforms:
        manifests["kuikly"] = _mark_placeholder(
            _pack_kuikly(asset_nodes, name_map, urls_2x, base_dir / "kuikly"),
            "kuikly",
        )

    return manifests


def _mark_placeholder(manifest: dict[str, Any], platform: str) -> dict[str, Any]:
    manifest["support_level"] = "placeholder"
    manifest["note"] = (
        f"{platform} asset packing is experimental/incomplete; "
        "official support in this repo is ios only"
    )
    return manifest


def _write_manifest(out_dir: Path, manifest: dict[str, Any]) -> None:
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _pack_ios(
    asset_nodes: list[dict[str, Any]],
    name_map: dict[str, str],
    urls_2x: dict[str, str],
    urls_3x: dict[str, str],
    out_dir: Path,
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    items: dict[str, Any] = {}

    for n in asset_nodes:
        nid = n["node_id"]
        name = asset_name(nid, name_map.get(nid, ""))
        aid = asset_id_from_node_id(nid)

        imageset = out_dir / f"{name}.imageset"
        imageset.mkdir(parents=True, exist_ok=True)

        files: list[dict[str, Any]] = []
        url2 = urls_2x.get(nid)
        if url2:
            path2 = imageset / f"{name}@2x.png"
            if download_to_file(url2, path2):
                files.append({"scale": 2.0, "path": str(path2.relative_to(out_dir))})

        url3 = urls_3x.get(nid)
        if url3:
            path3 = imageset / f"{name}@3x.png"
            if download_to_file(url3, path3):
                files.append({"scale": 3.0, "path": str(path3.relative_to(out_dir))})

        if files:
            (imageset / "Contents.json").write_text(
                _ios_contents_json(name, files),
                encoding="utf-8",
            )

        empty = not files
        items[nid] = {
            "node_id": nid,
            "name": name_map.get(nid, ""),
            "asset_name": name,
            "asset_id": aid,
            "imageset_path": f"{name}.imageset",
            "files": files,
            **({"download_failed": True} if empty else {}),
        }

    failed = sum(1 for it in items.values() if not it.get("files"))
    manifest = {
        "schema_version": MANIFEST_SCHEMA_VERSION,
        "platform": "ios",
        "scale": 3,
        "items": items,
        "download_failed_count": failed,
    }
    _write_manifest(out_dir, manifest)
    return manifest


def _ios_contents_json(name: str, files: list[dict[str, Any]]) -> str:
    """按实际下载到的档位生成 Contents.json，避免引用缺失 @2x/@3x。"""
    images: list[dict[str, Any]] = [{"idiom": "universal", "scale": "1x"}]
    scales_present = {float(f.get("scale", 0)) for f in files}
    if 2.0 in scales_present:
        images.append({"idiom": "universal", "filename": f"{name}@2x.png", "scale": "2x"})
    if 3.0 in scales_present:
        images.append({"idiom": "universal", "filename": f"{name}@3x.png", "scale": "3x"})
    contents = {
        "images": images,
        "info": {"version": 1, "author": "figma-ios-preload-data"},
    }
    return json.dumps(contents, ensure_ascii=False, indent=2)


def _pack_android(asset_nodes, name_map, urls_1x, urls_2x, out_dir: Path) -> dict[str, Any]:
    """简化版：只生成 mdpi/xhdpi 两档。"""
    out_dir.mkdir(parents=True, exist_ok=True)
    items: dict[str, Any] = {}

    for n in asset_nodes:
        nid = n["node_id"]
        name = asset_name(nid, name_map.get(nid, ""))
        aid = asset_id_from_node_id(nid)

        files: list[dict[str, Any]] = []
        if urls_1x.get(nid):
            p = out_dir / "drawable-mdpi" / f"{name}.png"
            if download_to_file(urls_1x[nid], p):
                files.append({"density": "mdpi", "path": str(p.relative_to(out_dir))})
        if urls_2x.get(nid):
            p = out_dir / "drawable-xhdpi" / f"{name}.png"
            if download_to_file(urls_2x[nid], p):
                files.append({"density": "xhdpi", "path": str(p.relative_to(out_dir))})

        items[nid] = {
            "node_id": nid,
            "name": name_map.get(nid, ""),
            "asset_name": name,
            "asset_id": aid,
            "files": files,
        }

    manifest = {
        "schema_version": MANIFEST_SCHEMA_VERSION,
        "platform": "android",
        "items": items,
    }
    _write_manifest(out_dir, manifest)
    return manifest


def _pack_harmony(asset_nodes, name_map, urls_1x, urls_2x, out_dir: Path) -> dict[str, Any]:
    """占位实现：与 Android 类似。具体规格待补。"""
    out_dir.mkdir(parents=True, exist_ok=True)
    items: dict[str, Any] = {}
    for n in asset_nodes:
        nid = n["node_id"]
        name = asset_name(nid, name_map.get(nid, ""))
        aid = asset_id_from_node_id(nid)
        files = []
        if urls_2x.get(nid):
            p = out_dir / "media" / f"{name}.png"
            if download_to_file(urls_2x[nid], p):
                files.append({"path": str(p.relative_to(out_dir))})
        items[nid] = {
            "node_id": nid,
            "name": name_map.get(nid, ""),
            "asset_name": name,
            "asset_id": aid,
            "files": files,
        }
    manifest = {
        "schema_version": MANIFEST_SCHEMA_VERSION,
        "platform": "harmony",
        "items": items,
        "note": "规格待补",
    }
    _write_manifest(out_dir, manifest)
    return manifest


def _pack_kuikly(asset_nodes, name_map, urls_2x, out_dir: Path) -> dict[str, Any]:
    """Kuikly 默认 png（webp 转换需要 Pillow，本阶段先存 png）。"""
    out_dir.mkdir(parents=True, exist_ok=True)
    items: dict[str, Any] = {}
    for n in asset_nodes:
        nid = n["node_id"]
        name = asset_name(nid, name_map.get(nid, ""))
        aid = asset_id_from_node_id(nid)
        files = []
        if urls_2x.get(nid):
            p = out_dir / f"{name}.png"
            if download_to_file(urls_2x[nid], p):
                files.append({"path": str(p.relative_to(out_dir))})
        items[nid] = {
            "node_id": nid,
            "name": name_map.get(nid, ""),
            "asset_name": name,
            "asset_id": aid,
            "files": files,
        }
    manifest = {
        "schema_version": MANIFEST_SCHEMA_VERSION,
        "platform": "kuikly",
        "items": items,
        "note": "webp 转换待集成 Pillow",
    }
    _write_manifest(out_dir, manifest)
    return manifest

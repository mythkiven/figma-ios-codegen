"""阶段 1 主流水线。"""

from __future__ import annotations

import json
import logging
import shutil
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import SCHEMA_VERSION, __version__
from .assets.downloader import download_assets
from .cache.store import (
    evict_lru,
    get_cache_location,
    get_cached_file_meta,
    save_cached_file_meta,
)
from .cache.build_lock import package_build_lock
from .config import load_config
from .fetch.api_client import FigmaAPIClient
from .fetch.comments_fetcher import fetch_comments
from .fetch.image_fetcher import fetch_screenshot
from .fetch.tree_fetcher import extract_root_document, fetch_tree
from .fetch.url_parser import parse_url
from .fetch.variables_fetcher import fetch_variables
from .match.comment_matcher import match_all
from .match.comment_safety import build_safety_checker
from .normalize.audit import build_audit
from .normalize.flattener import flatten
from .normalize.hint_tagger import tag_hints
from .normalize.index_builder import build_index

log = logging.getLogger(__name__)

GENERATOR_NAME = "figma-ios-preload-data"


def build_data_package(
    url: str,
    platforms: list[str] | None = None,
    force_refresh: bool = False,
    with_screenshot: bool = True,
    with_assets: bool = True,
) -> dict[str, Any]:
    """主入口。

    Returns:
        {data_dir, from_cache, elapsed_ms, manifest}
    """
    started = time.time()
    cfg = load_config()
    client = FigmaAPIClient()

    parsed_url = parse_url(url)
    if not parsed_url.node_id:
        raise ValueError(
            "URL 缺少 node-id 参数。\n"
            "解决方法：在 Figma 中点击你要转换的画板/Frame，\n"
            "然后右上角 Share → Copy link，复制出来的 URL 才会带 ?node-id=...\n"
            "（不要直接复制浏览器地址栏中刚打开文件时的 URL）\n"
            f"当前 URL: {url}"
        )

    log.info("解析 URL: file_key=%s node_id=%s", parsed_url.file_key, parsed_url.node_id)

    warnings: list[str] = []

    # 1. 缓存指纹（meta 失败则跳过缓存命中，避免 unknown 指纹互污染）
    file_meta = get_cached_file_meta(parsed_url.file_key)
    if file_meta is not None:
        log.info("文件 meta 命中本地缓存（5 分钟 TTL）")
    else:
        log.info("拉取文件元信息（lastModified）...")
        try:
            file_meta = client.get_file_meta(parsed_url.file_key)
            save_cached_file_meta(parsed_url.file_key, file_meta)
        except Exception as e:
            log.warning("文件 meta 拉取失败 (%s)，跳过缓存命中并强制重拉", e)
            file_meta = {"lastModified": "unknown", "name": parsed_url.file_name or "unknown"}
            warnings.append(
                "file_meta unavailable; skipped lastModified cache validation and forced rebuild"
            )

    last_modified = file_meta.get("lastModified", "unknown")
    file_name = file_meta.get("name", parsed_url.file_name or "unknown")
    meta_unreliable = last_modified == "unknown"

    location = get_cache_location(parsed_url.file_key, parsed_url.node_id, last_modified)
    requested_platforms = platforms or ["ios"]

    # 锁在 version 目录的父级，避免 force_refresh 删目录时带走锁文件
    lock_dir = location.base_dir.parent
    with package_build_lock(lock_dir):
        return _build_data_package_locked(
            client=client,
            cfg=cfg,
            parsed_url=parsed_url,
            location=location,
            requested_platforms=requested_platforms,
            force_refresh=force_refresh,
            with_screenshot=with_screenshot,
            with_assets=with_assets,
            file_meta=file_meta,
            last_modified=last_modified,
            file_name=file_name,
            meta_unreliable=meta_unreliable,
            warnings=warnings,
            started=started,
        )


def _build_data_package_locked(
    *,
    client: FigmaAPIClient,
    cfg: Any,
    parsed_url: Any,
    location: Any,
    requested_platforms: list[str],
    force_refresh: bool,
    with_screenshot: bool,
    with_assets: bool,
    file_meta: dict[str, Any],
    last_modified: str,
    file_name: str,
    meta_unreliable: bool,
    warnings: list[str],
    started: float,
) -> dict[str, Any]:
    if location.is_ready and not force_refresh and not meta_unreliable:
        manifest = json.loads(location.manifest_path.read_text(encoding="utf-8"))
        missing = _missing_artifacts(
            location.base_dir,
            manifest,
            requested_platforms,
            with_assets=with_assets,
            with_screenshot=with_screenshot,
        )
        if not missing:
            log.info("缓存命中: %s", location.base_dir)
            return {
                "data_dir": str(location.base_dir),
                "from_cache": True,
                "elapsed_ms": int((time.time() - started) * 1000),
                "manifest": manifest,
            }
        log.info("缓存存在但缺失产物 %s，重新生成", missing)

    if (force_refresh or meta_unreliable) and location.base_dir.exists():
        log.info("清理缓存目录后重拉: %s", location.base_dir)
        shutil.rmtree(location.base_dir)

    location.base_dir.mkdir(parents=True, exist_ok=True)
    raw_dir = location.base_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    # 2. 数据采集（并行）
    log.info("并行拉取节点树 / 评论 / Variables...")
    with ThreadPoolExecutor(max_workers=3) as pool:
        fut_tree = pool.submit(fetch_tree, client, parsed_url.file_key, parsed_url.node_id)
        fut_comments = pool.submit(fetch_comments, client, parsed_url.file_key)
        fut_vars = pool.submit(fetch_variables, client, parsed_url.file_key)
        tree_resp = fut_tree.result()
        comments_raw = fut_comments.result()
        variables_raw = fut_vars.result()

    _write_json(raw_dir / "rest_api_tree.json", tree_resp)
    _write_json(raw_dir / "rest_api_comments.json", comments_raw)
    if variables_raw is not None:
        _write_json(raw_dir / "rest_api_variables.json", variables_raw)

    # 3. 数据清洗
    log.info("清洗节点树...")
    document = extract_root_document(tree_resp, parsed_url.node_id)
    nodes, root_id = flatten(document)
    log.info("规范化后节点数: %d", len(nodes))

    screen_kind = tag_hints(nodes, root_id)
    log.info("屏幕机型推断: %s", screen_kind)

    index = build_index(nodes, root_id)

    # 4. 评论匹配 + 安全检查
    safety_checker = build_safety_checker()
    log.info("匹配评论 (%d 条)...", len(comments_raw))
    comment_pkg = match_all(comments_raw, nodes, safety_checker=safety_checker)

    for nid, cids in comment_pkg["by_node"].items():
        if nid in nodes:
            nodes[nid].setdefault("comments", []).extend(cids)

    iconfont_overrides = _apply_icon_corrections(comment_pkg["comments"], nodes)
    if iconfont_overrides:
        log.info("评论修正了 %d 个 iconfont symbol", iconfont_overrides)

    unsafe_count = sum(1 for c in comment_pkg["comments"].values() if not c.get("is_safe", True))
    if unsafe_count:
        warnings.append(f"{unsafe_count} comment(s) marked is_safe=false (skipped for icon corrections)")

    # 5. Variables
    variables_pkg = _normalize_variables(variables_raw)
    has_dark = variables_pkg.get("has_multiple_modes", False) if variables_pkg else False
    if has_dark:
        warnings.append(
            "Figma Variables 包含多个 Mode（如 Dark Mode），数据包仅记录所有值，但生成代码时需手动处理。"
        )

    # 6. 切图与截图
    export_node_ids = index["by_role"].get("export_asset", [])
    asset_count = len(export_node_ids)
    asset_manifests: dict[str, dict[str, Any]] = {}
    if with_assets and export_node_ids:
        asset_nodes = [{"node_id": nid, "name": nodes[nid].get("name", "")} for nid in export_node_ids]
        log.info("发现 %d 个切图节点", len(asset_nodes))
        asset_manifests = download_assets(
            client,
            parsed_url.file_key,
            asset_nodes,
            location.base_dir / "assets",
            platforms or ["ios"],
        )
        for platform, am in asset_manifests.items():
            failed = int(am.get("download_failed_count") or 0)
            if not failed:
                items = am.get("items") or {}
                failed = sum(1 for it in items.values() if not (it.get("files") or []))
            if failed:
                warnings.append(f"asset download failed for {failed} node(s) on platform={platform}")

    screenshot_path: Path | None = None
    if with_screenshot:
        log.info("生成设计稿截图 (scale=%s)...", cfg.default_screenshot_scale)
        screenshot_path = fetch_screenshot(
            client,
            parsed_url.file_key,
            parsed_url.node_id,
            location.base_dir / "screenshot.png",
            scale=cfg.default_screenshot_scale,
        )
        if screenshot_path is None:
            warnings.append("screenshot download failed")

    # 7. 写出
    design = {
        "schema_version": SCHEMA_VERSION,
        "root_node_id": root_id,
        "nodes": nodes,
    }
    _write_json(location.base_dir / "design.json", design)

    index_out = {"schema_version": SCHEMA_VERSION, **index}
    _write_json(location.base_dir / "index.json", index_out)

    comments_out = {"schema_version": SCHEMA_VERSION, **comment_pkg}
    _write_json(location.base_dir / "comments.json", comments_out)

    if variables_pkg:
        _write_json(location.base_dir / "variables.json", {"schema_version": SCHEMA_VERSION, **variables_pkg})

    audit_pkg = build_audit(nodes)
    audit_out = {"schema_version": SCHEMA_VERSION, **audit_pkg}
    _write_json(location.base_dir / "audit.json", audit_out)

    type_counts: dict[str, int] = {}
    iconfont_count = len(index["by_role"].get("iconfont", []))
    for n in nodes.values():
        t = n.get("type", "?")
        type_counts[t] = type_counts.get(t, 0) + 1

    root_node = nodes.get(root_id) or {}
    root_abs = (root_node.get("frame") or {}).get("absolute") or {}
    screen_size = {
        "w": int(round(root_abs.get("w", 0) or 0)),
        "h": int(round(root_abs.get("h", 0) or 0)),
    }

    manifest = {
        "schema_version": SCHEMA_VERSION,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "generator": f"{GENERATOR_NAME}@{__version__}",
        "source": {
            "file_key": parsed_url.file_key,
            "root_node_id": parsed_url.node_id,
            "url": parsed_url.raw_url,
            "file_name": file_name,
            "last_modified": last_modified,
            "version_hash": location.version_hash,
        },
        "summary": {
            "screen_size": screen_size,
            "total_nodes": len(nodes),
            "node_type_counts": type_counts,
            "asset_count": asset_count,
            "iconfont_count": iconfont_count,
            "comment_count": len(comments_raw),
            "comment_unmatched_count": len(comment_pkg["unmatched"]),
            "has_dark_mode": has_dark,
            "warnings": warnings,
            "audit": audit_pkg["summary"],
        },
        "mock": {
            "default_image_url": cfg.default_mock_image_url,
        },
        "files": {
            "design": "design.json",
            "index": "index.json",
            "comments": "comments.json",
            "audit": "audit.json",
            "variables": "variables.json" if variables_pkg else None,
            "screenshot": "screenshot.png" if screenshot_path and screenshot_path.exists() else None,
            "raw": "raw/",
            "assets": {
                platform: f"assets/{platform}/" for platform in asset_manifests
            } if asset_manifests else {},
        },
    }
    _write_json(location.manifest_path, manifest)

    eviction = evict_lru(keep_dir=location.base_dir)
    if eviction["removed"]:
        log.info(
            "LRU 淘汰: 释放 %.1f MB，删除 %d 个旧版本目录",
            eviction["freed_bytes"] / (1024 * 1024),
            len(eviction["removed"]),
        )

    return {
        "data_dir": str(location.base_dir),
        "from_cache": False,
        "elapsed_ms": int((time.time() - started) * 1000),
        "manifest": manifest,
    }


def _normalize_variables(raw: dict[str, Any] | None) -> dict[str, Any] | None:
    if not raw:
        return None

    meta = raw.get("meta") or {}
    var_collections = meta.get("variableCollections") or {}
    variables_dict = meta.get("variables") or {}

    modes_set: set[tuple[str, str]] = set()
    collections_out: dict[str, Any] = {}
    has_multiple = False

    for col_id, col in var_collections.items():
        col_modes = col.get("modes", [])
        if len(col_modes) > 1:
            has_multiple = True
        for m in col_modes:
            modes_set.add((m.get("modeId", ""), m.get("name", "")))

        vars_in_col = []
        for var_id, var in variables_dict.items():
            if var.get("variableCollectionId") != col_id:
                continue
            values_by_mode = var.get("valuesByMode") or {}
            normalized_values: dict[str, Any] = {}
            for mode_id, value in values_by_mode.items():
                normalized_values[mode_id] = value
            vars_in_col.append({
                "id": var_id,
                "name": var.get("name", ""),
                "type": var.get("resolvedType", ""),
                "values_by_mode": normalized_values,
            })

        collections_out[col.get("name", col_id)] = {
            "name": col.get("name", ""),
            "id": col_id,
            "variables": vars_in_col,
        }

    return {
        "modes": [{"id": mid, "name": name} for mid, name in sorted(modes_set)],
        "has_multiple_modes": has_multiple,
        "collections": collections_out,
    }


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _apply_icon_corrections(
    comments: dict[str, Any],
    nodes: dict[str, dict[str, Any]],
) -> int:
    """根据评论 icon_correction 覆盖目标节点的 iconfont.symbol。

    生效条件：
      - is_safe is True
      - confidence in (high, medium)
      - parsed.tags 含 iconfont 或 icon_correction
      - parsed.iconfont_name 非空
      - best_node_id 节点存在
    """
    import re
    SIZE_RE = re.compile(r"_(\d{1,3})$")

    count = 0
    for cid, c in comments.items():
        if c.get("is_safe") is False:
            continue
        match = c.get("match") or {}
        if match.get("confidence") not in ("high", "medium"):
            continue
        nid = match.get("best_node_id")
        if not nid or nid not in nodes:
            continue
        parsed = c.get("parsed") or {}
        tags = set(parsed.get("tags") or [])
        if not (tags & {"iconfont", "icon_correction"}):
            continue
        new_symbol = parsed.get("iconfont_name")
        if not new_symbol:
            continue

        node = nodes[nid]
        existing = node.get("iconfont")
        if existing:
            old_symbol = existing.get("symbol")
            if old_symbol == new_symbol:
                continue
            existing["symbol"] = new_symbol
            existing["source"] = "comment"
            existing["original_symbol"] = old_symbol
            existing["correction_comment_id"] = cid
            size = existing.get("size_hint")
            if size is None:
                m = SIZE_RE.search(new_symbol)
                if m:
                    size = int(m.group(1))
                    existing["size_hint"] = size
            for k in ("lib_hint", "objc_property", "font_call"):
                existing.pop(k, None)
        else:
            size = None
            m = SIZE_RE.search(new_symbol)
            if m:
                size = int(m.group(1))
            node["iconfont"] = {
                "symbol": new_symbol,
                "source": "comment",
                "correction_comment_id": cid,
                **({"size_hint": size} if size else {}),
            }
            role = node.setdefault("_role", {})
            role["is_iconfont"] = True
        count += 1
    return count


def _missing_artifacts(
    base_dir: Path,
    manifest: dict[str, Any],
    requested_platforms: list[str],
    with_assets: bool,
    with_screenshot: bool,
) -> list[str]:
    """检查缓存目录是否齐全：截图、各 platform 切图 manifest 必须都在。"""
    missing: list[str] = []

    for must in ("design.json", "index.json", "comments.json", "audit.json"):
        if not (base_dir / must).exists():
            missing.append(must)

    if with_screenshot and not (base_dir / "screenshot.png").exists():
        missing.append("screenshot.png")

    if with_assets and manifest.get("summary", {}).get("asset_count", 0) > 0:
        for p in requested_platforms:
            if not (base_dir / "assets" / p / "manifest.json").exists():
                missing.append(f"assets/{p}/manifest.json")

    return missing

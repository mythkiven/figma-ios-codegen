"""数据包契约测试（不依赖本机 Figma cache）。

使用 tests/fixtures/minimal_package/，CI 必跑。
真实 cache 冒烟见 test_data_package_smoke.py（无 cache 时 skip）。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "minimal_package"
SCHEMA_PATH = ROOT / "schema" / "data_package.schema.json"
SUPPORTED_SCHEMA_VERSION = "1.0.0"

sys.path.insert(0, str(ROOT))


def _load(name: str) -> dict:
    return json.loads((FIXTURE / name).read_text(encoding="utf-8"))


def test_fixture_required_json_files_exist() -> None:
    for name in ("manifest.json", "design.json", "index.json", "comments.json", "audit.json"):
        assert (FIXTURE / name).is_file(), name


def test_fixture_schema_versions() -> None:
    for name in ("manifest.json", "design.json", "index.json", "comments.json", "audit.json"):
        data = _load(name)
        assert data.get("schema_version") == SUPPORTED_SCHEMA_VERSION, name


def test_fixture_manifest_summary_keys() -> None:
    summary = _load("manifest.json")["summary"]
    for key in (
        "screen_size",
        "total_nodes",
        "iconfont_count",
        "asset_count",
        "comment_count",
        "has_dark_mode",
        "warnings",
    ):
        assert key in summary, key
    ss = summary["screen_size"]
    assert ss["w"] > 0 and ss["h"] > 0


def test_fixture_design_json_matches_schema() -> None:
    try:
        import jsonschema
    except ImportError:
        # 无 jsonschema 时做最小结构断言，不 skip 整条契约
        data = _load("design.json")
        assert "nodes" in data and data["root_node_id"] in data["nodes"]
        return
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    data = _load("design.json")
    jsonschema.validate(data, schema)


def test_fixture_assets_manifest_uses_node_id_keys() -> None:
    data = json.loads((FIXTURE / "assets" / "ios" / "manifest.json").read_text(encoding="utf-8"))
    assert data["platform"] == "ios"
    for nid, item in (data.get("items") or {}).items():
        assert item["node_id"] == nid
        assert "asset_name" in item


def test_fixture_layout_role_index_and_vector_geometry() -> None:
    design = _load("design.json")
    nodes = design["nodes"]
    root = nodes[design["root_node_id"]]
    assert root["_layout_hint"]["screen_kind"] == "iphone_x"

    idx = _load("index.json")
    for k in ("list_container", "sticky_top", "sticky_bottom", "iconfont", "export_asset"):
        assert k in idx["by_role"]

    vec = nodes["1:4"]
    assert "vector_geometry" in vec
    assert vec["vector_geometry"]["fill_paths"][0]["data"].startswith("M0")


def test_fixture_iconfont_no_host_binding_fields() -> None:
    ic = _load("design.json")["nodes"]["1:3"]["iconfont"]
    assert ic["symbol"] == "icon_close_24"
    assert ic["source"] == "comment"
    for k in ("lib_hint", "objc_property", "font_call"):
        assert k not in ic


def test_fixture_comment_icon_correction_applied() -> None:
    comments = _load("comments.json")
    design = _load("design.json")
    c = comments["comments"]["c1"]
    nid = c["match"]["best_node_id"]
    assert design["nodes"][nid]["iconfont"]["symbol"] == c["parsed"]["iconfont_name"]
    assert design["nodes"][nid]["iconfont"]["source"] == "comment"


def test_build_lock_acquire_release(tmp_path: Path) -> None:
    from src.cache.build_lock import package_build_lock

    lock_dir = tmp_path / "locks"
    with package_build_lock(lock_dir):
        assert (lock_dir / ".build.lock").exists()

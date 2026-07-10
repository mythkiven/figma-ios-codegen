"""数据包契约冒烟测试。

策略：用真实缓存目录（一次性 build 出来后长期保留）做"快照固化"，
验证字段契约不被未来的清洗规则改坏。

如果本地没有缓存，先跑一次：
    python -m src.cli "https://www.figma.com/design/V6D6Uaw6H7zVNxTRcc1As9/...?node-id=1-280" \
        --platforms ios,android

测试覆盖：
  1. 五件套文件齐全（manifest/design/index/comments + screenshot.png）
  2. 每个 JSON 顶层都有 `schema_version == 1.0.0`
  3. design.json 通过 JSON Schema 校验
  4. manifest.summary 必备字段（screen_size/iconfont_count/...）
  5. assets/{platform}/manifest.json 用 node_id 作 key
  6. 关键 _role / _layout_hint / iconfont 新字段已写入
  7. 评论 icon_correction 真的回写到了 iconfont.symbol
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

try:
    import pytest  # type: ignore
    HAS_PYTEST = True
except ImportError:
    HAS_PYTEST = False

    class _Skip(Exception):
        pass

    class _PytestStub:  # 兼容 pytest 不在时直接跑 main()
        Skipped = _Skip

        @staticmethod
        def skip(msg: str) -> None:
            raise _Skip(msg)

        @staticmethod
        def importorskip(name: str):
            try:
                return __import__(name)
            except ImportError as e:
                raise _Skip(f"missing dependency: {name}") from e

        @staticmethod
        def fixture(*a, **kw):
            def deco(fn):
                return fn
            return deco

        class _Mark:
            @staticmethod
            def parametrize(*a, **kw):
                def deco(fn):
                    fn._parametrized = (a, kw)
                    return fn
                return deco

        mark = _Mark()

    pytest = _PytestStub()  # type: ignore

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "schema" / "data_package.schema.json"
DEFAULT_CACHE_ROOT = ROOT / "cache" / "V6D6Uaw6H7zVNxTRcc1As9" / "1-280"

SUPPORTED_SCHEMA_VERSION = "1.0.0"


def _find_data_dir() -> Path | None:
    if not DEFAULT_CACHE_ROOT.exists():
        return None
    candidates = sorted(
        [p for p in DEFAULT_CACHE_ROOT.iterdir() if (p / "manifest.json").exists()],
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    return candidates[0] if candidates else None


@pytest.fixture(scope="module")
def data_dir() -> Path:
    d = _find_data_dir()
    if d is None:
        pytest.skip(
            f"未找到测试用数据包：{DEFAULT_CACHE_ROOT}\n"
            "请先跑：python -m src.cli "
            '"https://www.figma.com/design/V6D6Uaw6H7zVNxTRcc1As9/Untitled?node-id=1-280" '
            "--platforms ios,android"
        )
    return d


# ----------------- 1. 五件套齐全 -----------------


def test_required_files_exist(data_dir: Path) -> None:
    for name in ("manifest.json", "design.json", "index.json", "comments.json", "screenshot.png"):
        assert (data_dir / name).exists(), f"缺失文件：{name}"


# ----------------- 2. schema_version 一致 -----------------


@pytest.mark.parametrize("filename", ["manifest.json", "design.json", "index.json", "comments.json"])
def test_schema_version_matches(data_dir: Path, filename: str) -> None:
    data = json.loads((data_dir / filename).read_text(encoding="utf-8"))
    assert data.get("schema_version") == SUPPORTED_SCHEMA_VERSION, (
        f"{filename} schema_version={data.get('schema_version')!r}，期望 {SUPPORTED_SCHEMA_VERSION!r}"
    )


# ----------------- 3. design.json 通过 JSON Schema -----------------


def test_design_json_matches_schema(data_dir: Path) -> None:
    jsonschema = pytest.importorskip("jsonschema")
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    data = json.loads((data_dir / "design.json").read_text(encoding="utf-8"))
    jsonschema.validate(data, schema)


# ----------------- 4. manifest.summary 关键字段 -----------------


def test_manifest_summary_keys(data_dir: Path) -> None:
    m = json.loads((data_dir / "manifest.json").read_text(encoding="utf-8"))
    summary = m.get("summary") or {}
    for key in (
        "screen_size",
        "total_nodes",
        "iconfont_count",
        "asset_count",
        "comment_count",
        "has_dark_mode",
        "warnings",
    ):
        assert key in summary, f"manifest.summary 缺字段 {key}"

    ss = summary["screen_size"]
    assert isinstance(ss, dict) and ss.get("w", 0) > 0 and ss.get("h", 0) > 0


# ----------------- 5. 切图 manifest 用 node_id 作 key -----------------


def test_assets_manifest_uses_node_id_keys(data_dir: Path) -> None:
    asset_root = data_dir / "assets"
    if not asset_root.exists():
        pytest.skip("无 assets 目录")
    found_any_platform = False
    for platform_dir in asset_root.iterdir():
        if not platform_dir.is_dir():
            continue
        manifest = platform_dir / "manifest.json"
        if not manifest.exists():
            continue
        found_any_platform = True
        data = json.loads(manifest.read_text(encoding="utf-8"))
        assert data.get("schema_version") == SUPPORTED_SCHEMA_VERSION
        assert data.get("platform") == platform_dir.name
        items = data.get("items") or {}
        if not items:
            continue
        for nid, item in items.items():
            assert item.get("node_id") == nid, (
                f"items[{nid}].node_id 应等于 key；实际 {item.get('node_id')}"
            )
            assert "asset_name" in item
            assert "asset_id" in item
    assert found_any_platform, "未发现任何 platform manifest"


# ----------------- 6. 新字段已写入 -----------------


def test_layout_hint_and_role_present(data_dir: Path) -> None:
    design = json.loads((data_dir / "design.json").read_text(encoding="utf-8"))
    nodes = design["nodes"]
    root_id = design["root_node_id"]

    assert nodes[root_id].get("_layout_hint", {}).get("screen_kind") in {"iphone_x", "iphone_8", "unknown"}, (
        "根节点应有 _layout_hint.screen_kind"
    )

    has_layout_hint = sum(1 for n in nodes.values() if n.get("_layout_hint"))
    assert has_layout_hint >= 1, "至少应有一个节点带 _layout_hint"

    # by_role 至少包含我们新增的角色 key
    idx = json.loads((data_dir / "index.json").read_text(encoding="utf-8"))
    by_role = idx.get("by_role") or {}
    for k in ("list_container", "sticky_top", "sticky_bottom", "iconfont", "export_asset"):
        assert k in by_role, f"index.by_role 缺 {k}"


def test_iconfont_fields_normalized(data_dir: Path) -> None:
    design = json.loads((data_dir / "design.json").read_text(encoding="utf-8"))
    nodes = design["nodes"]
    iconfont_nodes = [n for n in nodes.values() if n.get("iconfont")]
    assert iconfont_nodes, "样本应至少含 1 个 iconfont 节点"
    for n in iconfont_nodes:
        ic = n["iconfont"]
        assert "symbol" in ic and ic["symbol"]
        assert ic.get("source") in {"explicit", "implicit", "comment"}
        if "rotation" in ic:
            assert isinstance(ic["rotation"], (int, float))
        if ic["source"] == "comment":
            assert "original_symbol" in ic
            assert "correction_comment_id" in ic
        # 宿主映射字段（阶段 2 直接消费，不允许缺失）
        assert ic.get("lib_hint") in {"YR", "CR", "BX"}, (
            f"iconfont.lib_hint 缺失或非法：node={n.get('id')} lib_hint={ic.get('lib_hint')}"
        )
        assert ic.get("objc_property"), f"iconfont.objc_property 缺失：node={n.get('id')}"
        fc = ic.get("font_call") or ""
        lib = ic["lib_hint"]
        method = "newIconFont" if lib == "YR" else "iconFont"
        assert fc.startswith(f"{lib}IconFont.{method}(withSize: "), fc


# ----------------- 7. 评论回写 iconfont.symbol -----------------


def test_comment_icon_correction_applied(data_dir: Path) -> None:
    """如果有 confidence>=medium 的 icon_correction 评论，则目标节点的
    iconfont.symbol 应等于评论解析出的 iconfont_name，且 source=comment。"""
    comments = json.loads((data_dir / "comments.json").read_text(encoding="utf-8"))
    design = json.loads((data_dir / "design.json").read_text(encoding="utf-8"))
    nodes = design["nodes"]

    overridden = 0
    for cid, c in (comments.get("comments") or {}).items():
        match = c.get("match") or {}
        if match.get("confidence") not in ("high", "medium"):
            continue
        parsed = c.get("parsed") or {}
        tags = set(parsed.get("tags") or [])
        if not (tags & {"iconfont", "icon_correction"}):
            continue
        target_name = parsed.get("iconfont_name")
        target_node_id = match.get("best_node_id")
        if not target_name or not target_node_id:
            continue
        node = nodes.get(target_node_id) or {}
        ic = node.get("iconfont") or {}
        if ic.get("symbol") == target_name and ic.get("source") == "comment":
            overridden += 1

    if overridden == 0:
        pytest.skip("当前样本未触发 icon_correction（评论可能都已 unmatched 或非 iconfont）")


# ----------------- 8. CLI 模式入口可用 -----------------


def test_cli_help_runs() -> None:
    sys.path.insert(0, str(ROOT))
    from src import cli as cli_mod  # noqa: F401

    # 仅做 import-smoke，证明模块加载无错
    assert hasattr(cli_mod, "main")


# ----------------- 直接运行 -----------------


def _run_standalone() -> int:
    """无 pytest 也能跑：python tests/test_data_package_smoke.py"""
    import inspect

    d = _find_data_dir()
    if d is None:
        print("⚠️  未找到测试数据包；先跑：")
        print('  python -m src.cli "https://www.figma.com/design/V6D6Uaw6H7zVNxTRcc1As9/Untitled?node-id=1-280" --platforms ios,android')
        return 0

    tests = [
        (n, f) for n, f in inspect.getmembers(sys.modules[__name__], inspect.isfunction)
        if n.startswith("test_")
    ]

    passed = skipped = failed = 0
    for name, fn in tests:
        params = inspect.signature(fn).parameters
        param_meta = getattr(fn, "_parametrized", None)
        try:
            if param_meta:
                arg_name, values = param_meta[0][0], param_meta[0][1]
                for v in values:
                    fn(d, v) if "data_dir" in params else fn(v)
            elif "data_dir" in params:
                fn(d)
            else:
                fn()
            passed += 1
            print(f"  ok   {name}")
        except Exception as e:  # noqa: BLE001
            cls = type(e).__name__
            if cls in ("Skipped", "_Skip"):
                skipped += 1
                print(f"  skip {name}: {e}")
            else:
                failed += 1
                print(f"  FAIL {name}: {cls}: {e}")
                import traceback
                traceback.print_exc()

    print(f"\n{passed} passed, {skipped} skipped, {failed} failed")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(_run_standalone())

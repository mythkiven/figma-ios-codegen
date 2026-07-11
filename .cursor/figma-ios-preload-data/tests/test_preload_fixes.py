"""新增回归：iOS Contents.json、评论安全、Retry-After、icon 回写 is_safe。"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.assets.downloader import _ios_contents_json
from src.fetch.api_client import _parse_retry_after_seconds
from src.match.comment_safety import build_safety_checker
from src.pipeline import _apply_icon_corrections


def test_ios_contents_json_only_lists_downloaded_scales() -> None:
    raw = _ios_contents_json("img_abc", [{"scale": 2.0, "path": "x@2x.png"}])
    data = json.loads(raw)
    filenames = [i.get("filename") for i in data["images"] if i.get("filename")]
    assert filenames == ["img_abc@2x.png"]
    assert data["info"]["author"] == "figma-ios-preload-data"


def test_parse_retry_after_seconds() -> None:
    assert _parse_retry_after_seconds("12") == 12.0
    assert _parse_retry_after_seconds("") is None
    assert _parse_retry_after_seconds("nope") is None


def test_safety_checker_blocks_keyword() -> None:
    checker = build_safety_checker(
        Path(__file__).resolve().parents[2] / "config" / "figma-ios-comment_security.json"
    )
    assert checker is not None
    ok, reason = checker("正常改字号")
    assert ok is True
    bad, reason2 = checker("别写 [self foo]")
    assert bad is False
    assert reason2 and "blocked_keyword" in reason2


def test_apply_icon_corrections_skips_unsafe() -> None:
    nodes = {
        "n1": {"id": "n1", "iconfont": {"symbol": "old_24", "size_hint": 24}},
    }
    comments = {
        "c1": {
            "is_safe": False,
            "match": {"best_node_id": "n1", "confidence": "high"},
            "parsed": {"tags": ["iconfont"], "iconfont_name": "new_24"},
        }
    }
    assert _apply_icon_corrections(comments, nodes) == 0
    assert nodes["n1"]["iconfont"]["symbol"] == "old_24"

    comments["c1"]["is_safe"] = True
    assert _apply_icon_corrections(comments, nodes) == 1
    assert nodes["n1"]["iconfont"]["symbol"] == "new_24"

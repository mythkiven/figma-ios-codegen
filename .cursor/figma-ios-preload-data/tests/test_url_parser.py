"""url_parser 单元测试。

覆盖 5 种 Figma URL 格式 + node_id 转义 + 边界情况。
不依赖 pytest，可以直接 `python tests/test_url_parser.py`。
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.fetch.url_parser import parse_url


# ----------------- design URL -----------------

def test_design_with_node_id() -> None:
    u = parse_url(
        "https://www.figma.com/design/V6D6Uaw6H7zVNxTRcc1As9/Untitled?node-id=1-280&t=abc"
    )
    assert u.file_key == "V6D6Uaw6H7zVNxTRcc1As9"
    assert u.node_id == "1:280", u.node_id
    assert u.file_name == "Untitled"


def test_design_without_node_id() -> None:
    u = parse_url("https://www.figma.com/design/ABCDEF1234/MyFile")
    assert u.file_key == "ABCDEF1234"
    assert u.node_id is None
    assert u.file_name == "MyFile"


# ----------------- file URL（旧版） -----------------

def test_file_url() -> None:
    u = parse_url("https://www.figma.com/file/ABCDEF/Old?node-id=10-20")
    assert u.file_key == "ABCDEF"
    assert u.node_id == "10:20"


# ----------------- branch URL -----------------

def test_branch_url_uses_branch_key() -> None:
    """branch 模式下 file_key 应替换为 branchKey（数据包以 branchKey 为唯一键）。"""
    u = parse_url(
        "https://www.figma.com/design/MAINKEY/branch/BRANCHKEY/MyFile?node-id=1-2"
    )
    assert u.file_key == "BRANCHKEY", u.file_key
    assert u.node_id == "1:2"


# ----------------- FigJam / Make（应拒绝） -----------------

def test_board_url_rejected() -> None:
    raised = False
    try:
        parse_url("https://www.figma.com/board/JAMKEY/JamName?node-id=0-1")
    except ValueError as e:
        raised = True
        assert "board" in str(e).lower() or "不支持" in str(e)
    assert raised


def test_make_url_rejected() -> None:
    raised = False
    try:
        parse_url("https://www.figma.com/make/MAKEKEY123/MakeName")
    except ValueError as e:
        raised = True
        assert "make" in str(e).lower() or "不支持" in str(e)
    assert raised


# ----------------- node_id 转义 -----------------

def test_node_id_dash_to_colon() -> None:
    u = parse_url("https://www.figma.com/design/X/Y?node-id=12-34")
    assert u.node_id == "12:34"


def test_node_id_with_complex_segment() -> None:
    """图层 ID 形如 I1-407;2-7337（INSTANCE 内部节点）。"""
    u = parse_url("https://www.figma.com/design/X/Y?node-id=I1-407%3B2-7337")
    # parse_qs 已解码 %3B → ;，url_parser 只把 - 换成 :
    assert u.node_id == "I1:407;2:7337", u.node_id


def test_node_id_keeps_extra_query_params() -> None:
    u = parse_url("https://www.figma.com/design/X/Y?t=abc&node-id=1-2&p=f")
    assert u.node_id == "1:2"


# ----------------- 错误用例 -----------------

def test_invalid_url_raises() -> None:
    raised = False
    try:
        parse_url("https://example.com/not-figma")
    except ValueError:
        raised = True
    assert raised, "非 Figma URL 应抛 ValueError"


def test_invalid_protocol_raises() -> None:
    raised = False
    try:
        parse_url("ftp://www.figma.com/design/X/Y")
    except ValueError:
        raised = True
    assert raised, "ftp 协议应抛 ValueError"


def test_http_protocol_supported() -> None:
    """http 也允许（regex 用 `https?:`）。"""
    u = parse_url("http://www.figma.com/design/X/Y?node-id=1-2")
    assert u.file_key == "X"


def test_no_www_supported() -> None:
    u = parse_url("https://figma.com/design/X/Y?node-id=1-2")
    assert u.file_key == "X"


# ----------------- standalone runner -----------------

def _run_all() -> int:
    import inspect
    cur_module = sys.modules[__name__]
    fns = [(n, f) for n, f in inspect.getmembers(cur_module, inspect.isfunction) if n.startswith("test_")]
    passed = failed = 0
    for name, fn in fns:
        try:
            fn()
            passed += 1
            print(f"  ok   {name}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"  FAIL {name}: {type(e).__name__}: {e}")
    print(f"\n{passed} passed, {failed} failed")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(_run_all())

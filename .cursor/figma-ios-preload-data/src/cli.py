"""CLI 入口：python -m src.cli <figma_url> [选项]"""

from __future__ import annotations

import argparse
import logging
import sys

from ._self_check import assert_self_check_or_exit


def main() -> int:
    assert_self_check_or_exit()

    from .pipeline import build_data_package

    parser = argparse.ArgumentParser(
        prog="figma-ios-preload-data",
        description="把 Figma 链接转换成确定性数据包（阶段 1，无大模型）。",
    )
    parser.add_argument(
        "url",
        nargs="?",  # 配合 --self-check-only 时可以省略
        help=(
            "Figma 链接（必须包含 ?node-id=...）。"
            "在 Figma 中点击目标画板，右上角 Share → Copy link 拿到的 URL 才带 node-id。"
        ),
    )
    parser.add_argument(
        "--platforms",
        default="ios",
        help="切图平台，逗号分隔。正式支持：ios。android/harmony/kuikly 仅为占位打包。",
    )
    parser.add_argument("--force-refresh", action="store_true", help="忽略缓存重新拉取。")
    parser.add_argument("--no-screenshot", action="store_true", help="不生成设计稿截图。")
    parser.add_argument("--no-assets", action="store_true", help="不下载切图（仅生成 JSON）。")
    parser.add_argument("--verbose", "-v", action="store_true", help="详细日志。")
    parser.add_argument(
        "--self-check-only",
        action="store_true",
        help="只跑自检，校验所有必需模块齐全后退出（CI / 部署校验用）。",
    )
    args = parser.parse_args()

    if args.self_check_only:
        print("✅ 自检通过：所有必需模块均可导入。")
        return 0

    if not args.url:
        parser.error("缺少 figma URL 参数（除非使用 --self-check-only）")

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )

    platforms = [p.strip() for p in args.platforms.split(",") if p.strip()]

    try:
        result = build_data_package(
            url=args.url,
            platforms=platforms,
            force_refresh=args.force_refresh,
            with_screenshot=not args.no_screenshot,
            with_assets=not args.no_assets,
        )
    except ValueError as e:
        # 业务层可预期错误（URL 缺 node-id、token 未配置等）→ 简洁提示，不打堆栈
        print()
        print("=" * 70)
        print("❌ 数据包生成失败")
        print("=" * 70)
        print(str(e))
        print()
        return 1
    except Exception as e:
        # 其它非预期错误 → 完整堆栈便于排查
        logging.exception("流水线失败: %s", e)
        return 1

    print()
    print("=" * 70)
    print("✅ 数据包生成成功")
    print("=" * 70)
    print(f"  data_dir   : {result['data_dir']}")
    print(f"  from_cache : {result['from_cache']}")
    print(f"  elapsed    : {result['elapsed_ms']} ms")
    print()
    summary = result["manifest"]["summary"]
    print("摘要:")
    print(f"  总节点数      : {summary['total_nodes']}")
    print(f"  评论数        : {summary['comment_count']} (未匹配 {summary['comment_unmatched_count']})")
    print(f"  切图数        : {summary['asset_count']}")
    print(f"  iconfont 数   : {summary['iconfont_count']}")
    print(f"  多 Mode       : {summary['has_dark_mode']}")
    audit = summary.get("audit") or {}
    if audit.get("high_risk_total"):
        print()
        print(f"⚠️  高风险字段（必读 audit.json，阶段 2 LLM 不得跳过）:")
        print(f"  非默认 opacity      : {audit.get('non_default_opacity_count', 0)}")
        print(f"  非 SOLID 填充       : {audit.get('non_solid_fills_count', 0)}")
        print(f"  非 SOLID 边框       : {audit.get('non_solid_strokes_count', 0)}")
        print(f"  阴影/模糊 effects   : {audit.get('with_effects_count', 0)}")
        print(f"  非标准字体         : {audit.get('non_standard_fonts_count', 0)}")
        print(f"  非 0 字距           : {audit.get('letter_spacing_count', 0)}")
        print(f"  非 NORMAL 混合模式  : {audit.get('non_normal_blend_modes_count', 0)}")
        print(f"  列表容器(必CV)     : {audit.get('list_containers_count', 0)}")
        print(f"  列表关键词命中     : {audit.get('list_keyword_hits_count', 0)}")
        print(f"  chip 群(必CV)      : {audit.get('chip_group_hits_count', 0)}  ⚠ 父异构+子段同构≥4")
        print(f"  切图含语义子节点   : {audit.get('export_asset_with_semantic_children_count', 0)}  ⚠ 禁止整组切图")
    if summary.get("warnings"):
        print()
        print("⚠️  警告:")
        for w in summary["warnings"]:
            print(f"  - {w}")
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())

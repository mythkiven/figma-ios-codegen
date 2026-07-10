"""figma-data-mcp 启动自检。

在 CLI 入口启动时跑一次，确保所有「必需子模块」都存在且可 import。
任何缺失立刻 fail，并打印**确切**的修复指引——不让下游 LLM 自己瞎猜或重写。

为什么要这么做？
- hub 仓库历史上发生过：`.gitignore` 写了裸 `cache/`，把 `src/cache/` 一起 ignore 掉，
  导致 Pod 工程从 hub clone 下来时缺关键模块；
- 缺模块时 ImportError 的报错信息容易被下游 agent 误诊为「LLM 重写补一份」，
  造成更严重的隐蔽 bug（哈希算法/字段结构悄悄变化）；
- 通过显式清单 + 自检，把「缺什么」从模糊的 ImportError 变成强定位 + 强告警。

维护规则：
- 新增子模块时，在 REQUIRED_MODULES 末尾追加一行；
- 删除子模块时，同步删本清单；
- 这个清单是 hub 的「自我合约」，CI 可以用 `python3 -m src._self_check` 单独跑。
"""

from __future__ import annotations

import importlib
import sys

REQUIRED_MODULES: tuple[str, ...] = (
    # 顶层
    "src.cli",
    "src.config",
    "src.pipeline",
    # cache 子包（曾经被 .gitignore 误伤）
    "src.cache",
    "src.cache.store",
    # fetch 子包
    "src.fetch",
    "src.fetch.api_client",
    "src.fetch.comments_fetcher",
    "src.fetch.image_fetcher",
    "src.fetch.token_pool",
    "src.fetch.tree_fetcher",
    "src.fetch.url_parser",
    "src.fetch.variables_fetcher",
    # normalize 子包
    "src.normalize",
    "src.normalize.audit",
    "src.normalize.auto_layout",
    "src.normalize.colors",
    "src.normalize.effects",
    "src.normalize.flattener",
    "src.normalize.hint_tagger",
    "src.normalize.iconfont_detector",
    "src.normalize.index_builder",
    "src.normalize.role_tagger",
    "src.normalize.typography",
    # match 子包
    "src.match",
    "src.match.comment_matcher",
    "src.match.comment_parser",
    # assets 子包
    "src.assets",
    "src.assets.downloader",
    "src.assets.naming",
)


def run_self_check() -> list[str]:
    """逐个 import REQUIRED_MODULES，返回失败模块名列表。"""
    missing: list[str] = []
    for mod in REQUIRED_MODULES:
        try:
            importlib.import_module(mod)
        except ImportError:
            missing.append(mod)
    return missing


def assert_self_check_or_exit() -> None:
    """CLI 入口调用：自检失败 → 打印诊断指引 + sys.exit(2)。"""
    missing = run_self_check()
    if not missing:
        return

    print()
    print("=" * 70)
    print("❌ figma-data-mcp 自检失败：以下模块缺失")
    print("=" * 70)
    for m in missing:
        print(f"  - {m}")
    print()
    print("可能原因（按概率排序）:")
    print("  1. 安装/拷贝不完整 —— 常见根因是 .gitignore 裸路径模式")
    print("     把源码目录误伤了（如 `cache/` 同时匹配 src/cache/）。")
    print("  2. 目录拷贝过程中断。")
    print()
    print("修复步骤:")
    print("  a. 检查本目录 .gitignore 是否含裸路径模式（cache/、")
    print("     match/ 等），改为根锚定（/cache/）后补齐缺失文件。")
    print("  b. 从本开源仓库重新拷贝完整的 figma-ios-preload-data/。")
    print("  c. 如仍不行，对照仓库 src/ 树逐文件核对缺失模块。")
    print()
    print("⛔ 严禁用 LLM 凭空生成缺失模块的 .py 文件 —— 历史上发生过")
    print("   生成的近似代码在哈希算法、cache key 计算上与真实版本不兼容，")
    print("   造成隐蔽的缓存错乱。详见 .cursor/rules/figma-ios-codegen-workflow.mdc §1.5。")
    print()
    sys.exit(2)


if __name__ == "__main__":
    missing = run_self_check()
    if missing:
        print(f"FAIL: missing {len(missing)} modules:")
        for m in missing:
            print(f"  - {m}")
        sys.exit(1)
    print(f"OK: all {len(REQUIRED_MODULES)} required modules importable")

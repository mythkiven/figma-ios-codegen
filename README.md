# Figma → iOS UIKit Skills

开源范围：**仅 `.cursor/`**（skills + rules + 阶段 1 数据包工具）。

公司内部的 CLI driver、内网缓存代理、Pod 同步脚本等**不在本仓库**。

## 目录

```
.cursor/
├── skills/                  # Figma → iOS 代码生成 skills（核心）
├── rules/                   # 工作流规则（全量还原、双路径等）
├── figma-ios-preload-data/  # 阶段 1：Figma URL → 规范化数据包（零 LLM）
└── config/                  # 评论安全等辅助配置
```

## 快速开始

```bash
# 1. 配置 Figma Token
cp .cursor/figma-ios-preload-data/config.example.json \
   .cursor/figma-ios-preload-data/config.json
# 编辑 config.json，填入 figma_tokens

# 2. 生成数据包
cd .cursor/figma-ios-preload-data
python3 -m src.cli "https://www.figma.com/design/<fileKey>/...?node-id=1-280" \
    --platforms ios

# 3. 在 Cursor / Claude Code / Codex 等中按 Agent 规则生成 iOS UI 代码
```

跨客户端流程说明见根目录 **`AGENTS.md`**（Claude Code 经 **`CLAUDE.md`** → `@AGENTS.md`）。Cursor 另加载 `.cursor/rules/figma-ios-codegen-workflow.mdc`。

## 宿主绑定

跨项目复用时改 `.cursor/bindings/`（**当前已填入企业示例映射**，见 `examples/lux/`）：

1. `color_map.json` / `font_map.json` / `iconfont_map.json` — 命中输出代码，未命中 UIKit
2. `host.json` — 基类、类前缀、导航策略、屏宽工具等

备份副本：`bindings/examples/lux/`。说明见 `bindings/README.md`。

## 安全

- `config.json` / `proxy_config.json` 含密钥，已加入 `.gitignore`，请用 `*.example.json` 复制后本地填写。
- 切勿把真实 Figma Personal Access Token 提交到 git。

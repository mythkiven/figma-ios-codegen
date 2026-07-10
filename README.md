# Figma → iOS UIKit（Agent Skills）

把 Figma 设计稿变成 **基础 UIKit 代码** 的开源工具包：阶段 1 用 Python 预解析出数据包，阶段 2 用 Cursor / Claude / Codex 等 Agent 按 skills 生成 Swift。

> **本仓库不是 MCP server。** 目录名若含 `mcp` 仅为历史命名；默认用法是本地 CLI + Agent skills。可选的 `fetch_figma_design` MCP 需自行实现（见 `docs/MCP_INTERFACE.md`）。

开源范围：`.cursor/`（skills、rules、bindings、预解析 CLI）+ 根目录 Agent 入口（`AGENTS.md` / `CLAUDE.md`）。  
公司内部的 driver、内网代理、Pod 同步等**不在本仓库**。

许可证：[MIT](./LICENSE)

## 目录

```
.cursor/
├── skills/                  # Figma → iOS 代码生成 skills
├── rules/                   # 工作流规则（与 AGENTS.md 对齐）
├── bindings/                # 宿主定制（host + color/font/iconfont map）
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

跨项目复用时改 [`.cursor/bindings/`](.cursor/bindings/README.md)（当前默认 **MK** 示例，备份 `examples/mk/`）：

1. `color_map.json` → 如 `MKUIStyle.mk_c*()`；未命中 UIKit  
2. `font_map.json` → 如 `MKUIStyle.mk_f*()`；未命中 UIKit  
3. `iconfont_map.json` → 如 `MKIconFont.shared().mk_*`  
4. `host.json` → 如 `MK` / `MKBaseViewController` / `MKUtils.mk_*()`

换宿主时改这些 JSON，或清空 `map` + UIKit host 起步。

## 安全

- `config.json` / `proxy_config.json` 含密钥，已加入 `.gitignore`，请用 `*.example.json` 复制后本地填写。
- 切勿把真实 Figma Personal Access Token 提交到 git。

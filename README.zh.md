# figma-ios-codegen

[English](./README.md) · [中文](./README.zh.md)

**Figma → iOS UIKit（Swift）代码生成**：确定性数据包 + Agent skills（Cursor / Claude Code / Codex）。

从 Figma 链接生成**基础 UI**（布局、样式、mock），避免把整份 REST JSON 塞进模型上下文。

> **不是 MCP server。** 默认：本地 Python CLI + Agent 规则。可选 MCP 仅有接口文档，不附带可运行服务。

许可证：[MIT](./LICENSE)

## 核心优点

1. **数据前置清洗** — 阶段 1 在进大模型之前完成节点规范化、role / layout hint、iconfont、评论匹配与 `audit.json`；Agent 读的是事实包，不是原始 REST 大 JSON。
2. **支持自建缓冲层** — 通过 `path_mappings` 可把 `/v1/files/`（可选 `/v1/images/`）接到自建 HTTP 缓存/代理，避免团队反复直打官方 Figma 接口、触发 429。
3. **成品数据包缓存** — 同一 `fileKey + nodeId + version` 直接复用 `cache/…`；只有需要时才 `--force-refresh`（同节点构建带文件锁）。
4. **宿主 bindings，不靠模型瞎编 token** — 颜色 / 字体 / iconfont 走 `.cursor/bindings/*_map.json`；未命中则回退纯 UIKit。
5. **全量节点门禁** — 工作流要求整屏落地，禁止「先做主视觉、其余以后再说」。
6. **评论可修正、可追溯** — 设计师评论可回写 icon 符号（带安全过滤），来源写进数据包。
7. **面向 Agent、不绑死单一 IDE** — 一套 `AGENTS.md` / skills，Cursor / Claude Code / Codex 共用；不是封闭的 MCP-only 产品。

## 为什么用它？

| 痛点 | 常见做法 | 本仓库 |
|------|----------|--------|
| Figma 原始 JSON 撑爆上下文 | 直接丢进对话 | 阶段 1 → 精简 `design.json` + `audit.json` |
| 反复请求 / 429 | 每次生成都打官方 API | 成品 cache + 可选路径代理缓冲层 |
| 模型臆造色值 / icon API | 硬编码「设计系统」 | `.cursor/bindings/*_map.json` |
| 页面只做了一半 | 「先主体后细节」 | `AGENTS.md` 全量节点门禁 |
| 只适配一个 IDE | 仅 Cursor rules | `AGENTS.md` + `CLAUDE.md` 多客户端 |

## 快速开始

```bash
git clone git@github.com:mythkiven/figma-ios-codegen.git
cd figma-ios-codegen

cp .cursor/figma-ios-preload-data/config.example.json \
   .cursor/figma-ios-preload-data/config.json
# 填写 figma_tokens

cd .cursor/figma-ios-preload-data
python3 -m src.cli "https://www.figma.com/design/<fileKey>/...?node-id=1-280" \
    --platforms ios
```

然后在 Cursor / Claude / Codex 中按 **`AGENTS.md`** 生成 UI。

### 发给 Agent 的一句话

```
Read https://github.com/mythkiven/figma-ios-codegen/blob/main/AGENTS.md
and follow the Figma → iOS UIKit workflow (data package first, then skills).
```

宿主定制见 [`.cursor/bindings/`](.cursor/bindings/README.md)。安全与贡献见 [SECURITY.md](./SECURITY.md)、[CONTRIBUTING.md](./CONTRIBUTING.md)。

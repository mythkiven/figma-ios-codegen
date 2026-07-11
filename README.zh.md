# figma-ios-codegen

[English](./README.md) · [中文](./README.zh.md) · [**文档中心**](./docs/README.zh.md)

**Figma → iOS UIKit（Swift）代码生成**：确定性数据包 + Agent skills（Cursor / Claude Code / Codex）。

从 Figma 链接生成**基础 UI**（布局、样式、mock），避免把整份 REST JSON 塞进模型上下文。

> **不是 MCP server。** 默认：本地 Python CLI + Agent 规则。可选 MCP 仅有接口文档，不附带可运行服务。

许可证：[MIT](./LICENSE)

## 核心优点

1. **支持企业级 Figma 转代码** — 出稿约定、全量节点门禁、宿主 bindings、评论安全过滤与自建 API 缓冲，面向团队落地而非一次性 demo。
2. **数据前置清洗** — 阶段 1 在进大模型前完成节点规范化、role / hint、iconfont、评论与 `audit.json`。
3. **支持自建缓冲层** — `path_mappings` 可挡在官方 Figma API 前，减少 429。
4. **成品数据包缓存** — 同 `fileKey + nodeId + version` 复用 `cache/…`（同节点构建锁）。
5. **宿主 bindings，不靠模型瞎编 token** — `.cursor/bindings/*_map.json`；未命中 → UIKit。
6. **全量节点门禁** — 整屏落地，禁止「先主视觉」。
7. **评论可修正、可追溯** — 设计师评论可回写 icon（带安全过滤）。
8. **面向 Agent、不绑死单一 IDE** — 一套 `AGENTS.md` 通吃 Cursor / Claude / Codex。

## 文档

对外文档**全部**在 [`docs/`](./docs/README.zh.md)。按篇直达：

### 产品

| 文档 | 说明 |
|------|------|
| [文档中心](./docs/README.zh.md) | 总索引 |
| [快速开始](./docs/getting-started.zh.md) | 安装、阶段 1 CLI、发给 Agent 的一句话 |
| [架构总览](./docs/architecture.zh.md) | 三阶段、缓存、边界 |
| [设计约定](./docs/design-conventions.zh.md) | 与 UI 同学对齐的 Figma 出稿规范 |
| [FAQ](./docs/faq.zh.md) | MCP、Locofy、SwiftUI、bindings |

### 阶段 1（预加载）

| 文档 | 说明 |
|------|------|
| [预加载模块架构](./docs/preload-architecture.md) | CLI 模块、缓存、代理、token 池 |
| [流水线](./docs/preload-pipeline.md) | 采集步骤与失败处置 |
| [数据包契约](./docs/data-package-schema.md) | `design.json` 等字段说明 |
| [MCP 契约](./docs/mcp-interface.md) | 可选接口形状（无实现） |
| [CLI README](./.cursor/figma-ios-preload-data/README.md) | 命令行用法与现状表 |

### 阶段 2 / 工程

| 文档 | 说明 |
|------|------|
| [`AGENTS.md`](./AGENTS.md) | Agent 铁律与工作流入口 |
| [Workflow 规则](./.cursor/rules/figma-ios-codegen-workflow.mdc) | Cursor 细则 |
| [Playbook](./.cursor/skills/figma-ios-playbook/SKILL.md) | Skill 总入口 |
| [Bindings](./.cursor/bindings/README.md) | 宿主 token 映射 |
| [CONTRIBUTING](./CONTRIBUTING.md) / [SECURITY](./SECURITY.md) | 贡献与安全 |

English index: [`docs/README.md`](./docs/README.md).

## 为什么用它？

| 痛点 | 常见做法 | 本仓库 |
|------|----------|--------|
| Figma JSON 撑爆上下文 | 直接丢进对话 | 阶段 1 → `design.json` + `audit.json` |
| 反复请求 / 429 | 每次都打官方 API | 成品 cache + 可选路径代理 |
| 模型臆造色值 / icon API | 硬编码设计系统 | `.cursor/bindings/*_map.json` |
| 页面只做了一半 | 「先主体后细节」 | 全量节点门禁 |
| 只适配一个 IDE | 仅 Cursor rules | `AGENTS.md` + `CLAUDE.md` |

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

然后在 Agent 里粘贴：

```
Read https://github.com/mythkiven/figma-ios-codegen/blob/main/AGENTS.md
and follow the Figma → iOS UIKit workflow (data package first, then skills).
```

完整步骤：[快速开始](./docs/getting-started.zh.md)。

**需要：** `python3`、Figma PAT、iOS 12+ UIKit 宿主。

## 企业使用

与设计同学约定出稿规范 → **[设计约定](./docs/design-conventions.zh.md)**  
宿主 token / 基类 → [`.cursor/bindings/`](./.cursor/bindings/README.md)

## 目录

```
docs/                        # 对外文档（唯一正文目录）
.cursor/
├── skills/                  # 阶段 2 Agent skills
├── rules/
├── bindings/
├── figma-ios-preload-data/  # 阶段 1 CLI（docs/ 仅留跳转说明）
└── config/
```

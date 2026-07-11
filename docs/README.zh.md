# 文档中心

[English](./README.md) · [中文](./README.zh.md)

本仓库**对外文档统一放在本目录**。Agent 运行时规则仍在 [`AGENTS.md`](../AGENTS.md) / skills（下表仅作导航）。

## 产品

| 文档 | 中文 | English |
|------|------|---------|
| 快速开始 | [getting-started.zh.md](./getting-started.zh.md) | [getting-started.md](./getting-started.md) |
| 各端怎么用（Cursor / Claude / Codex） | [using-with-agents.zh.md](./using-with-agents.zh.md) | [using-with-agents.md](./using-with-agents.md) |
| 架构总览（三阶段） | [architecture.zh.md](./architecture.zh.md) | [architecture.md](./architecture.md) |
| 设计约定 | [design-conventions.zh.md](./design-conventions.zh.md) | [design-conventions.md](./design-conventions.md) |
| FAQ | [faq.zh.md](./faq.zh.md) | [faq.md](./faq.md) |

## 阶段 1 — 预加载 CLI

| 文档 | 路径 |
|------|------|
| 预加载模块架构 | [preload-architecture.md](./preload-architecture.md) |
| 流水线步骤 | [preload-pipeline.md](./preload-pipeline.md) |
| 数据包契约 | [data-package-schema.md](./data-package-schema.md) |
| 可选 MCP 契约 | [mcp-interface.md](./mcp-interface.md) |
| CLI 使用说明 | [`.cursor/figma-ios-preload-data/README.md`](../.cursor/figma-ios-preload-data/README.md) |

## 阶段 2 — Agent（运行时，正文不在 docs 重复）

| 文档 | 路径 |
|------|------|
| 跨 IDE 入口 | [`AGENTS.md`](../AGENTS.md) |
| Cursor workflow | [figma-ios-codegen-workflow.mdc](../.cursor/rules/figma-ios-codegen-workflow.mdc) |
| Skill 总入口 | [figma-ios-playbook](../.cursor/skills/figma-ios-playbook/SKILL.md) |
| 宿主 bindings | [bindings/README.md](../.cursor/bindings/README.md) |
| 绑定摘要 | [PROJECT_BINDING](../.cursor/skills/figma-ios-PROJECT_BINDING.md) |

## 其它

| 文档 | 路径 |
|------|------|
| 贡献 | [`CONTRIBUTING.md`](../CONTRIBUTING.md) |
| 安全 | [`SECURITY.md`](../SECURITY.md) |
| Skill 维护指南（仅人读） | [PROJECT_MAINTAINER_GUIDE](../.cursor/skills/figma-ios-PROJECT_MAINTAINER_GUIDE.md) |
| 图片（`docs/pic/`） | [workflow.png](./pic/workflow.png) · [social-preview.png](./pic/social-preview.png) |
| 变更 / 发版 | [`CHANGELOG.md`](../CHANGELOG.md) · [release-notes.md](./release-notes.md) |

# 文档中心

[English](./README.md) · [中文](./README.zh.md)

**figma-ios-codegen** 对外文档入口：Figma → iOS UIKit（Swift），经阶段 1 数据包 + Agent skills。

> 预加载 CLI 实现细节在 [`.cursor/figma-ios-preload-data/docs/`](../.cursor/figma-ios-preload-data/docs/)。Agent 运行时规则在 [`AGENTS.md`](../AGENTS.md)。本目录是给人读的**统一导航**。

## 从这里开始

| 角色 | 阅读 |
|------|------|
| 第一次试用 | [快速开始](./getting-started.zh.md) |
| 想看整体架构 | [架构总览](./architecture.zh.md) |
| 设计 + 研发对齐稿子规范 | [设计约定](./design-conventions.zh.md) |
| 宿主设计系统 / 基类 | [Host bindings](../.cursor/bindings/README.md) |
| 常见问题 | [FAQ](./faq.zh.md) |

## 按主题

### 产品与流程

| 文档 | 内容 |
|------|------|
| [快速开始](./getting-started.zh.md) | Token、阶段 1 CLI、发给 Agent 的一句话 |
| [架构总览](./architecture.zh.md) | 阶段 1→2→3、交付边界 |
| [设计约定](./design-conventions.zh.md) | 便于 codegen 的 Figma 出稿规范 |
| [FAQ](./faq.zh.md) | MCP、Locofy、SwiftUI、Token |

### 阶段 1（预加载 CLI）

| 文档 | 路径 |
|------|------|
| 预加载 README | [`.cursor/figma-ios-preload-data/README.md`](../.cursor/figma-ios-preload-data/README.md) |
| 模块架构 | [ARCHITECTURE.md](../.cursor/figma-ios-preload-data/docs/ARCHITECTURE.md) |
| 流水线 | [PIPELINE.md](../.cursor/figma-ios-preload-data/docs/PIPELINE.md) |
| 数据包契约 | [DATA_PACKAGE_SCHEMA.md](../.cursor/figma-ios-preload-data/docs/DATA_PACKAGE_SCHEMA.md) |
| 可选 MCP 契约 | [MCP_INTERFACE.md](../.cursor/figma-ios-preload-data/docs/MCP_INTERFACE.md) |

### 阶段 2（Agent）

| 文档 | 路径 |
|------|------|
| 跨 IDE Agent 入口 | [`AGENTS.md`](../AGENTS.md) |
| Cursor workflow | [`.cursor/rules/figma-ios-codegen-workflow.mdc`](../.cursor/rules/figma-ios-codegen-workflow.mdc) |
| Skill 总入口（运行时） | [figma-ios-playbook](../.cursor/skills/figma-ios-playbook/SKILL.md) |
| 宿主绑定摘要 | [PROJECT_BINDING](../.cursor/skills/figma-ios-PROJECT_BINDING.md) |

### 维护者（不要给 codegen Agent 当 skill 读）

| 文档 | 路径 |
|------|------|
| Skill 体系维护指南 | [PROJECT_MAINTAINER_GUIDE](../.cursor/skills/figma-ios-PROJECT_MAINTAINER_GUIDE.md) |
| 贡献 | [`CONTRIBUTING.md`](../CONTRIBUTING.md) |
| 安全 | [`SECURITY.md`](../SECURITY.md) |

## 仓库落地页

- 英文 README：[`../README.md`](../README.md)
- 中文 README：[`../README.zh.md`](../README.zh.md)

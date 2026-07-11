# FAQ

[English](./faq.md) · [中文](./faq.zh.md) · [文档中心](./README.zh.md)

### 怎么把 Figma 转成 iOS Swift UIKit 代码？

对带 `?node-id=` 的 Frame 链接跑阶段 1 CLI，再让 Agent 按 [`AGENTS.md`](../AGENTS.md) / workflow 从数据包生成 Swift。步骤见 [快速开始](./getting-started.zh.md)。

### 能替代 Locofy / Anima / Figma Dev Mode 吗？

不能当同类商业导出器替代。本仓是**开源 Agent-skill + 预加载流水线**：bindings、覆盖率门禁、宿主基类由你掌控。

### 只能 Cursor 用吗？Claude / Codex 怎么用？

不是只能 Cursor。`.cursor/` 只是共享目录名。阶段 1 用 CLI；阶段 2 读 `AGENTS.md` + playbook。Claude Code / Codex 需**显式**让 Agent Read workflow mdc 与 skills。见 [各端怎么用](./using-with-agents.zh.md)。

### 这是 MCP server 吗？

不是。默认本地 CLI。可选 MCP 形态契约见 [mcp-interface.md](./mcp-interface.md)；**不附带可运行 MCP 服务**。

### 支持 SwiftUI 吗？

暂不支持。当前 skills 目标是 **UIKit**。

### 设计系统 API 写哪？

写在 [`.cursor/bindings/`](../.cursor/bindings/README.md)（`color_map` / `font_map` / `iconfont_map` / `host.json`）。未命中 → UIKit fallback。不要在 skill 里写死宿主 API。

### 为什么这份稿子生成效果差？

多半是稿子不够「可机读」。先看 [设计约定](./design-conventions.zh.md)，再 `--force-refresh` 重跑阶段 1。

### 怎么少打 Figma 官方接口？

成品包 cache + 可选 `path_mappings` 代理。见 [架构总览](./architecture.zh.md) 与 [预加载 README](../.cursor/figma-ios-preload-data/README.md)。

### PROJECT_MAINTAINER_GUIDE 谁读？

维护 skill 体系的人——**不要**给 codegen Agent 当 skill 加载。见该文件顶部说明。

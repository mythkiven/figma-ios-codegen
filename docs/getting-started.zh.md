# 快速开始

[English](./getting-started.md) · [中文](./getting-started.zh.md) · [文档中心](./README.zh.md)

## 环境要求

- 系统 `python3`（阶段 1 无强制 pip 依赖）
- [Figma Personal Access Token](https://www.figma.com/developers/api#access-tokens)
- iOS **12+ UIKit** 宿主工程（skills 目标是 UIKit，不是 SwiftUI）
- Cursor / Claude Code / Codex（或任何会读 `AGENTS.md` 的 Agent）

## 1. 克隆与配置

```bash
git clone git@github.com:mythkiven/figma-ios-codegen.git
cd figma-ios-codegen

cp .cursor/figma-ios-preload-data/config.example.json \
   .cursor/figma-ios-preload-data/config.json
# 编辑 config.json → 填写 figma_tokens（切勿提交）

# 可选：自建 API 缓冲层（缓解 429）
# cp .cursor/figma-ios-preload-data/proxy_config.example.json \
#    .cursor/figma-ios-preload-data/proxy_config.json
```

完整性自检：

```bash
cd .cursor/figma-ios-preload-data
python3 -m src.cli --self-check-only
```

## 2. 阶段 1 — 生成数据包

Share 时选中目标 **Frame**，链接须含 `?node-id=`。

```bash
python3 -m src.cli "https://www.figma.com/design/<fileKey>/...?node-id=1-280" \
    --platforms ios
```

终端会打印 `data_dir`。阶段 2 **只读该目录**。

常用参数：`--force-refresh`、`--no-assets`、`--no-screenshot`。详见 [预加载 README](../.cursor/figma-ios-preload-data/README.md)。

## 3. 阶段 2 — 用 Agent 生成基础 UI

1. 配置宿主 bindings（或沿用 MK 示例）：[`.cursor/bindings/`](../.cursor/bindings/README.md)
2. 在 Agent IDE 中打开本仓库（**Cursor / Claude Code / Codex** 均可，不是只能 Cursor；见 [各端怎么用](./using-with-agents.zh.md)）
3. 粘贴：

```
Read AGENTS.md and follow the Figma → iOS UIKit workflow
(data package first, then .cursor/skills/figma-ios-playbook).

Figma: https://www.figma.com/design/<fileKey>/...?node-id=<id>
```

**Claude Code / Codex：** 不会像 Cursor 那样自动套 `.mdc`，请同时让它 Read `.cursor/rules/figma-ios-codegen-workflow.mdc` 与 playbook。细则：[各端怎么用](./using-with-agents.zh.md)。

Agent 须遵循 `AGENTS.md` + playbook；阶段 2 **禁止**再调 Figma REST。

## 4. 阶段 2「完成」的含义

- 基础 UI：布局、样式、mock、交互骨架
- 全量节点门禁（见 commercial-delivery / workflow）
- 业务 / 接口标 `// TODO(阶段3):` — **不在本仓范围**

下一步：[架构总览](./architecture.zh.md) · [设计约定](./design-conventions.zh.md) · [FAQ](./faq.zh.md)

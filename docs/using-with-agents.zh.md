# 在 Cursor / Claude Code / Codex 里怎么用

[English](./using-with-agents.md) · [中文](./using-with-agents.zh.md) · [文档中心](./README.zh.md)

本仓库**不是只能 Cursor 用**。`.cursor/` 只是共享运行时目录名（CLI、skills、bindings）。阶段 1 是普通 Python；阶段 2 是任何能读 `AGENTS.md` 和 skill 文件的 Agent。

## 各端相同的步骤

1. 克隆并配置 `config.json` → [快速开始](./getting-started.zh.md)
2. 跑阶段 1 CLI → 得到 `data_dir`
3. 配置 `.cursor/bindings/`（或沿用 MK 示例）
4. 让 Agent 遵守 **`AGENTS.md`** → playbook → skills；阶段 2 **禁止**再调 Figma REST

| 资产 | 路径 | 作用 |
|------|------|------|
| 跨 IDE 入口 | [`AGENTS.md`](../AGENTS.md) | 所有 Agent 的强制规则 |
| Workflow（Cursor 原生） | [`.cursor/rules/figma-ios-codegen-workflow.mdc`](../.cursor/rules/figma-ios-codegen-workflow.mdc) | Cursor 可描述触发；其他端做 Figma→代码时请 **Read** |
| Skill 入口 | [`.cursor/skills/figma-ios-playbook/SKILL.md`](../.cursor/skills/figma-ios-playbook/SKILL.md) | 阶段 2 playbook |
| Bindings | [`.cursor/bindings/`](../.cursor/bindings/README.md) | 宿主色/字/iconfont / `host.json` |
| 预加载 CLI | [`.cursor/figma-ios-preload-data/`](../.cursor/figma-ios-preload-data/README.md) | 阶段 1 |

## Cursor

1. 用本仓库作为工作区打开
2. 给出带 `?node-id=` 的 Frame 链接，要求生成 UIKit
3. Cursor 会按描述加载 `figma-ios-codegen-workflow.mdc`；`.cursor/skills/` 由 Agent 按需选用

规则没触发时，也可以直接粘贴文末「万能提示词」。

## Claude Code

1. 打开本仓库（Claude Code 读根目录 [`CLAUDE.md`](../CLAUDE.md)，进而加载 `AGENTS.md`）
2. Claude Code **不会**像 Cursor 那样自动套用 `.mdc` / Cursor Agent Skills——需要你显式指定文件
3. 粘贴（或口头等价）：

```
Read AGENTS.md and .cursor/rules/figma-ios-codegen-workflow.mdc.
Then follow .cursor/skills/figma-ios-playbook/SKILL.md for Figma → iOS UIKit.
Figma URL: <粘贴带 node-id 的 Frame 链接>
(or data_dir: <阶段 1 打出的路径>)
```

4. 若还没跑阶段 1：让它先在 `.cursor/figma-ios-preload-data` 执行 CLI，或你自己跑完只把 `data_dir` 交给它

建议：终端先跑完阶段 1，再开 Claude Code 只做写码——上下文更干净。

## Codex / 其他读 AGENTS.md 的工具

1. 打开仓库，让工具加载根目录 `AGENTS.md`
2. 提示词与 Claude Code 相同（路径相对仓库根）
3. 确保 Agent 能跑 shell 做阶段 1，或你本地跑完只交 `data_dir`

## 万能提示词（任意端）

```
Read AGENTS.md and follow the Figma → iOS UIKit workflow
(data package first, then .cursor/skills/figma-ios-playbook).

Figma: https://www.figma.com/design/<fileKey>/...?node-id=<id>
```

## 别指望这些

- 没有托管网页：必须 clone + CLI + Agent
- skills 即使在 Claude/Codex 下也在 `.cursor/skills/`（只是目录名，不是「只能 Cursor」）
- 不要把 `figma-ios-PROJECT_MAINTAINER_GUIDE.md` 塞进 codegen Agent

下一步：[快速开始](./getting-started.zh.md) · [架构](./architecture.zh.md) · [FAQ](./faq.zh.md)

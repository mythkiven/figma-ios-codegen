# figma-ios-codegen

[English](./README.md) · [中文](./README.zh.md) · [文档](./docs/README.zh.md)

**企业级 Figma → iOS UIKit（Swift）代码生成**：先洗数据，再交给 Agent——不把整份 Figma JSON 塞进模型上下文。

适用 Cursor / Claude Code / Codex · 产物是可跑的基础 UI（布局 / 样式 / mock）· [MIT](./LICENSE)

![Figma 链接 → Agent skills → UIKit](./docs/pic/workflow.png)

> 不是 MCP server，也不是 Locofy 类商业导出器。默认路径：本地 Python CLI + 开源 Agent skills。

## 核心优点

1. **企业级落地** — 出稿约定、全量节点门禁、宿主 bindings、评论安全与自建 API 缓冲，面向团队而非一次性 demo  
2. **数据前置清洗** — 阶段 1 在进大模型前产出 `design.json` + `audit.json`（role / hint / iconfont / 评论已规范化）  
3. **自建缓冲层** — `path_mappings` 挡在官方 Figma API 前，减少 429  
4. **成品包缓存** — 同 `fileKey + nodeId + version` 复用 `cache/…`（同节点构建锁）  
5. **宿主 bindings** — 颜色 / 字体 / iconfont 查表；未命中回退 UIKit，不靠模型瞎编 token  
6. **全量节点门禁** — 整屏落地，禁止「先主视觉、其余以后再说」  
7. **评论可修正** — 设计师评论可回写 icon（带安全过滤），来源可追溯  
8. **多 IDE 一套规则** — 一份 `AGENTS.md` 通吃 Cursor / Claude / Codex  

## 为什么用它？

| 痛点 | 常见做法 | 本仓库 |
|------|----------|--------|
| Figma JSON 撑爆上下文 | 直接丢进对话 | 阶段 1 → 精简数据包 |
| 反复请求 / 429 | 每次都打官方 API | 成品 cache + 可选路径代理 |
| 模型臆造色值 / icon API | 硬编码「设计系统」 | `.cursor/bindings/*_map.json` |
| 页面只做了一半 | 「先主体后细节」 | 全量节点门禁 |
| 只适配一个 IDE | 仅 Cursor rules | `AGENTS.md` + `CLAUDE.md` |

## 60 秒上手

```bash
git clone git@github.com:mythkiven/figma-ios-codegen.git
cd figma-ios-codegen

cp .cursor/figma-ios-preload-data/config.example.json \
   .cursor/figma-ios-preload-data/config.json   # 填写 figma_tokens，勿提交

cd .cursor/figma-ios-preload-data
python3 -m src.cli "https://www.figma.com/design/<fileKey>/...?node-id=1-280" \
    --platforms ios
```

在 Agent 里粘贴：

```
Read AGENTS.md and follow the Figma → iOS UIKit workflow
(data package first, then .cursor/skills/figma-ios-playbook).
```

需要：`python3` · Figma PAT · iOS 12+ UIKit 宿主  
完整步骤 → [快速开始](./docs/getting-started.zh.md) · [各端怎么用](./docs/using-with-agents.zh.md)

## 企业使用

| 你要做的 | 文档 |
|----------|------|
| 和设计约定出稿规范 | [设计约定](./docs/design-conventions.zh.md) |
| 接自己的设计系统 / 基类 | [Bindings](./.cursor/bindings/README.md) |
| 看清三阶段边界 | [架构总览](./docs/architecture.zh.md) |

## 文档

全部正文在 [`docs/`](./docs/README.zh.md)：

[快速开始](./docs/getting-started.zh.md) · [各端怎么用](./docs/using-with-agents.zh.md) · [架构](./docs/architecture.zh.md) · [设计约定](./docs/design-conventions.zh.md) · [FAQ](./docs/faq.zh.md) · [数据包契约](./docs/data-package-schema.md) · [预加载架构](./docs/preload-architecture.md) · [流水线](./docs/preload-pipeline.md) · [MCP 契约](./docs/mcp-interface.md) · [CLI](./.cursor/figma-ios-preload-data/README.md) · [`AGENTS.md`](./AGENTS.md) · [Playbook](./.cursor/skills/figma-ios-playbook/SKILL.md) · [Changelog](./CHANGELOG.md)

English docs → [`docs/README.md`](./docs/README.md)

## 仓库结构

```
docs/                        # 对外文档（唯一正文目录）
docs/pic/                    # 图片（README / 社交预览 / 上架素材）
.cursor/skills/              # 阶段 2 Agent skills
.cursor/bindings/            # 宿主 token
.cursor/figma-ios-preload-data/  # 阶段 1 CLI
AGENTS.md                    # 跨 IDE Agent 入口
```

---

⭐ 若你也在做 **Figma → iOS** 的团队落地，点个 Star——Issue 与 bindings 示例能帮流水线保持诚实。

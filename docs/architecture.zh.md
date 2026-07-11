# 架构总览

[English](./architecture.md) · [中文](./architecture.zh.md) · [文档中心](./README.zh.md)

## 三阶段

```
Figma URL
    │
    ▼
┌─────────────────────────────────────────┐
│ 阶段 1 — figma-ios-preload-data（CLI）   │
│ 确定性数据包 · 无大模型                   │
│ design.json / audit / assets / …        │
└─────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────┐
│ 阶段 2 — Agent skills + bindings        │
│ 基础 Swift UIKit UI · mock              │
│ 业务 / 接口标 TODO(阶段3)                │
└─────────────────────────────────────────┘
    │
    ▼
阶段 3 — PRD + 真实接口（不在本仓）
```

| 阶段 | 谁跑 | 产物 | 大模型？ |
|------|------|------|----------|
| **1** | 本地 Python CLI | `cache/…` 下的数据包 | 否 |
| **2** | Cursor / Claude / Codex | 基础 UIKit Swift | 是（skills） |
| **3** | 你们团队 / 另开会话 | 商用接线 | 仓外 |

默认代码产物：**Swift + UIKit**。不是 SwiftUI。不附带可运行 MCP server。

## 阶段 1 存什么（只存事实）

- 规范化节点：几何、fills、字体、`vector_geometry`、`_role`、`_layout_hint`
- 评论匹配（iconfont 修正可回写 `symbol`）
- `audit.json` 高风险清单（阶段 2 必读）
- `--platforms ios` 时的 `assets/ios/` imageset
- **不**写宿主 API 名（`MKUIStyle` 等）——在 `.cursor/bindings/`

字段契约：[DATA_PACKAGE_SCHEMA.md](../.cursor/figma-ios-preload-data/docs/DATA_PACKAGE_SCHEMA.md)  
模块 / 缓存 / 代理：[ARCHITECTURE.md](../.cursor/figma-ios-preload-data/docs/ARCHITECTURE.md)

## 阶段 2 消费什么

1. 只读 `{data_dir}/` + bindings JSON
2. 技能树由 [`AGENTS.md`](../AGENTS.md) → playbook / workflow 路由
3. 门禁：全量节点映射表、audit 对账，禁止「半屏交付」

## 缓存与限流

| 层 | 作用 |
|----|------|
| 成品包 `cache/{file}/{node}/{hash}/` | version 未变可跳过重建 |
| 可选 `path_mappings` 代理 | 缓冲 `/v1/files/`（images 可选）减少直打 Figma |
| Token 池 | CLI 内 429 / 401 failover |

## 边界

| 本仓有 | 本仓没有 |
|--------|----------|
| 预加载 CLI + schema | 可运行 MCP server |
| UIKit Agent skills | Locofy / Anima 类商业导出器 |
| MK 示例 bindings | 你们私有设计系统源（自己维护 map） |
| 阶段 2 基础 UI | 阶段 3 ViewModel / 网络 / 埋点 |

下一步：[快速开始](./getting-started.zh.md) · [设计约定](./design-conventions.zh.md)

# 架构总览（与实现同步）

> 本文描述 **figma-ios-preload-data**（阶段 1）的实际架构。  
> 本目录只产出确定性数据包；**整仓默认代码产物是 Swift + UIKit**（由阶段 2 skills 生成，见根 `AGENTS.md`）。MCP server **未实现**（契约见 [MCP_INTERFACE.md](./MCP_INTERFACE.md)）。  
> 整仓对外架构说明（三阶段、边界）：仓库 [`docs/architecture.zh.md`](../../../docs/architecture.zh.md)。

## 一、设计目标

| 目标 | 含义 |
|---|---|
| **事实包** | 存 `rgba` / font / symbol / geometry，不写宿主设计系统 API |
| **确定性** | 同一 `fileKey + nodeId + lastModified` → 可复用缓存目录 |
| **可缓存** | `cache/{file}/{node}/{version_hash}/`；meta 失败则跳过命中 |
| **无大模型** | 阶段 1 纯脚本；大模型只在阶段 2 |
| **可演进** | `schema_version`（当前 `1.0.0`）不一致则阶段 2 应停 |

## 二、数据流（实现）

```
URL (design|file + node-id)
        ↓
parse_url → 拒绝 board/make
        ↓
file_meta (lastModified) → version_hash → cache hit?
        │ yes → return data_dir
        ↓ no / force / meta=unknown
并行 REST: tree + comments + variables
        ↓
flatten → tag_hints → index
        ↓
match_all (+ comment_safety) → icon corrections (is_safe)
        ↓
download_assets + screenshot
        ↓
design / index / comments / audit / manifest
```

Fetch 为 **线程池并行**（非 asyncio）。切图默认 iOS `@2x`+`@3x`；其它 platform 为占位打包。

## 三、模块划分（与 `src/` 一致）

```
src/
├── cli.py / pipeline.py / config.py / _self_check.py
├── fetch/          # url_parser · api_client · token_pool · tree/comments/variables/image
├── normalize/      # flattener · role/hint · audit · colors/effects/typography/auto_layout · iconfont
├── match/          # comment_parser · comment_matcher · comment_safety
├── assets/         # naming · downloader（含 iOS imageset）
└── cache/          # store（指纹 · file_meta TTL · LRU）· build_lock（同 node 并发互斥）
```

## 四、关键决策

### 4.1 REST 而非 MCP 拉设计数据

MCP 折叠 INSTANCE / 缺 VECTOR 路径；REST `nodes?geometry=paths` 更完整。本包 flatten 会把非空 `fillGeometry`/`strokeGeometry` 收成 `vector_geometry`。

### 4.2 阶段 1 不做语义 codegen

按钮/状态等留给阶段 2 skills；本阶段只做机械标注（`_role` / `_layout_hint` / `audit`）。

### 4.3 评论坐标

`client_meta.node_offset` 相对 `node_id`；匹配前换算为 `anchor.frame.absolute + offset`。

### 4.4 Token 池

Round-robin；429 按 `Retry-After`（可解析时）冷却；**401** 冷却后 failover。**403** 立即抛出（Variables 非企业权限由上层吞掉），避免拖死整池。

### 4.6 可选路径代理（与成品 cache 不同）

`path_mappings` 把指定 REST 前缀转到自建 HTTP 代理。**按前缀独立开关**：

- `/v1/files/`：可选  
- `/v1/images/`：**默认不走代理**（截图/切图直连官方）；需要时再写入 `path_mappings`

成品目录 `cache/{file}/{node}/{hash}/` 是整包结果缓存，与上述请求中间层无关。

### 4.7 同节点构建锁

对同一 `cache/{file}/{node}/` 目录的构建（含 `--force-refresh`）经 `package_build_lock` 互斥，避免并发写踩目录。锁文件放在 **version 子目录的父级**，避免 force 删包时带走锁。

### 4.8 多端切图边界

正式支持仅 **ios**（`@2x`/`@3x` imageset）。`android` / `harmony` / `kuikly` 为占位打包（`support_level=placeholder`），**不对外宣称生产就绪**。

## 五、本目录边界（阶段 1）与整仓约定

**整仓代码生成约定**（阶段 2 skills，见根目录 `AGENTS.md` / playbook）：

| 项 | 约定 |
|----|------|
| 默认产物 | **Swift + UIKit** 基础 UI |
| 禁止 | SwiftUI |
| 不推荐 | Objective-C（仅宿主强制要求时） |
| 商用业务 / 真实接口 | 阶段 3（仓外） |

**本目录（`figma-ios-preload-data`）不负责写任何端代码**，只产出数据包：

| 本目录不做 | 谁做 |
|------------|------|
| 写出 Swift / UIKit / 其它端源码 | 阶段 2 Agent + `.cursor/skills` |
| 颜色/字体/icon → 设计系统 API | 阶段 2 查 `.cursor/bindings/` |
| 可运行 MCP server | 不附带（仅有 [MCP_INTERFACE.md](./MCP_INTERFACE.md) 契约） |

一句话：阶段 1 回答「Figma 说了什么」；阶段 2 默认用 **Swift UIKit** 回答「怎么落成代码」。

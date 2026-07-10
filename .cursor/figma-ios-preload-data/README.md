# figma-ios-preload-data

> 跨端 Figma 设计数据采集与清洗服务（阶段 1）

## 项目定位

这是 Figma → 多端代码生成方案的**第一阶段**：把 Figma 链接转换成一份**跨端通用、确定性、可缓存**的数据包，供 iOS / Android / Kuikly / HarmonyOS 等各端 skill（阶段 2）使用。

```
┌──────────────────────────────────────────────────────────┐
│  阶段 1：figma-ios-preload-data（本项目）                          │
│  输入：Figma URL                                           │
│  输出：跨端通用数据包（JSON + 切图 + 截图 + 评论）         │
│  特性：纯脚本、无大模型、可缓存、可独立部署为 MCP 服务      │
└──────────────────────────────────────────────────────────┘
                              ↓
        ┌─────────────────┬───┼───┬─────────────────┐
        ↓                 ↓       ↓                 ↓
   iOS skills      Android skills  Kuikly skills  Harmony skills
   （阶段 2，各端独立）
```

## 核心原则

1. **阶段 1 只做"机械的、确定性的"事**：数据采集、清洗、标注；不做语义识别、不做代码映射
2. **保留所有节点**：哪怕"看起来没用"的中间壳子也不丢，承担坐标系/Auto Layout/裁剪等职责
3. **只存事实，不存映射**：存 `rgba(255,255,255,0.8)`，不存 `LuxUIStyle.lux_c12_80()`
4. **数据可追溯**：每个字段标注来源（rest_api / comment / inferred）
5. **跨端通用 + 端特化分层**：通用数据 1 份；切图按端各 1 份

## 目录结构

```
figma-ios-preload-data/
├── README.md                    # 本文档
├── docs/
│   ├── ARCHITECTURE.md          # 架构总览
│   ├── DATA_PACKAGE_SCHEMA.md   # 数据包 schema v1.0.0（核心契约）
│   ├── PIPELINE.md              # 流水线步骤说明
│   └── MCP_INTERFACE.md         # MCP 工具接口定义
├── schema/
│   └── data_package.schema.json # JSON Schema（机器可校验）
├── src/                         # 实现代码
│   ├── cli.py                   # 命令行入口
│   ├── pipeline.py              # 流水线编排
│   ├── config.py                # 配置加载
│   ├── fetch/                   # Figma REST API 拉取（含 token 池）
│   ├── normalize/               # 节点清洗 / flatten / hint 标注 / 索引
│   ├── match/                   # 评论 ↔ 节点匹配 + iconfont 修正
│   ├── assets/                  # 切图下载 + 多端打包
│   ├── cache/                   # 缓存命中、LRU 淘汰
│   └── screenshot/              # 设计稿截图
├── tests/                       # 单元测试
├── config.example.json          # token / 缓存上限 / scale 等（复制为 config.json）
└── cache/                       # 数据包缓存目录（gitignore）
```

## 快速使用

```bash
# 1. 复制并编辑配置，填入 figma_tokens
cp config.example.json config.json

# 2. 一行生成数据包
python3 -m src.cli "https://www.figma.com/design/<fileKey>/...?node-id=1-280" \
    --platforms ios

# 输出位置打印在最后一行：cache/<fileKey>/<safe_node_id>/<version_hash>/
```

## 可选：路径代理（缓解 429）

若自建了 Figma REST 缓存代理，在 `config.json` 中配置 `path_mappings`（`api_base_url` 仍为官方）：

```json
"path_mappings": {
  "/v1/files/": "http://127.0.0.1:28543/v1/files/",
  "/v1/images/": "http://127.0.0.1:28543/v1/images/"
}
```

也可复制 `proxy_config.example.json` → `proxy_config.json`；其中的 `path_mappings` 会覆盖 `config.json` 同名 key。

**如何确认真的走了代理**

1. 启动日志里应有 **`已加载路径代理 path_mappings`**；若只有 **`path_mappings 未配置`**，说明配置文件路径不对。
2. 每次发起对应 REST 时会打印 **`Figma REST /v1/files 实际请求`** 或 **`/v1/images 实际请求`**，主机应为你的代理地址。
3. **本地数据包缓存命中**时整轮不会打 REST，代理上无新流量是正常现象；要验证代理可加 **`--force-refresh`** 强制重拉。

## 当前进度

| 模块 | 状态 | 备注 |
|---|---|---|
| 项目骨架 + 架构文档 | ✅ 100% | |
| 数据采集（REST API + token 池） | ✅ 100% | round-robin + 429 failover |
| 节点清洗 / flatten / role 标注 | ✅ 100% | |
| 布局/列表/吸顶吸底 hint 标注 | ✅ 100% | `_layout_hint` + `_role.is_*` |
| iconfont 识别（显式/隐式/集合/变体） | ✅ 100% | + rotation 合并 |
| 评论匹配（bbox + 关键词 + iconfont 祖先） | ✅ 100% | high/medium/low/unmatched |
| 评论 icon_correction 回写 | ✅ 100% | confidence ≥ medium 自动覆盖 |
| 切图下载（iOS @2x/@3x + .imageset） | ✅ 100% | |
| 切图下载（android/harmony/kuikly） | 🟡 60% | manifest 已生成，分辨率仍是 4x 通用 |
| 设计稿截图（默认 scale=3） | ✅ 100% | |
| 缓存机制（lastModified + LRU） | ✅ 100% | 默认上限 2GB，配置可调 |
| 缓存完整性校验（按平台/截图/切图） | ✅ 100% | 缺失自动重跑 |
| Token 池 | ✅ 100% | |
| JSON Schema 校验 | ✅ 60% | 已校验 manifest schema_version，design/comments 待补 |
| 单元测试 | 🟡 30% | iconfont detector + hint_tagger 已覆盖；端到端冒烟测试已加 |
| MCP 服务封装 | ⏳ 0% | CLI 已能独立使用，MCP wrapper 待加 |

## 快速链接

- [架构总览](docs/ARCHITECTURE.md)
- [数据包 Schema](docs/DATA_PACKAGE_SCHEMA.md)
- [流水线步骤](docs/PIPELINE.md)
- [MCP 接口](docs/MCP_INTERFACE.md)
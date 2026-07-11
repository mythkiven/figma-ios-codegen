# figma-ios-preload-data

> **阶段 1**：把 Figma URL 变成确定性、可缓存的数据包（纯脚本，无 LLM）。  
> 位于开源仓库 [figma-ios-codegen](https://github.com/mythkiven/figma-ios-codegen) 的 `.cursor/figma-ios-preload-data/`。

## 在整条链路中的位置

```
Figma URL
    │
    ▼
┌─────────────────────────────────────────────────────────┐
│  本目录（阶段 1）                                        │
│  REST 拉取 → 清洗 / 标注 → design.json + audit + 切图… │
│  零大模型 · 可缓存 · 只存事实、不写宿主 API              │
└─────────────────────────────────────────────────────────┘
    │
    ▼
阶段 2（本仓 `.cursor/skills`）→ iOS UIKit 基础 UI
阶段 3（PRD / 接口）→ 不在本目录
```

本仓阶段 2 **只交付 iOS UIKit skills**。数据包字段刻意做成端无关事实，其它端若以后要接，可复用同一份包；**本 README 不承诺已附带 Android / Kuikly / Harmony 的 codegen**。

可选 MCP：契约见 [docs/MCP_INTERFACE.md](docs/MCP_INTERFACE.md)。**本包不附带可运行 MCP server**；默认入口是本地 CLI。

## 核心原则

1. **只做机械、确定性的事**：采集、清洗、角色/hint 标注；不做「这是按钮」类语义 codegen。
2. **保留全部节点**：中间壳子也不丢（坐标系 / Auto Layout / 裁剪）。
3. **只存事实，不存宿主映射**：存 `rgba(...)` / `font` / iconfont `symbol`；**不**写 `MKUIStyle` / `lib_hint` / `font_call` 等（阶段 2 查 `.cursor/bindings/`）。
4. **可追溯**：评论带 `absolute_point` / `match`；icon 修正带来源 `source=comment`。
5. **通用数据 + 按端切图**：JSON 一份；`assets/{platform}/` 按 `--platforms` 分包（本仓常用 `ios`）。

## 快速使用

```bash
# 在仓库内
cd .cursor/figma-ios-preload-data

cp config.example.json config.json          # 填入 figma_tokens；勿提交
# 可选：cp proxy_config.example.json proxy_config.json

python3 -m src.cli --self-check-only        # 安装完整性自检

python3 -m src.cli "https://www.figma.com/design/<fileKey>/...?node-id=1-280" \
    --platforms ios
```

成功时终端会打印 `data_dir`。阶段 2 **只读该目录下的文件**，不要再调 Figma REST。

**依赖**：系统 `python3`（无第三方 pip 依赖）。URL 须带 `?node-id=`（在 Figma 选中 Frame 后 Share → Copy link）。

### 常用 CLI

| 参数 | 作用 |
|------|------|
| `--platforms ios` | 切图平台（可逗号分隔；本仓默认只测 ios） |
| `--no-assets` / `--no-screenshot` | 跳过切图 / 截图 |
| `--force-refresh` | 忽略本地缓存，强制重拉 |
| `--self-check-only` | 只做模块完整性检查 |

环境变量：优先 `FIGMA_PRELOAD_DIR`，兼容旧名 `FIGMA_DATA_MCP_DIR`（均可指向本目录绝对路径，供 workflow 路径探测；本地 CLI，不是 MCP）。

## 输出（`{data_dir}/`）

```
manifest.json       # 入口：schema_version、summary、warnings
design.json         # 节点事实（id 索引）
index.json          # by_id / tree / roles
comments.json       # 评论 + 匹配结果
audit.json          # 高风险字段清单（阶段 2 必读）
variables.json      # Variables（可空）
screenshot.png
assets/ios/         # imageset + manifest（当 platforms 含 ios）
raw/                # 原始 REST（调试用；阶段 2 不读）
```

契约： [docs/DATA_PACKAGE_SCHEMA.md](docs/DATA_PACKAGE_SCHEMA.md) · schema `1.0.0`。

## 目录结构

```
figma-ios-preload-data/
├── README.md
├── docs/                 # ARCHITECTURE / SCHEMA / PIPELINE / MCP_INTERFACE
├── schema/               # JSON Schema
├── src/                  # cli · pipeline · fetch · normalize · match · assets · cache
├── tests/
├── config.example.json
├── proxy_config.example.json
└── cache/                # gitignore；数据包落盘处
```

## 可选：路径代理（缓解 429）

在 `config.json`（或覆盖用的 `proxy_config.json`）里配 `path_mappings`；`api_base_url` 仍可保持官方。详见 example 文件。

确认方式：

1. 日志有 **`已加载路径代理 path_mappings`**（若写 **`path_mappings 未配置`** 则路径不对）。
2. 请求日志里 **`Figma REST /v1/files|images 实际请求`** 的主机应是代理。
3. **缓存命中**时不会打 REST；验证代理请加 `--force-refresh`。

截图缩放：`config.default_screenshot_scale`（example 与代码缺省均为 `1`）。iOS 切图固定拉 `@2x`+`@3x`（`asset_download_scale` 为历史兼容字段，不生效）。

## 现状（相对本开源仓）

| 能力 | 状态 |
|------|------|
| CLI + 缓存 + token 池（429 / 401 failover）+ 并行 fetch | ✅ |
| 节点清洗 / role / `_layout_hint` / iconfont / 评论匹配（绝对坐标） | ✅ |
| 评论安全（`comment_security.json`）+ `is_safe` 回写门禁 | ✅ |
| iOS @2x/@3x `.imageset`（Contents 按实文件）+ 截图 + `audit.json` | ✅ |
| `vector_geometry` / `blend_mode` 写入 design | ✅ |
| `--self-check-only` + 单元/冒烟测试 | ✅（约 `135` passed） |
| 其它 `--platforms` 切图打包 | 🟡 有入口；非本仓重点 |
| MCP server 进程 | ❌ 未附带（仅有接口文档） |

改 `src/`：先跑 `--self-check-only`；**禁止**用 LLM「补写缺失模块」覆盖真实实现（见仓库根 `AGENTS.md`）。

## 文档索引

| 文档 | 内容 |
|------|------|
| [ARCHITECTURE.md](docs/ARCHITECTURE.md) | 模块与数据流 |
| [DATA_PACKAGE_SCHEMA.md](docs/DATA_PACKAGE_SCHEMA.md) | 数据包字段契约 |
| [PIPELINE.md](docs/PIPELINE.md) | 流水线步骤与失败处置 |
| [MCP_INTERFACE.md](docs/MCP_INTERFACE.md) | 可选 MCP 契约（无实现） |
| [`schema/data_package.schema.json`](schema/data_package.schema.json) | design.json JSON Schema 草案 |

上游 Agent：仓库根 [`AGENTS.md`](../../../AGENTS.md) · [`.cursor/rules/figma-ios-codegen-workflow.mdc`](../../rules/figma-ios-codegen-workflow.mdc)。

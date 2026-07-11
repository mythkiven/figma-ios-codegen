# figma-ios-preload-data

> **阶段 1**：把 Figma URL 变成确定性、可缓存的数据包（纯脚本，无 LLM）。  
> 位于开源仓库 [figma-ios-codegen](https://github.com/mythkiven/figma-ios-codegen) 的 `.cursor/figma-ios-preload-data/`。  
> **对外文档**：[docs/](../../../docs/README.zh.md)（架构 / schema / 流水线等正文均在仓库根 `docs/`）。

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

可选 MCP：契约见 [mcp-interface.md](../../../docs/mcp-interface.md)。**本包不附带可运行 MCP server**；默认入口是本地 CLI。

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
| `--platforms ios` | 切图平台（可逗号分隔）。**正式支持仅 ios**；`android`/`harmony`/`kuikly` 为占位打包，勿对外宣称已就绪 |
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

契约： [data-package-schema.md](../../../docs/data-package-schema.md) · schema `1.0.0`。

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

在 `config.json` 或 `proxy_config.json` 的 `path_mappings` 里按前缀配置；**每条独立、默认都不开**（`{}` = 全部直连官方）。

| 前缀 | 作用 | 建议 |
|------|------|------|
| `/v1/files/` | 节点树 / meta / 评论 / variables | 有自建缓存代理时可开 |
| `/v1/images/` | 截图 + 切图渲染 URL | **可选**；默认直连。仅当 images 也 429 或要缓存渲染结果时再加 |

示例（只代理 files，images 直连）：

```json
"path_mappings": {
  "/v1/files/": "http://127.0.0.1:28543/v1/files/"
}
```

启用 images 中间层时再加：`"/v1/images/": "http://127.0.0.1:28543/v1/images/"`。详见 `proxy_config.example.json`。

确认方式：

1. 日志有 **`已加载路径代理 path_mappings`**（若写 **`path_mappings 未配置`** 则路径不对）。
2. 未配 images 时会有 **`/v1/images/* 未走代理（可选）`**；配了则 **`Figma REST /v1/images 实际请求`** 主机应为代理。
3. **数据包 cache 命中**时整轮不打 REST；验证代理请加 `--force-refresh`。

截图缩放：`config.default_screenshot_scale`（example 与代码缺省均为 `1`）。iOS 切图固定拉 `@2x`+`@3x`（`asset_download_scale` 为历史兼容字段，不生效）。

## 现状（相对本开源仓）

| 能力 | 状态 |
|------|------|
| CLI + 缓存 + token 池（429 / 401 failover）+ 并行 fetch | ✅ |
| 同节点 `package_build_lock`（防 force_refresh / 并发互踩） | ✅ |
| 节点清洗 / role / `_layout_hint` / iconfont / 评论匹配（绝对坐标） | ✅ |
| 评论安全（`comment_security.json`）+ `is_safe` 回写门禁 | ✅ |
| iOS @2x/@3x `.imageset`（Contents 按实文件）+ 截图 + `audit.json` | ✅ |
| `vector_geometry` / `blend_mode` 写入 design（阶段 2 skill 消费路径） | ✅ |
| `--self-check-only` + **fixture 契约测试**（CI 无 cache 也可跑） | ✅ |
| 本机 cache 集成冒烟（`test_data_package_smoke`） | 可选；无 cache 则 skip |
| 其它 `--platforms` 切图打包 | 🟡 **占位**（`support_level=placeholder`）；勿对外吹满 |
| MCP server 进程 | ❌ 未附带（仅有接口文档） |

改 `src/`：先跑 `--self-check-only`；**禁止**用 LLM「补写缺失模块」覆盖真实实现（见仓库根 `AGENTS.md`）。

## 文档索引

对外正文统一在仓库根 [`docs/`](../../../docs/README.zh.md)：

| 文档 | 内容 |
|------|------|
| [preload-architecture.md](../../../docs/preload-architecture.md) | 模块与数据流 |
| [data-package-schema.md](../../../docs/data-package-schema.md) | 数据包字段契约 |
| [preload-pipeline.md](../../../docs/preload-pipeline.md) | 流水线步骤与失败处置 |
| [mcp-interface.md](../../../docs/mcp-interface.md) | 可选 MCP 契约（无实现） |
| [`schema/data_package.schema.json`](schema/data_package.schema.json) | design.json JSON Schema 草案 |

本目录 `docs/` 仅保留 [迁移说明](docs/README.md)。上游 Agent：[`AGENTS.md`](../../../AGENTS.md) · [workflow](../../rules/figma-ios-codegen-workflow.mdc)。

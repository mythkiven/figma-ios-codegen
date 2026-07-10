# 架构总览

## 一、设计目标

| 目标 | 含义 |
|---|---|
| **跨端通用** | 一份数据包，iOS / Android / Kuikly / HarmonyOS 都能用 |
| **确定性** | 同一个 Figma 链接 + 同一个版本，输出的数据包**字节级一致** |
| **可缓存** | 基于 `fileKey + nodeId + version` 命中缓存，避免重复 API 调用 |
| **无大模型** | 阶段 1 全部由确定性脚本完成；大模型只在阶段 2 介入 |
| **可演进** | schema 版本化，向前兼容；新字段不破坏旧消费者 |
| **可独立部署** | 整个目录可单独抽出，作为 MCP 服务对外服务 |

## 二、数据流

```
┌──────────────────────────────────────────────────────────────┐
│ Input: Figma URL                                              │
│   https://www.figma.com/design/{fileKey}/...?node-id={nodeId}│
└──────────────────────────────────────────────────────────────┘
                              ↓
              ┌───────────────┴───────────────┐
              │ 1. URL 解析 + 缓存命中检查      │
              │   - 提取 fileKey + nodeId       │
              │   - 查询 lastModified 指纹       │
              │   - 命中：直接返回缓存路径       │
              │   - 未命中：进入 step 2          │
              └───────────────┬───────────────┘
                              ↓
              ┌───────────────┴───────────────┐
              │ 2. 数据采集（并行 REST API 调用）│
              │   - 完整节点树（含子树+overrides）│
              │   - 文件评论                     │
              │   - 局部变量（含多 mode 检测）   │
              │   - 设计稿截图                   │
              │   - 切图 URLs（按 exportSettings）│
              └───────────────┬───────────────┘
                              ↓
              ┌───────────────┴───────────────┐
              │ 3. 数据清洗（normalize）         │
              │   - 字段白名单过滤               │
              │   - 默认值剔除                   │
              │   - 字段重命名（统一 schema）   │
              │   - 节点扁平化                   │
              │   - 双坐标计算（绝对+相对）      │
              │   - 角色标注（_role 字段）       │
              │   - iconfont 识别（命名约定）   │
              │   - 切图标记（exportSettings） │
              └───────────────┬───────────────┘
                              ↓
              ┌───────────────┴───────────────┐
              │ 4. 评论匹配（脚本，三层降级）  │
              │   - bbox 命中 + 评分             │
              │   - 关键词加权                   │
              │   - 最近邻兜底                   │
              │   - 输出 top-3 候选 + 置信度    │
              └───────────────┬───────────────┘
                              ↓
              ┌───────────────┴───────────────┐
              │ 5. 资源下载（按端切图）          │
              │   - 通用 4x PNG                  │
              │   - iOS @2x/@3x                  │
              │   - Android mdpi/.../xxxhdpi     │
              │   - HarmonyOS sdpi/mdpi/lgpi    │
              │   - Kuikly webp                  │
              └───────────────┬───────────────┘
                              ↓
              ┌───────────────┴───────────────┐
              │ 6. 写入缓存目录                  │
              │   - design.json (核心数据)       │
              │   - index.json (节点索引)        │
              │   - comments.json (评论+匹配)    │
              │   - screenshot.png               │
              │   - assets/{ios,android,...}/    │
              │   - manifest.json (元信息)       │
              └───────────────┬───────────────┘
                              ↓
┌──────────────────────────────────────────────────────────────┐
│ Output: 缓存目录路径 + manifest 摘要                            │
└──────────────────────────────────────────────────────────────┘
```

## 三、模块划分

```
src/
├── fetch/                # 数据采集层（IO，无业务逻辑）
│   ├── url_parser.py     # 解析 Figma URL
│   ├── api_client.py     # REST API 客户端
│   ├── tree_fetcher.py   # 获取节点完整树
│   ├── comments_fetcher.py
│   ├── images_fetcher.py
│   ├── screenshot_fetcher.py
│   └── variables_fetcher.py
│
├── normalize/            # 数据清洗层（纯函数，无 IO）
│   ├── field_filter.py   # 白名单 + 默认值剔除
│   ├── flattener.py      # 节点扁平化
│   ├── coordinate.py     # 双坐标计算
│   ├── role_tagger.py    # 节点角色标注
│   ├── iconfont_detector.py
│   ├── asset_marker.py   # 切图标记
│   └── variable_normalizer.py
│
├── match/                # 评论匹配层
│   ├── bbox_matcher.py   # bounding box 命中
│   ├── keyword_booster.py
│   ├── nearest_fallback.py
│   └── confidence.py
│
├── assets/               # 资源处理层
│   ├── downloader.py     # 切图下载
│   ├── ios_packer.py     # iOS .imageset
│   ├── android_packer.py # Android drawable-*
│   ├── harmony_packer.py
│   └── kuikly_packer.py
│
├── cache/                # 缓存层
│   ├── store.py          # 缓存读写
│   ├── fingerprint.py    # 版本指纹
│   └── lru.py            # LRU 清理
│
├── pipeline.py           # 流水线编排（顶层入口）
└── mcp_server.py         # MCP 服务封装
```

## 四、关键设计决策

### 4.1 为什么 REST API 而非 MCP？

| 维度 | MCP | REST API |
|---|---|---|
| 节点完整度 | ~50% (折叠 INSTANCE/SYMBOL) | **100%** |
| VECTOR 路径 | 缺失 | 完整 |
| INSTANCE overrides | 缺失 | 完整 |
| 字段原始性 | 已转 Tailwind（解析复杂） | 原始字段（fills/style）直接可用 |
| 可缓存 | 难 | 易（带 lastModified） |

详见 [REST API 数据完整度对比](../../README.md)（根目录有实测数据）。

### 4.2 为什么阶段 1 不做语义识别？

- **跨端语义不同**：iOS 的"按钮"判定标准 ≠ Android ≠ Kuikly
- **大模型擅长**：阶段 2 各端 skill 借助 schema 标注 + 自身规则识别
- **保持脚本简单**：阶段 1 只负责"机械事实"，避免维护跨端语义规则

### 4.3 为什么所有节点都保留？

实测案例：底部按钮容器嵌套链 `1:301 → 1:302 → 1:304 → 1:305 → 1:309`，中间任何一层被清洗都会导致坐标计算错误。

→ 保留全部节点 + 用 `_role` 标注是否可"穿透优化"，把决策权交给阶段 2。

### 4.4 为什么数据包返回路径而非内容？

- 数据包 100-500 KB；切图几 MB；截图几 MB
- MCP stdio 协议传大 payload 会阻塞
- 阶段 2 通常只读自己关心的部分（按节点查询）
- → 写盘 + 返回路径 + 提供按需查询 API

### 4.5 为什么用 schema 版本号？

- schema v1.0.0 → v2.0.0 是破坏性变更，阶段 2 skill 需要适配
- 阶段 2 必须在数据包顶部读 `schema_version` 校验
- 不兼容时主动报错，避免静默错误

## 五、与现有方案的关系

| 现有 | 状态 | 处置 |
|---|---|---|
| `.cursor/scripts/fetch_figma_comments.py` | 可复用 | 迁入 `src/fetch/comments_fetcher.py` |
| `.cursor/scripts/download_figma_images.py` | 可复用 | 迁入 `src/assets/downloader.py` |
| `.cursor/scripts/merge_figma_data.py` | 部分可复用 | Tailwind 解析逻辑废弃；评论关联逻辑废弃；其余迁入 `src/normalize/` |
| `.cursor/scripts/extract_expandable_nodes.py` | 废弃 | REST API 不需要展开 |
| `.cursor/scripts/extract_styles_from_mcp.py` | 废弃 | REST API 直接给样式 |
| `.cursor/scripts/fetch_iconfont_colors.py` | 废弃 | REST API 直接给 fills |
| `.cursor/scripts/calculate_figma_offsets.py` | 废弃 | normalize 阶段统一计算 |
| `.cursor/scripts/detect_figma_variables.py` | 部分可复用 | 迁入 `src/normalize/variable_normalizer.py` |
| `.cursor/scripts/validate_comment.py` | 可复用 | 迁入 `src/match/` |
| `.cursor/skills/*` | 保留 | 阶段 2 各端 skill；不受本项目影响 |

## 六、非目标（明确不做）

- ❌ 代码生成（阶段 2 各端 skill 的事）
- ❌ 颜色/字体到设计系统的映射（由阶段 2 查 bindings/*_map.json）
- ❌ 组件语义识别（按钮/导航栏等）
- ❌ 状态识别（选中/未选中）
- ❌ 交互识别（RxSwift 模式）
- ❌ 业务规则注入

阶段 1 只回答："Figma 说了什么"。  
"我们要怎么把它翻译成 iOS 代码" 是阶段 2 的事。

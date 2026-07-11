# figma-ios-codegen

[English](./README.md) · [中文](./README.zh.md)

**Figma → iOS UIKit（Swift）代码生成**：确定性数据包 + Agent skills（Cursor / Claude Code / Codex）。

从 Figma 链接生成**基础 UI**（布局、样式、mock），避免把整份 REST JSON 塞进模型上下文。

> **不是 MCP server。** 默认：本地 Python CLI + Agent 规则。可选 MCP 仅有接口文档，不附带可运行服务。

许可证：[MIT](./LICENSE)

## 核心优点

1. **数据前置清洗** — 阶段 1 在进大模型之前完成节点规范化、role / layout hint、iconfont、评论匹配与 `audit.json`；Agent 读的是事实包，不是原始 REST 大 JSON。
2. **支持自建缓冲层** — 通过 `path_mappings` 可把 `/v1/files/`（可选 `/v1/images/`）接到自建 HTTP 缓存/代理，避免团队反复直打官方 Figma 接口、触发 429。
3. **成品数据包缓存** — 同一 `fileKey + nodeId + version` 直接复用 `cache/…`；只有需要时才 `--force-refresh`（同节点构建带文件锁）。
4. **宿主 bindings，不靠模型瞎编 token** — 颜色 / 字体 / iconfont 走 `.cursor/bindings/*_map.json`；未命中则回退纯 UIKit。
5. **全量节点门禁** — 工作流要求整屏落地，禁止「先做主视觉、其余以后再说」。
6. **评论可修正、可追溯** — 设计师评论可回写 icon 符号（带安全过滤），来源写进数据包。
7. **面向 Agent、不绑死单一 IDE** — 一套 `AGENTS.md` / skills，Cursor / Claude Code / Codex 共用；不是封闭的 MCP-only 产品。

## 为什么用它？

| 痛点 | 常见做法 | 本仓库 |
|------|----------|--------|
| Figma 原始 JSON 撑爆上下文 | 直接丢进对话 | 阶段 1 → 精简 `design.json` + `audit.json` |
| 反复请求 / 429 | 每次生成都打官方 API | 成品 cache + 可选路径代理缓冲层 |
| 模型臆造色值 / icon API | 硬编码「设计系统」 | `.cursor/bindings/*_map.json` |
| 页面只做了一半 | 「先主体后细节」 | `AGENTS.md` 全量节点门禁 |
| 只适配一个 IDE | 仅 Cursor rules | `AGENTS.md` + `CLAUDE.md` 多客户端 |

## 企业使用：与 UI 设计约定 Figma 规范

阶段 2 的生成质量，很大程度取决于稿子是否「可机读」。上线前建议与设计同学对齐下面约定（对应本仓 skills / `audit.json` 门禁）。

### 结构与命名

1. **要有层次，不要平铺** — 按「屏 → 区块 → 行/卡 → 控件」建 Frame/Group；中间壳子保留也没关系（管坐标系 / 裁剪），但不要把整屏上百个节点摊在同一层。
2. **节点命名语义化** — 用 `Header` / `PriceRow` / `SubmitButton` 这类业务名，少用 `Frame 12` / `Group 3` / `矩形`；LLM 与 `_role` / list 启发式都吃命名。
3. **优先标准组件库** — 在 Figma 建好 Button / Selector / Stepper / Toggle / Tag 等 **Component**，规范命名并优先 **Instance**；状态用 **Variants**（选中/禁用），不要复制多份散落图层硬改颜色。

### 切图、图标与评论

4. **Export 只打在叶子装饰图** — 复杂插画 / 背景可勾 Export；**禁止**给含 `TEXT` / 业务 Instance / iconfont 的整组勾 Export（否则会被当成一张死图，文字与状态全废，见 `export_asset_with_semantic_children`）。
5. **图标走 iconfont 组件** — 命名与工程一致（如 `icon_query_24`）；对不齐时用评论明确写：`这个是iconfont：icon_next_12`（阶段 1 会匹配并回写）。
6. **用评论补语义，不靠口头** — icon 名、特殊色、旋转例外等写在节点附近评论；口语聊天不会进数据包。

### 布局与可生成性

7. **结构优先 Auto Layout** — 行间距、padding、主轴方向尽量用 Auto Layout；阶段 1 会落成 `auto_layout`，比绝对坐标堆叠更稳。
8. **颜色 / 字阶对齐设计 token** — 尽量用 Variables / 统一色板与字号；工程侧维护 `.cursor/bindings/color_map.json`、`font_map.json`，减少「稿里一个色、代码另一套」。
9. **占位层要可识别** — 对齐蒙版、Home Indicator、临时灰块勿当业务视觉；命名带 `mask` / `占位`，或极低透明度，避免被渲成实色挡内容。
10. **一屏一 Frame + 带 node-id 的链接** — Share 前选中目标 Frame；链接须含 `?node-id=`，避免整文件乱采。

> 设计改完规范后：开发侧重跑阶段 1（必要时 `--force-refresh`），再让 Agent 按 `AGENTS.md` 生成。细则见 `.cursor/skills/figma-ios-to-code-conventions`、`figma-ios-vector-vs-code`、`figma-ios-standard-components`。

## 快速开始

```bash
git clone git@github.com:mythkiven/figma-ios-codegen.git
cd figma-ios-codegen

cp .cursor/figma-ios-preload-data/config.example.json \
   .cursor/figma-ios-preload-data/config.json
# 填写 figma_tokens

cd .cursor/figma-ios-preload-data
python3 -m src.cli "https://www.figma.com/design/<fileKey>/...?node-id=1-280" \
    --platforms ios
```

然后在 Cursor / Claude / Codex 中按 **`AGENTS.md`** 生成 UI。

### 发给 Agent 的一句话

```
Read https://github.com/mythkiven/figma-ios-codegen/blob/main/AGENTS.md
and follow the Figma → iOS UIKit workflow (data package first, then skills).
```

宿主定制见 [`.cursor/bindings/`](.cursor/bindings/README.md)。安全与贡献见 [SECURITY.md](./SECURITY.md)、[CONTRIBUTING.md](./CONTRIBUTING.md)。

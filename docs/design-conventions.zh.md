# 设计约定（Figma 出稿）

[English](./design-conventions.md) · [中文](./design-conventions.zh.md) · [文档中心](./README.zh.md)

阶段 2 的生成质量，很大程度取决于稿子是否「可机读」。上线前建议与设计同学对齐下面约定（对应本仓 skills / `audit.json` 门禁）。

## 结构与命名

1. **要有层次，不要平铺** — 按「屏 → 区块 → 行/卡 → 控件」建 Frame/Group；中间壳子保留也没关系（管坐标系 / 裁剪），但不要把整屏上百个节点摊在同一层。
2. **节点命名语义化** — 用 `Header` / `PriceRow` / `SubmitButton` 这类业务名，少用 `Frame 12` / `Group 3` / `矩形`；LLM 与 `_role` / list 启发式都吃命名。
3. **优先标准组件库** — 在 Figma 建好 Button / Selector / Stepper / Toggle / Tag 等 **Component**，规范命名并优先 **Instance**；状态用 **Variants**（选中/禁用），不要复制多份散落图层硬改颜色。

## 切图、图标与评论

4. **Export 只打在叶子装饰图** — 复杂插画 / 背景可勾 Export；**禁止**给含 `TEXT` / 业务 Instance / iconfont 的整组勾 Export（否则会被当成一张死图，文字与状态全废，见 `audit.json` 的 `export_asset_with_semantic_children`）。
5. **图标走 iconfont 组件** — 命名与工程一致（如 `icon_query_24`）；对不齐时用评论明确写：`这个是iconfont：icon_next_12`（阶段 1 会匹配并回写）。
6. **用评论补语义，不靠口头** — icon 名、特殊色、旋转例外等写在节点附近评论；口语聊天不会进数据包。

## 布局与可生成性

7. **结构优先 Auto Layout** — 行间距、padding、主轴方向尽量用 Auto Layout；阶段 1 会落成 `auto_layout`，比绝对坐标堆叠更稳。
8. **颜色 / 字阶对齐设计 token** — 尽量用 Variables / 统一色板与字号；工程侧维护 `.cursor/bindings/color_map.json`、`font_map.json`，减少「稿里一个色、代码另一套」。
9. **占位层要可识别** — 对齐蒙版、Home Indicator、临时灰块勿当业务视觉；命名带 `mask` / `占位`，或极低透明度，避免被渲成实色挡内容。
10. **一屏一 Frame + 带 node-id 的链接** — Share 前选中目标 Frame；链接须含 `?node-id=`，避免整文件乱采。

## 设计改完之后

1. 重跑阶段 1（稿变了但担心命中旧缓存时加 `--force-refresh`）。
2. 按 [`AGENTS.md`](../AGENTS.md) 让 Agent 生成。

细则 skill：[`figma-ios-to-code-conventions`](../.cursor/skills/figma-ios-to-code-conventions/SKILL.md)、[`figma-ios-vector-vs-code`](../.cursor/skills/figma-ios-vector-vs-code/SKILL.md)、[`figma-ios-standard-components`](../.cursor/skills/figma-ios-standard-components/SKILL.md)。

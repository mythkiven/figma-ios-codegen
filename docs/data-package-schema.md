# 数据包 Schema v1.0.0

> **核心契约**：阶段 1 输出 = 阶段 2 输入。  
> 使用前校验 `schema_version == "1.0.0"`（不一致则停止，勿静默适配）。  
> 机器可读草案：[`../.cursor/figma-ios-preload-data/schema/data_package.schema.json`](../.cursor/figma-ios-preload-data/schema/data_package.schema.json)（当前主要覆盖 `design.json` 节点形状）。

实现以 `src/pipeline.py` / `src/normalize/*` / `src/assets/downloader.py` 为准。

---

## 一、目录结构

```
cache/{fileKey}/{safe_node_id}/{version_hash}/
├── manifest.json          # 入口：摘要 + 文件清单 + warnings
├── design.json            # 节点事实（扁平 id 索引）
├── index.json             # by_id / by_type / by_role / tree
├── comments.json          # 评论 + 匹配 + 安全标记
├── audit.json             # 高风险字段清单（阶段 2 必读）
├── variables.json         # 可选；Variables 403/404 时不生成
├── screenshot.png         # 可选（--no-screenshot 时无）
├── assets/
│   └── ios/               # 本仓默认；其它 platform 为占位打包
│       ├── *.imageset/
│       └── manifest.json
└── raw/                   # REST 原始响应（调试；阶段 2 不读）
    ├── rest_api_tree.json
    ├── rest_api_comments.json
    └── rest_api_variables.json   # 可能不存在
```

**没有** `assets/_common/`。Android / harmony / kuikly 仅在 `--platforms` 包含时生成，规格不完整。

---

## 二、`manifest.json`

```jsonc
{
  "schema_version": "1.0.0",
  "generated_at": "2026-07-11T10:00:00+00:00",
  "generator": "figma-ios-preload-data@0.1.0",
  "source": {
    "file_key": "...",
    "root_node_id": "1:280",
    "url": "https://www.figma.com/design/...?node-id=1-280",
    "file_name": "...",
    "last_modified": "...",          // meta 失败时为 "unknown"
    "version_hash": "a3f2b1c4"
  },
  "summary": {
    "screen_size": {"w": 375, "h": 812},
    "total_nodes": 175,
    "node_type_counts": { "FRAME": 19, "TEXT": 34 },
    "asset_count": 12,
    "iconfont_count": 8,
    "comment_count": 4,
    "comment_unmatched_count": 0,
    "has_dark_mode": false,          // Variables 多 Mode
    "warnings": [],                  // 字符串列表
    "audit": { /* audit.summary 拷贝 */ }
  },
  "mock": {
    "default_image_url": "https://picsum.photos/200"
  },
  "files": {
    "design": "design.json",
    "index": "index.json",
    "comments": "comments.json",
    "audit": "audit.json",
    "variables": "variables.json",   // 或 null
    "screenshot": "screenshot.png",  // 或 null
    "raw": "raw/",
    "assets": { "ios": "assets/ios/" }  // 无切图时可为 {}
  }
}
```

---

## 三、`design.json`

```jsonc
{
  "schema_version": "1.0.0",
  "root_node_id": "1:280",
  "nodes": { "1:280": { /* Node */ } }
}
```

### 3.1 通用字段

| 字段 | 说明 |
|------|------|
| `id` / `name` / `type` | Figma 原样 |
| `parent_id` | 根为 `null` |
| `children` | 直接子 id，保序 |
| `frame.absolute` | `{x,y,w,h}` 文档绝对坐标 |
| `frame.relative` | `{x,y}` 相对父节点（布局优先） |
| `_role` | 仅 **`true` 的键**会写出（见下） |
| `_layout_hint` | 可选；横向模式 / 列表 / `screen_kind` |
| `comments` | 匹配到的评论 id 列表 |

**不写入**：`_data_sources`、`lib_hint` / `objc_property` / `font_call`、paint 的 `visible`（不可见 paint 在 normalize 时丢弃）。

### 3.2 `_role`（仅 true 时出现）

`is_iconfont` · `is_iconfont_library` · `is_export_asset` · `is_transparent_wrapper` · `is_single_child_wrapper` · `is_layout_container` · `is_list_container` · `is_sticky_top` · `is_sticky_bottom`

### 3.3 `_layout_hint`（节选）

```jsonc
{
  "screen_kind": "iphone_x",           // 根节点
  "horizontal_pattern": "symmetric", // symmetric | near_full_width | free
  "left_inset": 16,
  "right_inset": 16,
  "child_count": 3,
  "list": {
    "scroll_axis": "horizontal",
    "cell_template_node_id": "1:333",
    "cell_count": 5
  }
}
```

### 3.4 视觉 / 几何（按需）

- `fills` / `strokes`：`SOLID`（`color: rgba(...)`）/ `GRADIENT_*`（`stops` + `direction`）/ `IMAGE`（`image_ref` + `scale_mode`）
- `stroke_weight` / `stroke_align`：仅非默认时
- `corner_radius` / `corner_radii`
- `opacity`：仅 `< 1.0`
- `rotation`：仅显著非 0
- `blend_mode`：非 `PASS_THROUGH` / `NORMAL` 时
- `effects`：阴影 / 模糊
- `vector_geometry`：`fill_paths` / `stroke_paths`（来自 REST geometry，可能为空对象而不写）。阶段 2 读 VECTOR / 复杂圆角时读 `.data` 中的 SVG path（见 `figma-ios-vector-vs-code`）；旧名 `vector_paths` 已废弃。

### 3.5 TEXT / Auto Layout / INSTANCE / export / iconfont

与实现一致的要点：

```jsonc
// TEXT
// text = 文案字符串；文字颜色在 fills[].color（无 text.color 字段）
{ "text": "...", "fills": [{ "type": "SOLID", "color": "rgba(...)" }], "font": { "family", "weight", "size", ... } }

// FRAME/INSTANCE/...
{ "auto_layout": { "mode", "item_spacing", "padding", "sizing", ... } }

// INSTANCE
{ "component_id": "...", "overrides": [{ "node_id", "fields" }] }  // overrides 阶段 2 可不消费

// 切图
{ "export": { "is_export_asset": true, "settings": [{ "format", "scale", "suffix" }] } }
// 注意：无 asset_ref 字段；切图路径查 assets/<platform>/manifest.json

// iconfont
{
  "iconfont": {
    "symbol": "icon_query_24",
    "size_hint": 24,
    "color": "rgba(...)",
    "color_from_descendant": true,  // 可选：色从 VECTOR 子节点回填
    "source": "explicit",           // explicit | implicit | comment
    "original_symbol": "...",       // 评论修正时
    "correction_comment_id": "..."
  }
}
```

宿主 Swift 调用 **不在包内**，阶段 2 查 `.cursor/bindings/iconfont_map.json`。

---

## 四、`index.json`

```jsonc
{
  "schema_version": "1.0.0",
  "root_node_id": "1:280",
  "by_id": {
    "1:291": { "type": "TEXT", "name": "...", "parent": "1:290", "depth": 3 }
  },
  "by_type": { "TEXT": ["1:291", "..."] },
  "by_role": {
    "iconfont": [],
    "iconfont_library": [],
    "transparent_wrapper": [],
    "single_child_wrapper": [],
    "layout_container": [],
    "export_asset": [],
    "list_container": [],
    "sticky_top": [],
    "sticky_bottom": []
  },
  "tree": { "1:280": ["29:103", "1:288"] }
}
```

无 `by_type.EXPORT_ASSETS` 伪类型；切图看 `by_role.export_asset`。

---

## 五、`comments.json`

```jsonc
{
  "schema_version": "1.0.0",
  "comments": {
    "1693773932": {
      "id": "1693773932",
      "message": "...",
      "user": "handle",
      "created_at": "...",
      "resolved": false,
      "raw_node_id": "1:405",
      "offset": {"x": 12, "y": 8},              // 相对 raw_node_id
      "absolute_point": {"x": 28, "y": 62},     // 匹配用：anchor.absolute + offset
      "parsed": {
        "tags": ["iconfont", "icon_correction"],
        "iconfont_name": "icon_next_12",
        "color": null
      },
      "is_safe": true,
      "blocked_reason": null,
      "match": {
        "best_node_id": "1:405",
        "confidence": "high",
        "candidates": [{ "node_id", "score", "reasons" }]
      }
    }
  },
  "by_node": { "1:405": ["1693773932"] },
  "unmatched": []
}
```

`parsed.tags` 规则见 `src/match/comment_parser.py`（`general` 为兜底）。无 `instructions` 字段。

---

## 六、`audit.json`

阶段 2 **必读**。顶层含 `schema_version` + 各类数组 + `summary`。

主要数组：`non_default_opacity` · `non_solid_fills` · `non_solid_strokes` · `with_effects` · `non_standard_fonts` · `letter_spacing` · `non_normal_blend_modes` · `list_containers` · `chip_group_hits` · `list_keyword_hits` · `sticky_keyword_hits` · `export_asset_with_semantic_children` · `placeholder_rectangles`

每条通常带 `node_id` 与 `must_apply` / `must_use` / `must_skip` / `forbidden` 之一。  
`summary.high_risk_total` 为上述风险项计数之和（含 keyword / sticky hits）。

---

## 七、`variables.json`（可选）

```jsonc
{
  "schema_version": "1.0.0",
  "modes": [{ "id", "name" }],
  "has_multiple_modes": true,
  "collections": {
    "Color": {
      "name": "Color",
      "id": "...",
      "variables": [{
        "id", "name", "type",
        "values_by_mode": { "modeId": /* 原始透传，可能未归一成 rgba */ }
      }]
    }
  }
}
```

阶段 1 **不**解析 `VARIABLE_ALIAS`；`has_dark_mode` 仅作警告。非企业账号 403 → 不写此文件。

---

## 八、`assets/ios/manifest.json`

```jsonc
{
  "schema_version": "1.0.0",
  "platform": "ios",
  "scale": 3,
  "download_failed_count": 0,
  "items": {
    "29:107": {
      "node_id": "29:107",
      "name": "去除图片文字",
      "asset_name": "img_231f7_background",
      "asset_id": "...",
      "imageset_path": "img_231f7_background.imageset",
      "files": [
        { "scale": 2.0, "path": "....imageset/...@2x.png" },
        { "scale": 3.0, "path": "....imageset/...@3x.png" }
      ]
    }
  }
}
```

- 主键是 **node_id**（含冒号），不是「去冒号资源 ID」。
- `Contents.json` 只声明实际下载到的 `@2x` / `@3x`。
- 空 `files` 时可有 `download_failed: true`。

---

## 九、约定

| 规则 | 说明 |
|------|------|
| `snake_case` | 字段名 |
| 颜色 | `rgba(r,g,b,a)` 字符串 |
| 几何 | `{x,y,w,h}` |
| 默认值省略 | `opacity=1`、空 fills/effects、false 的 `_role` 键等不写 |
| Schema 演进 | `1.x` 可加字段；`2.0` 破坏性变更须停跑旧 skill |

校验示例：

```python
assert data["schema_version"] == "1.0.0"
```

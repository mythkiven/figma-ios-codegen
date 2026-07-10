# 数据包 Schema v1.0.0

> **核心契约文档**：定义阶段 1 输出 / 阶段 2 输入的所有字段。  
> 阶段 2 skill 必须在使用数据包前校验 `schema_version`。

## 一、整体目录结构

```
cache/
└── {fileKey}/                         # 每个 Figma 文件一个目录
    └── {nodeId}/                       # 每个根节点一个子目录
        └── {versionHash}/              # 版本指纹（基于 lastModified）
            ├── manifest.json           # ⭐ 元信息 + 索引（先读这个）
            ├── design.json             # ⭐ 核心节点数据（扁平化）
            ├── index.json              # 节点索引（轻量）
            ├── comments.json           # 评论 + 匹配结果
            ├── variables.json          # Figma Variables 定义
            ├── screenshot.png          # 设计稿整图截图
            ├── raw/                    # 原始数据备份（调试用）
            │   ├── rest_api_tree.json
            │   ├── rest_api_comments.json
            │   └── rest_api_variables.json
            └── assets/                 # 切图资源
                ├── _common/            # 通用 4x PNG（最大尺寸）
                ├── ios/                # iOS .imageset
                ├── android/            # Android drawable-*
                ├── harmony/            # HarmonyOS
                └── kuikly/             # Kuikly webp
```

## 二、`manifest.json`（先读这个）

```jsonc
{
  "schema_version": "1.0.0",
  "generated_at": "2026-04-20T10:30:00Z",
  "generator": "figma-ios-preload-data@0.1.0",

  "source": {
    "file_key": "V6D6Uaw6H7zVNxTRcc1As9",
    "root_node_id": "1:280",
    "url": "https://www.figma.com/design/V6D6Uaw6H7zVNxTRcc1As9/Untitled?node-id=1-280",
    "file_name": "Untitled",
    "last_modified": "2026-04-15T08:30:22Z",
    "version_hash": "a3f2b1c4"      // 缓存指纹
  },

  "summary": {
    "screen_size": {"w": 375, "h": 812},
    "total_nodes": 175,
    "node_type_counts": {
      "FRAME": 19,
      "TEXT": 34,
      "RECTANGLE": 40,
      "VECTOR": 40,
      "INSTANCE": 15,
      "GROUP": 18,
      "BOOLEAN_OPERATION": 5,
      "COMPONENT": 3,
      "COMPONENT_SET": 1
    },
    "asset_count": 12,                 // 切图数量
    "iconfont_count": 8,               // iconfont 节点数
    "comment_count": 4,
    "has_dark_mode": false,            // Variables 多 mode 检测
    "warnings": []                     // 阶段 1 发现的潜在问题
  },

  "files": {
    "design": "design.json",
    "index": "index.json",
    "comments": "comments.json",
    "variables": "variables.json",
    "screenshot": "screenshot.png",
    "assets_common": "assets/_common/",
    "assets_ios": "assets/ios/",
    "assets_android": "assets/android/",
    "assets_harmony": "assets/harmony/",
    "assets_kuikly": "assets/kuikly/"
  }
}
```

**用途**：阶段 2 入口先读 `manifest.json` 判断 schema 兼容性、查看摘要、找到具体文件路径。

## 三、`design.json`（核心数据）

```jsonc
{
  "schema_version": "1.0.0",
  "root_node_id": "1:280",
  "nodes": {
    "1:280": { /* Node Object */ },
    "1:288": { /* Node Object */ },
    ...
  }
}
```

### 3.1 Node Object（通用字段，所有节点都有）

```jsonc
{
  "id": "1:291",
  "name": "填写要求",
  "type": "TEXT",                    // FRAME/TEXT/RECTANGLE/VECTOR/INSTANCE/GROUP/...
  "parent_id": "1:290",              // null = 根节点
  "children": ["..."],               // 直接子节点 ID 列表，保持原始顺序

  "frame": {                         // 几何信息（双坐标）
    "absolute": {                    // 相对页面/根节点（用于绝对兜底）
      "x": 50.0,
      "y": 122.0,
      "w": 56.0,
      "h": 14.0
    },
    "relative": {                    // 相对直接父节点（用于布局）
      "x": 0.0,
      "y": 10.0
    }
  },

  "_role": {                         // ⭐ 角色标注（阶段 2 取舍依据）
    "is_transparent_wrapper": false, // 无视觉特征的壳子
    "is_single_child_wrapper": false,// 单子节点 + 尺寸贴合，可穿透
    "is_layout_container": false,    // 有 Auto Layout 责任
    "is_export_asset": false,        // exportSettings 非空 → 必切图
    "is_iconfont": false             // 命名匹配 iconfont 约定
  },

  "_data_sources": {                 // 字段来源溯源
    "frame": "rest_api",
    "fills": "rest_api",
    "comments": "matched_by_bbox"
  }
}
```

### 3.2 视觉字段（按需出现）

```jsonc
{
  // ====== 颜色与填充 ======
  "fills": [                         // 数组，按 Figma 顺序
    {
      "type": "SOLID",               // SOLID / GRADIENT_LINEAR / GRADIENT_RADIAL / IMAGE
      "color": "rgba(255,255,255,0.8)",
      "opacity": 1.0,
      "visible": true
    },
    {
      "type": "GRADIENT_LINEAR",
      "stops": [
        {"position": 0.0, "color": "rgba(0,230,249,1.0)"},
        {"position": 1.0, "color": "rgba(0,243,253,0.0)"}
      ],
      "direction": {"from": [0,0], "to": [0,1]}
    },
    {
      "type": "IMAGE",
      "image_ref": "abc123",         // 关联到 assets 中的图片
      "scale_mode": "FILL"
    }
  ],

  // ====== 描边 ======
  "strokes": [
    {
      "type": "SOLID",
      "color": "rgba(0,0,0,1.0)"
    }
  ],
  "stroke_weight": 1.0,
  "stroke_align": "INSIDE",          // INSIDE / OUTSIDE / CENTER（仅非默认时出现）

  // ====== 圆角 ======
  "corner_radius": 12.0,             // 统一圆角
  "corner_radii": [12, 12, 0, 0],    // 4 个角不同时（左上/右上/右下/左下）

  // ====== 透明度 ======
  "opacity": 0.8,                    // 仅 < 1.0 时出现

  // ====== 特效 ======
  "effects": [
    {
      "type": "DROP_SHADOW",
      "color": "rgba(0,0,0,0.25)",
      "offset": {"x": 0, "y": 2},
      "radius": 4.0,
      "spread": 0.0
    },
    {
      "type": "LAYER_BLUR",
      "radius": 10.0
    }
  ]
}
```

### 3.3 TEXT 节点专用字段

```jsonc
{
  "type": "TEXT",
  "text": "填写要求",                // 实际显示的文字
  "font": {
    "family": "HYYaKuHei",
    "post_script_name": "HYYaKuHei-85J",
    "weight": 700,
    "size": 14,
    "letter_spacing": 0,
    "line_height": {                 // 三种单位
      "px": 16.7,                    // 像素值（优先用这个）
      "percent": 119.28,             // 百分比
      "unit": "INTRINSIC_%"          // PIXELS / PERCENT / INTRINSIC_%
    },
    "align_horizontal": "CENTER",    // LEFT / CENTER / RIGHT / JUSTIFIED
    "align_vertical": "TOP",         // TOP / CENTER / BOTTOM
    "decoration": "NONE",            // NONE / UNDERLINE / STRIKETHROUGH
    "case": "ORIGINAL"               // ORIGINAL / UPPER / LOWER / TITLE
  }
}
```

### 3.4 Auto Layout 字段（FRAME / INSTANCE）

```jsonc
{
  "auto_layout": {
    "mode": "HORIZONTAL",            // HORIZONTAL / VERTICAL / NONE
    "primary_axis_align": "CENTER",  // MIN / CENTER / MAX / SPACE_BETWEEN
    "counter_axis_align": "CENTER",
    "item_spacing": 8.0,
    "padding": {                     // 4 边内边距
      "top": 12, "right": 16, "bottom": 12, "left": 16
    },
    "sizing": {
      "horizontal": "FIXED",         // FIXED / HUG / FILL
      "vertical": "HUG"
    },
    "wrap": "NO_WRAP"                // NO_WRAP / WRAP
  }
}
```

### 3.5 INSTANCE / COMPONENT 专用字段

```jsonc
{
  "type": "INSTANCE",
  "component_id": "96:91",           // 引用的组件 ID
  "overrides": [                     // 实例对组件的覆写
    {
      "node_id": "I1:343;1:341",
      "fields": ["characters", "fills"]
    }
  ]
}
```

### 3.6 切图标记

```jsonc
{
  "_role": {
    "is_export_asset": true
  },
  "export": {
    "settings": [
      {"format": "PNG", "scale": 1.0},
      {"format": "PNG", "scale": 2.0}
    ],
    "asset_ref": "29-107"            // 关联到 assets/ 中的资源 ID
  }
}
```

### 3.7 iconfont 标记

```jsonc
{
  "_role": {
    "is_iconfont": true
  },
  "iconfont": {
    "symbol": "icon_query_24",       // 提取后的符号名
    "size_hint": 24,                 // 从命名提取的尺寸（可能为 null）
    "color": "rgba(255,255,255,1.0)", // 从 fills 提取
    "source": "explicit",            // explicit / implicit / comment
    // 以下 3 个字段由 figma-ios-preload-data 按 figma-ios-PROJECT_BINDING §3 预算，
    // 阶段 2 直接消费，不要自己帕斯卡化拼属性名（历史事故来源）。
    // 评论修正 symbol 时这 3 个字段会同步重算。
    "lib_hint": "YR",                                  // YR / CR / BX
    "objc_property": "iconIcon_query_24",              // OC 码点属性名
    "font_call": "YRIconFont.newIconFont(withSize: 24)"   // Swift 字体表达式
  }
}
```

### 3.8 评论关联

```jsonc
{
  "comments": [                      // 反向索引：节点关联的评论 ID
    "1693773932",
    "1697511198"
  ]
}
```

详细评论数据在 `comments.json` 中按 ID 查询。

### 3.9 旋转

```jsonc
{
  "rotation": 180.0                  // 角度（仅非 0 时出现）
}
```

## 四、`index.json`（轻量索引）

```jsonc
{
  "schema_version": "1.0.0",
  "by_id": {
    "1:280": {"type": "FRAME", "name": "填写派单要求", "parent": null, "depth": 0},
    "1:291": {"type": "TEXT", "name": "填写要求", "parent": "1:290", "depth": 3}
  },
  "by_type": {
    "TEXT": ["1:291", "1:292", "1:294", ...],
    "INSTANCE": ["1:326", "1:335", ...],
    "EXPORT_ASSETS": ["29:107", "1:325", ...]    // is_export_asset = true
  },
  "by_role": {
    "iconfont": ["1:405", "1:342", ...],
    "transparent_wrapper": ["1:302", "1:305", ...]
  },
  "tree": {                          // 父子关系（轻量树）
    "1:280": ["29:103", "1:288", "1:301", ...]
  }
}
```

**用途**：阶段 2 不必加载完整 `design.json`，先用 index 找到目标节点 ID，再按需读详细数据。

## 五、`comments.json`

```jsonc
{
  "schema_version": "1.0.0",
  "comments": {
    "1693773932": {
      "id": "1693773932",
      "message": "这个是iconfont：icon_next_12",
      "user": "岩竹",
      "created_at": "2026-03-27T12:10:50.100Z",
      "resolved": true,
      "raw_node_id": "1:280",                  // Figma 原始字段（永远是画板根，仅作记录）
      "offset": {"x": 209, "y": 519},          // 评论锚点坐标

      "match": {                                // ⭐ 阶段 1 计算的匹配结果
        "best_node_id": "1:405",
        "confidence": "high",                   // high / medium / low / unmatched
        "candidates": [
          {
            "node_id": "1:405",
            "score": 0.92,
            "reasons": ["bbox_hit", "iconfont_keyword_boost"]
          },
          {
            "node_id": "1:368",
            "score": 0.41,
            "reasons": ["bbox_hit"]
          }
        ]
      },

      "parsed": {                               // ⭐ 评论文本结构化解析（轻量规则）
        "tags": ["iconfont", "icon_correction"],
        "iconfont_name": "icon_next_12",        // 仅当 tag 含 iconfont 时
        "color": null,                          // 仅当评论提到 hex/rgba 时
        "instructions": []                      // 通用指令列表
      },

      "is_safe": true,                          // 安全检查（防代码注入）
      "blocked_reason": null
    }
  },

  "by_node": {                                  // 反向索引：节点 → 评论 ID 列表
    "1:405": ["1693773932"],
    "1:343": ["1697511198"]
  },

  "unmatched": []                               // 匹配失败的评论 ID 列表
}
```

## 六、`variables.json`（Figma Variables）

> ⚠️ **当前能力边界**：
> - 阶段 1 **只检测多 Mode 是否存在**（`has_multiple_modes` + `summary.has_dark_mode`），不解析 alias / `VARIABLE_ALIAS` 引用，也不产出 `{light, dark}` 配色对。
> - `values_by_mode` 字段是原始值的透传，可能仍是 `{r,g,b,a}` 对象或别名指针。
> - 阶段 2 检测到 `has_dark_mode=true` 时**只生成警告注释**，不自动适配 Dark Mode。后续如要支持 Dark Mode，需要扩展本阶段的 alias 解析。
> - 如 Variables API 返回 403（无 enterprise 权限），本文件不生成。

```jsonc
{
  "schema_version": "1.0.0",
  "modes": [
    {"id": "1:0", "name": "Default"},
    {"id": "1:1", "name": "Dark"}
  ],
  "has_multiple_modes": true,                   // 阶段 2 须警告
  "collections": {
    "color": {
      "name": "Color",
      "variables": [
        {
          "id": "VariableID:1:1",
          "name": "c1/text-primary",
          "type": "COLOR",
          "values_by_mode": {
            "1:0": "rgba(0,0,0,1.0)",          // 注意：可能是 {r,g,b,a} 对象或 alias 指针，未做归一
            "1:1": "rgba(255,255,255,1.0)"
          }
        }
      ]
    }
  }
}
```

## 七、`assets/` 目录结构

```
assets/
├── _common/                         # 通用 4x PNG（最大尺寸，可选）
│   ├── 29-107.png
│   └── manifest.json                # 资源 ID → 节点 ID 映射
│
├── ios/                             # iOS 标准
│   ├── img_231f7_background.imageset/
│   │   ├── Contents.json
│   │   ├── img_231f7_background@2x.png
│   │   └── img_231f7_background@3x.png
│   └── manifest.json
│
├── android/                         # Android 标准
│   ├── drawable-mdpi/img_231f7_background.png
│   ├── drawable-hdpi/img_231f7_background.png
│   ├── drawable-xhdpi/img_231f7_background.png
│   ├── drawable-xxhdpi/img_231f7_background.png
│   └── manifest.json
│
├── harmony/                         # HarmonyOS（待补充规格）
│   └── manifest.json
│
└── kuikly/                          # Kuikly（webp 优先）
    ├── img_231f7_background.webp
    └── manifest.json
```

### 各端 manifest.json 格式

```jsonc
{
  "schema_version": "1.0.0",
  "platform": "ios",
  "assets": {
    "29-107": {                      // 资源 ID（=节点 ID 去掉冒号）
      "node_id": "29:107",
      "asset_name": "img_231f7_background",
      "original_name": "去除图片文字 (9)",
      "files": [
        {"scale": 2.0, "path": "img_231f7_background.imageset/img_231f7_background@2x.png"},
        {"scale": 3.0, "path": "img_231f7_background.imageset/img_231f7_background@3x.png"}
      ],
      "size_bytes": 23456
    }
  }
}
```

## 八、字段命名规范

| 规则 | 示例 |
|---|---|
| 全部 `snake_case` | `corner_radius`、`stroke_weight` |
| 颜色统一用 `rgba(r,g,b,a)` 字符串 | `"rgba(255,255,255,0.8)"` |
| 几何用 `{x, y, w, h}` 而非 `{x, y, width, height}` | `"frame": {"absolute": {"x": 0, "y": 0, "w": 375, "h": 812}}` |
| 枚举值大写 | `"type": "TEXT"`, `"mode": "HORIZONTAL"` |
| 内部字段加 `_` 前缀 | `_role`, `_data_sources` |
| Figma 节点 ID 保持原格式 | `"1:280"`, `"I1:343;1:342"` |
| 资源 ID 用 `-` 替代 `:` | `"29-107"`（用于文件名） |

## 九、默认值省略规则

为减小数据包体积，**默认值不出现在 JSON 里**：

| 字段 | 默认值 |
|---|---|
| `opacity` | `1.0` |
| `visible` | `true` |
| `stroke_weight` | `1.0`（无描边时整个 strokes 字段省略）|
| `corner_radius` | `0` |
| `rotation` | `0` |
| `auto_layout.padding.*` | `0`（个别为 0 也省略对应键） |
| `effects` | `[]`（空数组省略整个字段） |
| `fills` | `[]`（空数组省略整个字段） |
| `_role.is_*` | `false`（仅 `true` 时出现） |

阶段 2 读取时遇到字段不存在 = 默认值。

## 十、Schema 版本演进

| 版本 | 兼容性 | 升级方式 |
|---|---|---|
| `1.0.0` → `1.x.0` | 向前兼容（仅新增字段） | 阶段 2 无需改动 |
| `1.x.0` → `2.0.0` | 不兼容（删除/重命名字段） | 阶段 2 须适配，本目录提供迁移指南 |

阶段 2 必须在数据包入口校验：
```python
if not manifest['schema_version'].startswith('1.'):
    raise IncompatibleSchemaError(...)
```

## 附录 A：节点类型枚举

继承自 Figma REST API：

```
DOCUMENT / CANVAS / FRAME / GROUP / SECTION / 
COMPONENT / COMPONENT_SET / INSTANCE / 
RECTANGLE / LINE / ELLIPSE / REGULAR_POLYGON / STAR / VECTOR / 
TEXT / SLICE / BOOLEAN_OPERATION / STICKY / SHAPE_WITH_TEXT / 
CONNECTOR / WASHI_TAPE / TABLE / TABLE_CELL / WIDGET
```

阶段 1 只输出实际遇到的类型；阶段 2 应忽略未知类型。

## 附录 B：评论 `parsed.tags` 枚举

阶段 1 用关键词规则识别评论意图（不依赖 AI）：

| Tag | 触发关键词 | 含义 |
|---|---|---|
| `iconfont` | `iconfont`, `icon_` | 涉及 iconfont |
| `icon_correction` | `应该是`, `修正为`, `这个是` | iconfont 名称纠正 |
| `color` | `颜色`, `color`, hex/rgba | 颜色相关 |
| `color_correction` | `改为`, `改成`, `修改` + 颜色 | 颜色修改 |
| `rotation` | `不旋转`, `不应该旋转`, `保持原始方向` | 旋转处理 |
| `font` | `字体`, `font` | 字体相关 |
| `interaction` | `点击`, `弹窗`, `跳转` | 交互说明 |
| `layout` | `布局`, `居中`, `对齐` | 布局相关 |
| `general` | （兜底） | 无明确意图 |

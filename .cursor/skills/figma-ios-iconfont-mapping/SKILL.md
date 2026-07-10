---
name: figma-ios-iconfont-mapping
description: >-
  Map iconfont nodes (already detected by figma-ios-preload-data via design.json[node].iconfont)
  into project iconfont code (YRIconFont / CRIconFont / BXIconFont). Identification,
  size, and color are already in the data package.
  Use when generating icon/button code that uses YRIconFont / BXIconFont / CRIconFont.
---

# Figma iconfont 转代码（消费数据包）

> 本 skill 中出现的 `YRIconFont` / `BXIconFont` / `CRIconFont` 等 **项目宿主类名**，定义见 [figma-ios-PROJECT_BINDING](../figma-ios-PROJECT_BINDING.md) §3。跨项目复用时改 `figma-ios-PROJECT_BINDING.md`，本文件不动。

## 数据来源

`figma-ios-preload-data` 已经识别 iconfont 节点并写入 `design.json[node_id].iconfont`：

```json
{
  "id": "I1:407;2:7337",
  "name": "iconfont/icon_query_24",
  "type": "INSTANCE",
  "iconfont": {
    "symbol": "icon_query_24",
    "size_hint": 24,
    "color": "rgba(255,255,255,1)",
    "color_from_descendant": false,
    "rotation": 90.0,
    "source": "comment",
    "original_symbol": "icon_back_24",
    "correction_comment_id": "1693773932",

    "lib_hint": "YR",
    "objc_property": "iconIcon_query_24",
    "font_call": "YRIconFont.newIconFont(withSize: 24)"
  },
  "comments": ["1693773932"]
}
```

| 字段 | 说明 |
|---|---|
| `symbol` | 最终使用的 iconfont 标识，**已应用评论修正** |
| `size_hint` | 命名解析的尺寸（如 24/12/18） |
| `color` | 节点 fills 的 SOLID 颜色；缺失时反查子节点 |
| `color_from_descendant` | true = 颜色来自子节点 |
| `rotation` | iconfont 自身或子 VECTOR 的旋转角度（度），仅在 \|deg\|≥1 时存在 |
| `source` | `explicit` / `implicit` / `comment` |
| `original_symbol` | 仅 `source=comment` 存在：被评论修正前的旧 symbol |
| `correction_comment_id` | 仅 `source=comment` 存在：触发修正的评论 ID |
| `lib_hint` ⭐ | 宿主库提示：`YR` / `CR` / `BX`（规则见下方「库选择」，已预算） |
| `objc_property` ⭐ | 帕斯卡化算出的 OC 码点属性名（如 `iconIcon_query_24`）**直接抄，不要自己拼** |
| `font_call` ⭐ | 完整 Swift 字体表达式（如 `YRIconFont.newIconFont(withSize: 24)`）直接复用 |

> ⭐ 标记的 3 个字段由 figma-ios-preload-data 阶段 1 预算；阶段 2 LLM 直接读即可，**不要再手工帕斯卡化**（历史事故来源）。评论修正 symbol 时这 3 个字段会同步重算。

`source` 取值：
| source | 含义 |
|---|---|
| `explicit` | 命名带 `iconfont/` 或 `iconfont_` 前缀 |
| `implicit` | 命名为 `icon_xxx_NN` |
| `comment` | 通过评论 `icon_correction` 修正（confidence ≥ medium 才生效）|

## 集合容器（不要当 icon 处理）

数据包还会标记"集合容器"（如 `iconfont_24`、`iconfont_24/24`）：

```json
{ "id": "...", "name": "iconfont_24", "iconfont_library": true, "_role": { "is_iconfont_library": true } }
```

`is_iconfont_library` 节点**自身不渲染**，只是命名空间，跳过即可。

## 评论覆盖（高于命名）

`figma-ios-preload-data` 已经在阶段 1 完成评论覆盖：

- 仅当评论 `confidence ∈ {high, medium}` 且 `parsed.iconfont_name` 非空时生效
- 覆盖后 `iconfont.symbol` = 评论里的名称、`source=comment`、`original_symbol` 保留旧值用于审计
- 即使节点原本不识别为 iconfont，评论命中也会**新建 `iconfont` 字段** + 标 `_role.is_iconfont=true`

阶段 2 直接读 `iconfont.symbol` 即可，**不需要再次比对评论与命名**。

## 项目映射约定

> 完整规则见 [figma-ios-PROJECT_BINDING §3](../figma-ios-PROJECT_BINDING.md#3-iconfont-库)。本节是给生成代码时用的速查表。

### 库选择

| iconfont 库 | 触发条件 |
|---|---|
| `YRIconFont` | **默认主库**（其余情况） |
| `CRIconFont` | 命名以 `cr_*` 开头 或 项目宿主为 CR* |
| `BXIconFont` | 命名以 `bx_*` 开头 或 项目宿主为 BX* / 用于导航栏 |

> **直接读数据包 `iconfont.lib_hint`**——上表规则已经由 figma-ios-preload-data 预算。导航栏例外（强制 BX）仍由 `figma-ios-navigation` skill 覆盖。

### 调用 API（强制）⚠️

三套库 OC 头文件里 UIFont 类方法签名一致（`iconFontWithSize:`），但 **Swift 桥接名不同**：`YRIconFont` 为 `newIconFont(withSize:)`，`CRIconFont` / `BXIconFont` 为 `iconFont(withSize:)`。**生成时以 `design.json` 的 `iconfont.font_call` 为准。**

```objc
+ (UIFont *)iconFontWithSize:(CGFloat)size;       // 类方法
@property (readonly) NSString *<symbolProperty>;  // 实例属性（在 shareInstance 上）
```

Swift 调用形式：

| 用途 | Swift 写法 |
|---|---|
| 字体 | `YRIconFont.newIconFont(withSize:)`；`CRIconFont` / `BXIconFont` 为 `iconFont(withSize:)`（**类方法，不要走 shareInstance**）|
| 码点 | `XXIconFont.shareInstance().<symbolProperty>`（实例属性）|

❌ **绝对不要写** `XXIconFont.shareInstance().iconFontOfSize(<size>)`，OC 头文件里不存在此方法，编译会报 unresolved selector。

### 码点属性名拼接规则（只作参考，现在由数据包预算）

**直接读 `iconfont.objc_property`**，无需手工帕斯卡化。规则（仅供 review）：

| 库 | 属性前缀 | 拼接示例 |
|---|---|---|
| `YRIconFont` | `icon` | `icon_next_12` → `iconIcon_next_12` |
| `CRIconFont` | `icon` | `icon_people_12` → `iconIcon_people_12` |
| `BXIconFont` | **`bx_icon`** | `bx_iconfont_14_arrow_left` → `bx_iconBx_iconfont_14_arrow_left` |

帕斯卡化：symbol 首字母大写，其余字符（包含下划线、数字）原样保留，拼到属性前缀后面。

> 若 `iconfont.objc_property` 拼出的属性名在 `XXIconFont.h` 里查不到，**必须**在生成代码处加注释：
> `// TODO(阶段2): <symbol> 不在 <XXIconFont> 映射表，请人工确认（建议属性名：<objc_property>）`

## 颜色

直接使用 `iconfont.color`（已是 `rgba(...)` 字符串）→ 走 [figma-ios-lux-uistyle-mapping](../figma-ios-lux-uistyle-mapping/SKILL.md) 转 `LuxUIStyle.lux_c*` 或 `UIColor.luxColor(withHexString:alpha:)`。

> 不需要再去查 fills、不需要再去 BFS 子节点：`color_from_descendant=true` 时数据包已经反查过了。

## 尺寸

`iconfont.size_hint` 是命名解析出来的（`icon_xxx_24` → 24）。推荐直接复用 `iconfont.font_call`：

```swift
icon.font = YRIconFont.newIconFont(withSize: 24)   // == iconfont.font_call
```

如果命名没尺寸（少见），从 `node.frame.absolute.w/h` 取较小值兜底；此时 `font_call` 里会留 `<size>` 占位，需手工替换。

## 旋转

`iconfont.rotation`（单位：度）来自节点自身或子 VECTOR：

```swift
// Figma node: I1:407;2:7337  iconfont/icon_back_24，rotation=90
let icon = UILabel()
icon.font = YRIconFont.newIconFont(withSize: 24)
icon.text = YRIconFont.shareInstance().iconIcon_back_24
icon.transform = CGAffineTransform(rotationAngle: 90 * .pi / 180)
```

**特别注意**：很多评论会写「此 iconfont 不应该旋转」/「保持原始方向」，这种评论会被解析为 `tags=["rotation"]`。如果 `node.comments` 里存在该类评论且 `confidence>=medium`，**忽略 `iconfont.rotation` 字段**，按 0 度生成。

## 生成代码模板

### 标签型 iconfont（UILabel）

YR 库（默认）：
```swift
// Figma node: I1:407;2:7337  iconfont/icon_query_24
let queryIcon = UILabel()
queryIcon.font = YRIconFont.newIconFont(withSize: 24)
queryIcon.text = YRIconFont.shareInstance().iconIcon_query_24
queryIcon.textColor = LuxUIStyle.lux_c1()  // rgba(255,255,255,1) → lux_c1（查表）
```

CR 库：
```swift
let peopleIcon = UILabel()
peopleIcon.font = CRIconFont.iconFont(withSize: 12)
peopleIcon.text = CRIconFont.shareInstance().iconIcon_people_12
peopleIcon.textColor = LuxUIStyle.lux_c12_60()
```

BX 库（注意码点属性多一层 `bx_` 前缀）：
```swift
let arrowIcon = UILabel()
arrowIcon.font = BXIconFont.iconFont(withSize: 14)
arrowIcon.text = BXIconFont.shareInstance().bx_iconBx_iconfont_14_arrow_left
arrowIcon.textColor = LuxUIStyle.lux_c6()
```

### 按钮型 iconfont（UIButton + iconfont 标题）

```swift
let backButton = UIButton(type: .system)
backButton.titleLabel?.font = BXIconFont.iconFont(withSize: 24)
backButton.setTitle(BXIconFont.shareInstance().bx_iconBx_iconfont_nav_24_back, for: .normal)
backButton.setTitleColor(LuxUIStyle.lux_c1(), for: .normal)
```

> ⚠️ **三个生成易错点**：
> 1. 字体走**类方法**：YR 为 `newIconFont(withSize:)`，CR/BX 为 `iconFont(withSize:)`；**直接抄 `iconfont.font_call`**。**不要**写成 `shareInstance().iconFontOfSize(...)`
> 2. 码点一律走**实例属性** `XXIconFont.shareInstance().<symbolProperty>`
> 3. BX 库的属性名前缀是 `bx_icon`，YR/CR 是 `icon`

## 自检清单

- [ ] 所有渲染的 iconfont 节点都来自 `design.json[node].iconfont` 字段
- [ ] `iconfont_library` / `_role.is_iconfont_library` 节点已跳过
- [ ] symbol 来自数据包（不是 AI 自己解析的命名）
- [ ] 未在映射表中的 symbol 已加 TODO 注释
- [ ] 颜色走 figma-ios-lux-uistyle-mapping，禁止裸 `UIColor(red:)`
- [ ] 使用到的 `YRIconFont` / `CRIconFont` / `BXIconFont` 已在该 Swift 文件顶部 `import` 对应模块

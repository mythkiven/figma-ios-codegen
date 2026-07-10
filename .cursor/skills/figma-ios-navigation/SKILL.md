---
name: figma-ios-navigation
description: >-
  从 Figma 识别导航栏节点并生成 LuxNavigationView + BXIconFont 代码；ViewController 必须继承 LuxBase* 基类。
  Use when generating navigation bar code from Figma, or when user mentions
  导航栏、LuxNavigationView、BXIconFont、LuxBase、ViewController 继承。
---

# Figma → 导航栏 + ViewController 基类

> 本 skill 涉及的 **宿主类**：`LuxBaseViewController` / `LuxNavigationView` / `LuxNavBarItem` / `BXIconFont` 等，定义见 [figma-ios-PROJECT_BINDING](../figma-ios-PROJECT_BINDING.md) §1 §2 §3。跨项目复用时改 `figma-ios-PROJECT_BINDING.md`，本文件不动。

## ⚡ QUICK_REF

```
识别导航栏      → 节点名含 nav/导航 OR 顶部 y≤60 且 width≥90%屏宽
数据来源        → design.json[node]（INSTANCE 已由 figma-ios-preload-data 自动展开）
VC 基类         → LuxBaseViewController（不是 UIViewController）
代码模板        → LuxNavigationView + @objc isHideNavigationWhenPush()
iconfont 库     → BXIconFont / YRIconFont / CRIconFont（按项目约定）
```

---

## 一、ViewController 基类规则（必须）

从 Figma 生成的 ViewController，**必须**继承 Lux 基类：

| UIKit 原生 | Lux 基类（必须使用）|
|-----------|-------------------|
| `UIViewController` | **`LuxBaseViewController`** |
| `UICollectionViewController` | **`LuxBaseCollectionViewController`** |
| `UITableViewController` | **`LuxBaseTableViewController`** |

`UIView` 子类（如 `CategoryButton`、`StepperView` 等）继承 `UIView` / `UIControl` 即可，不受此规则约束。

### ⚠️ 强制要求：所有继承自 LuxBaseViewController 的类必须实现 `isHideNavigationWhenPush()`

**无论页面是否有自定义导航栏，只要继承自 `LuxBaseViewController` / `LuxBaseCollectionViewController` / `LuxBaseTableViewController`，都必须实现这个方法：**

```swift
@objc public func isHideNavigationWhenPush() -> Bool {
    return true   // 有自定义 LuxNavigationView 时返回 true
    // return false  // 使用系统导航栏时返回 false
}
```

**原因**：
- 不实现此方法 → 默认行为不明确 → 可能导致系统导航栏与自定义导航栏叠加显示
- 有自定义 `LuxNavigationView` 时必须返回 `true`，隐藏系统导航栏
- 无自定义导航栏、使用系统导航栏时返回 `false`

**判断规则**：
- 页面内有 `LuxNavigationView` → `return true`
- 页面无自定义导航栏，使用系统导航栏 → `return false`
- **不允许**不实现此方法

### ⚠️ 重写 LuxBase 基类方法时必须加 `@objc`

LuxBase* 基类中的可重写方法（如 `isHideNavigationWhenPush()`）是 Objective-C 方法，Swift 子类重写时**必须**添加 `@objc` 修饰符，否则不生效。

**常见可重写方法**：

| 方法 | 作用 | 必须加 @objc | 是否必须实现 |
|-----|------|-------------|------------|
| `isHideNavigationWhenPush()` | push 时隐藏系统导航栏 | ✅ 必须 | ✅ **强制实现**（所有继承自 LuxBase* 的 VC） |
| `isHideHomeIndicator()` | 隐藏底部 Home Indicator | ✅ 必须 | ⚪ 可选（默认不隐藏）|
| `preferredStatusBarStyle()` | 设置状态栏样式 | ✅ 必须 | ⚪ 可选（默认 `.default`）|

**错误示例**：
```swift
// ❌ 缺少 @objc，不生效
public func isHideNavigationWhenPush() -> Bool {
    return true
}
```

**正确示例**：
```swift
// ✅ 加上 @objc，生效
@objc public func isHideNavigationWhenPush() -> Bool {
    return true
}
```

**原因**：
- LuxBase* 基类是 Objective-C 实现
- Swift 重写 OC 方法时，编译器无法自动推断 `@objc`
- 必须显式添加 `@objc`，否则 OC runtime 无法识别

---

## 二、导航栏识别规则（优先级从高到低）

### 规则 1：节点命名（最高优先级）

节点 `name` 包含以下关键词之一（大小写不敏感）→ 判定为导航栏：

| 关键词（中文）| 关键词（英文）| 示例 |
|-------------|--------------|------|
| `导航` / `导航栏` / `导航条` | `navigation` / `navbar` / `nav bar` / `nav_bar` | `通用组件/导航栏/左右icon导航栏` |
| `顶栏` / `标题栏` | `titlebar` / `title bar` | `顶栏/深色` |
| 含 `nav` 且非业务词 | `nav-header` / `top-nav` / `navBar` | `nav-container` |

**排除**：节点名含 `导航抽屉` / `侧边导航` / `bottom navigation` → 不是顶部导航栏。

### 规则 2：层级与位置特征（中优先级）

满足以下**全部**条件 → 判定为导航栏：

- 节点类型为 FRAME 或 INSTANCE
- 位于画布顶部：`y ≤ 60`（含状态栏高度）且 `y + height ≤ 100`
- 宽度接近全屏：`width ≥ 屏幕宽度 × 0.9`（如 375×0.9=337.5）
- 高度合理：`40 ≤ height ≤ 100`

### 规则 3：子节点特征（辅助判断）

节点内部包含以下子节点 → 增加导航栏可能性：

- **返回按钮**：子节点名含 `back` / `返回` / `<` / `arrow_left`
- **标题文本**：TEXT 类型，水平居中，字号 ≥ 14pt
- **右侧按钮**：子节点名含 `more` / `share` / `help` / `?`

### 规则 4：INSTANCE 类型（⚠️ 关键步骤）

节点为 INSTANCE 且名称含以下模式 → 直接判定为导航栏组件：

- `通用组件/导航栏/*` / `LuxNavigationView/*` / `NavBar/*`
- `系统控件/Bars_Status/*`（状态栏占位，跳过实现，见 `figma-ios-to-code-conventions`）

**INSTANCE 处理**：`figma-ios-preload-data` 阶段 1 通过 Figma REST API 拉取了完整子树，所有 INSTANCE / SYMBOL **已经展开**，子节点位于 `design.json[instance_id].children`。

```
1. 读 design.json[导航栏节点] → 拿 children 列表
2. 遍历 children：
   - iconfont 节点（node.iconfont 非空）→ 左/中/右 按 frame.relative.x 排序
   - TEXT 节点（node.type == "TEXT" 且水平居中）→ 标题
3. 按 figma-ios-iconfont-mapping 转换为代码
```

---

## 三、导航栏代码写法

### 数据来源规则（强制）⭐️

生成导航栏代码时，**必须**从数据包 `design.json` 读取：

**提取规则**：
1. **标题文本**：在导航栏 children 中找 `type=="TEXT"` 且水平居中的节点 → `node.text.value`
2. **标题颜色**：`node.text.color`（`rgba(...)` 字符串）
3. **背景色**：导航栏节点的 `node.fills[0].color`
4. **左/右按钮 iconfont**：children 中所有 `node.iconfont` 非空的节点，按 `frame.relative.x` 排序判定左/中/右；symbol = `node.iconfont.symbol`
5. **iconfont 颜色**：`node.iconfont.color`（数据包已经从 fills 反查并填好）

**禁止**：
- ❌ 调用 MCP / Figma REST API（已在阶段 1 完成）
- ❌ 依赖 AI 记忆推断样式

### 样式提取规则

颜色都是 `rgba(...)` 字符串，**直接走 figma-ios-lux-uistyle-mapping 查表**：
- 背景色：`design.json[nav].fills[0].color` → `LuxUIStyle.lux_cX()` 或 `.clear` / `.white`
- 标题色：`design.json[title].text.color` → `LuxUIStyle.lux_cX()`
- iconfont 色：`design.json[icon].iconfont.color` → `LuxUIStyle.lux_cX()`

**iconfont 库**：
- 根据项目约定选择：`BXIconFont` / `YRIconFont` / `CRIconFont`
- 从节点名提取尺寸：`iconfont/icon_back_30` → `iconFont(withSize: 30)`

### 标准模板

```swift
import UIKit
import Lux
import BXIconFont

class MyViewController: LuxBaseViewController {

    private lazy var navigationView: LuxNavigationView = {
        let nav = LuxNavigationView(frame: CGRect(
            x: 0,
            y: 0,
            width: LuxUtils.lux_screenWidth(),
            height: LuxUtils.lux_systemNavStatusBarHeight()
        ))
        nav.backgroundColor = .clear  // 或 .white，按设计稿
        nav.titleText = "标题"         // 从 Figma TEXT 节点提取
        nav.titleColor = LuxUIStyle.lux_c12()
        nav.luxTitleLabel?.font = LuxUIStyle.lux_f18_m()  // 从 Figma 字体映射获取

        let leftBackItem = LuxNavBarItem(
            title: BXIconFont.shareInstance().bx_iconBx_iconfont_nav_30_back
        ) { [weak self] _ in
            self?.navigationController?.popViewController(animated: true)
        }
        leftBackItem.iconFont = BXIconFont.iconFont(withSize: 30)
        leftBackItem.titleColor = LuxUIStyle.lux_c12()
        nav.addLeftNavBarItem(leftBackItem)

        // 右侧按钮（若 Figma 有）
        // let rightItem = LuxNavBarItem(title: YRIconFont.shareInstance().iconIcon_query_24) { [weak self] _ in
        //     self?.handleRightButtonTapped()
        // }
        // rightItem.iconFont = YRIconFont.newIconFont(withSize: 24)
        // rightItem.titleColor = LuxUIStyle.lux_c12()
        // nav.addRightNavBarItem(rightItem)

        return nav
    }()

    // ⚠️ 必须实现，隐藏系统 UINavigationBar，避免叠加显示
    // ⚠️ 必须加 @objc 修饰符，否则不生效（LuxBase 基类是 OC 实现）
    @objc public func isHideNavigationWhenPush() -> Bool {
        return true
    }

    override func viewDidLoad() {
        super.viewDidLoad()
        view.addSubview(navigationView)

        navigationView.snp.makeConstraints { make in
            make.top.leading.trailing.equalToSuperview()
            make.height.equalTo(LuxUtils.lux_systemNavStatusBarHeight())
        }
    }
}
```

### 关键参数

| 参数 | 值 | 说明 |
|-----|---|------|
| 宽度 | `LuxUtils.lux_screenWidth()` | 全屏宽度 |
| 高度 | `LuxUtils.lux_systemNavStatusBarHeight()` | ⚠️ 自动适配：iPhone X+ = 88pt，iPhone 8- = 64pt（含状态栏） |
| 返回按钮 iconfont | `BXIconFont.shareInstance().bx_iconBx_iconfont_nav_30_back` | ⚠️ 根据项目调整字体库（BX/YR/CR），从节点名提取尺寸 |
| 返回按钮字号 | `BXIconFont.iconFont(withSize: 30)` | 从 Figma 节点名提取：`icon_back_30` → 30 |
| 标题颜色 | 从节点数据包 `text_color.value` 转换 | 白色 → `lux_c2()`，深色 → `lux_c12()` |
| 标题字体 | `nav.luxTitleLabel?.font = LuxUIStyle.lux_f18_m()` | ⚠️ 通过 `luxTitleLabel` 属性访问（只读），从 Figma 字体映射获取 |
| 按钮颜色 | 从节点数据包 `text_color.value` 转换 | 白色 → `lux_c2()`，深色 → `lux_c12()` |

### 提取各元素的位置判断

| 位置 | 条件 | 对应部分 |
|------|------|---------|
| 左侧 | `x + width/2 < 父宽度 / 3` | `leftBackItem` |
| 中间 | `父宽度/3 ≤ x+width/2 ≤ 父宽度×2/3` | `titleText` |
| 右侧 | `x + width/2 > 父宽度 × 2/3` | `rightItem` |

---

## 四、边缘情况

### 仅有状态栏占位（无导航栏）

节点为 `系统控件/Bars_Status/Dark` 等 → 不生成 `LuxNavigationView`，仅预留高度：

```swift
let statusBarHeight = LuxUtils.lux_systemStatusBarHeight()
```

### 导航栏与状态栏分为两个 INSTANCE

常见：`1:406 系统控件/Bars_Status/Dark`（状态栏）+ `1:407 通用组件/导航栏/*`（导航栏）→ 合并生成一个 `LuxNavigationView`，frame 高度使用 `systemNavStatusBarHeight`（已含状态栏）。

### 自定义导航栏无标准命名

位置 + 尺寸符合规则 2，但名称为通用词（如 `Frame 123`）→ 生成代码时添加注释：

```swift
// Figma 节点 1:407 - 疑似导航栏（位于顶部 y=44, height=44）
private lazy var navigationView: LuxNavigationView = { ... }()
```

### 标题区域为图片 logo

```swift
nav.configCenterCustomView(logoImageView)
```

### 不应识别为导航栏的情况

- **底部 TabBar**：`y > 屏幕高度 × 0.8`
- **浮层标题栏**：父节点为弹窗/浮层
- **列表 section header**：在 ScrollView / TableView 内部

### 多个右侧按钮

Figma 中有多个右侧按钮（如 分享 + 更多）：

```swift
// 按钮 1（最右侧，x 值最大）
let rightItem1 = LuxNavBarItem(
    title: BXIconFont.shareInstance().bx_iconBx_iconfont_nav_24_share
) { [weak self] _ in
    self?.handleShare()
}
rightItem1.iconFont = BXIconFont.iconFont(withSize: 24)
rightItem1.titleColor = LuxUIStyle.lux_c12()
nav.addRightNavBarItem(rightItem1)

// 按钮 2（靠左一点，x 值较小）
let rightItem2 = LuxNavBarItem(
    title: BXIconFont.shareInstance().bx_iconBx_iconfont_nav_24_more
) { [weak self] _ in
    self?.handleMore()
}
rightItem2.iconFont = BXIconFont.iconFont(withSize: 24)
rightItem2.titleColor = LuxUIStyle.lux_c12()
nav.addRightNavBarItem(rightItem2)
```

**添加顺序**：按 Figma 中从左到右的顺序添加（LuxNavigationView 会自动右对齐排列）

---

## 相关

- **总入口**：[figma-ios-playbook](../figma-ios-playbook/SKILL.md)
- **数据包 schema**：`figma-ios-preload-data/docs/DATA_PACKAGE_SCHEMA.md`（权威字段定义）
- **节点跳过规则**：[figma-ios-to-code-conventions](../figma-ios-to-code-conventions/SKILL.md)
- **iconfont 转换**：[figma-ios-iconfont-mapping](../figma-ios-iconfont-mapping/SKILL.md)
- **颜色字体**：[figma-ios-lux-uistyle-mapping](../figma-ios-lux-uistyle-mapping/SKILL.md)
- **垂直布局 & Safe Area**：[figma-ios-vertical-layout-safearea](../figma-ios-vertical-layout-safearea/SKILL.md)

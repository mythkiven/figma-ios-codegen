# figma-ios-PROJECT_BINDING

> **这是一个项目宿主绑定层**：把通用 skill 里需要"按宿主项目改名"的内容集中到这一页，避免散落在多个 skill 里。
> 跨项目复用本套 skills 时，**只需要改本文件**，其他 skill 文件保持不动。

---

## 0. 类名前缀（class_prefix）⭐️

```
class_prefix = Ypp
```

**消费优先级（4 级，第一条命中即生效）**：

1. **用户消息里的显式声明** —— IDE 聊天场景（Cursor agent 读本轮用户提示词），抓到 `前缀CR` / `用 YR 前缀` / `prefix: BX` 等；详细正则见 [`figma-ios-codegen-workflow.mdc` §「业务类前缀」](../rules/figma-ios-codegen-workflow.mdc)。agent 抓到后必须在回复开头确认「类名前缀：`<P>`（来源：用户消息）」。
2. **CLI 临时覆盖**：`./run.sh ... --class-prefix YR`（由 driver `figma_to_code.py` 以 `CLASS_PREFIX = <P>` 注入 prompt）
3. **本文件里的 `class_prefix = ...`**（当前值 `Ypp`）
4. 以上都没有 → 回退 `Ypp`

> 两种使用场景一致：CLI 场景 driver 处理 #2-#4，agent 再按规则叠加 #1；IDE 聊天场景 agent 读 workflow 规则按 #1、#3、#4 自己匹配。

**应用范围**（所有新生成的顶层类型声明）：

| 抽象角色 | 生成示例 |
|---|---|
| ViewController | `YppFillOrderViewController` / `YppFillOrderVC` |
| View | `YppOrderHeaderView` |
| Cell | `YppRequirementCell` |
| Model / struct | `YppRequirementModel` |
| Service / Manager / ViewModel | `YppRequirementService` |

**例外（不加前缀）**：

- `extension XxxVC: ...` — extension 跟着主类名走，不重复写前缀
- 继承或直接引用宿主基类（`LuxBaseViewController` / `LuxUIStyle` / `YRIconFont` 等）— 本身就是宿主侧名字，不动
- `private` / `fileprivate` 的文件内辅助类型（`enum` / 小 `struct`）— 不污染

**自动对账**：交付前扫所有 `class` / `struct` / `protocol` 顶层声明，不带前缀的应列出并补齐。

**跨项目接入**：改本段的 `class_prefix` 一行即可，不需要动任何 skill 或代码。

---

## 1. ViewController / View 基类

| 抽象角色 | 当前宿主类 | 备注 |
|---|---|---|
| ViewController 基类 | `LuxBaseViewController` | 替代 `UIViewController` |
| CollectionViewController 基类 | `LuxBaseCollectionViewController` | 替代 `UICollectionViewController` |
| TableViewController 基类 | `LuxBaseTableViewController` | 替代 `UITableViewController` |
| View 基类 | `UIView` / `UIControl`（无定制基类） | 不强制 |

> 重写基类方法时是否要 `@objc`：
> 当前宿主基类是 OC 实现，**Swift 子类重写必须加 `@objc`**（详见 `figma-ios-navigation/SKILL.md` 第二章）。
> 如换成纯 Swift 基类，可在本表追加一行豁免。

---

## 2. 设计系统（颜色 / 字体 / 工具）

| 抽象角色 | 当前宿主 API |
|---|---|
| 设计系统色板（语义色） | `LuxUIStyle.lux_cN()` / `LuxUIStyle.lux_cN_NN()` |
| 设计系统字体 | `LuxUIStyle.lux_fN()` / `LuxUIStyle.lux_fN_m()` / `LuxUIStyle.dinAlternate(ofSize:)` |
| 任意 hex 兜底 | `UIColor.luxColor(withHexString:alpha:)` |
| 屏宽工具 | `LuxUtils.lux_screenWidth()` |
| 状态栏 + 导航栏总高 | `LuxUtils.lux_systemNavStatusBarHeight()` |
| 状态栏高度 | `LuxUtils.lux_systemStatusBarHeight()` |
| 导航栏组件 | `LuxNavigationView` + `LuxNavBarItem` |

> 完整颜色 / 字体映射：`.cursor/skills/figma-ios-lux-uistyle-mapping/lux_color_map.json` / `lux_font_map.json`。

---

## 3. iconfont 库

宿主项目同时使用 3 套 iconfont 库，按以下优先级选择：

| iconfont 库 | 触发条件 |
|---|---|
| `BXIconFont` | 命名以 `bx_*` 开头 / 用于导航栏 / 项目宿主为 BX* |
| `CRIconFont` | 命名以 `cr_*` 开头 / 项目宿主为 CR* |
| `YRIconFont` | **默认主库**（其余情况） |

### 调用 API（强制；YR 字体方法名例外）⚠️

| 用途 | API | 调用形式（**OC 类方法 / OC 实例属性**）|
|---|---|---|
| 字体（UIFont） | `+ (UIFont *)iconFontWithSize:(CGFloat)size` | **类方法**：`YRIconFont.newIconFont(withSize:)`；`CRIconFont` / `BXIconFont` 为 `iconFont(withSize:)` |
| 码点（NSString） | `@property (readonly) NSString *xxx;` | **实例属性**：`XXIconFont.shareInstance().<symbolProperty>` |

**绝对不要写**：
- ❌ `YRIconFont.shareInstance().iconFontOfSize(12)` —— OC 头文件里**不存在**此方法
- ❌ `YRIconFont.iconFontOfSize(12)` —— 同上
- ❌ `YRIconFont.iconIcon_next_12` —— 码点是实例属性，不是类属性

### 码点属性命名规则（关键）

`XXIconFont.h` 里 OC 属性命名 = **库前缀** + 帕斯卡化的 symbol：

| 库 | 属性前缀 | 示例（symbol → 属性名） |
|---|---|---|
| `YRIconFont` | `icon` | `icon_next_12` → `iconIcon_next_12`<br>`icon_back_24` → `iconIcon_back_24` |
| `CRIconFont` | `icon` | `icon_people_12` → `iconIcon_people_12` |
| `BXIconFont` | **`bx_icon`** | `bx_iconfont_14_arrow_left` → `bx_iconBx_iconfont_14_arrow_left`<br>`bx_iconfont_nav_30_back` → `bx_iconBx_iconfont_nav_30_back` |

帕斯卡化规则：把 symbol 第一个字母大写，其余字符（含下划线、数字）原样保留，拼到前缀后面。

### 标准调用模板（Swift）

YR 库：
```swift
let label = UILabel()
label.font = YRIconFont.newIconFont(withSize: 12)
label.text = YRIconFont.shareInstance().iconIcon_next_12
label.textColor = LuxUIStyle.lux_c12()
```

CR 库：
```swift
let label = UILabel()
label.font = CRIconFont.iconFont(withSize: 13)
label.text = CRIconFont.shareInstance().iconIcon_people_12
label.textColor = LuxUIStyle.lux_c12_60()
```

BX 库（注意：码点属性多一层 `bx_` 前缀）：
```swift
let label = UILabel()
label.font = BXIconFont.iconFont(withSize: 12)
label.text = BXIconFont.shareInstance().bx_iconBx_iconfont_14_arrow_left
label.textColor = LuxUIStyle.lux_c6()
```

> 命名约定与项目 `iconFont.json` 一致；如果生成时拼出的属性名在对应 `XXIconFont.h` 里查不到，必须加注释：
> `// TODO(阶段2): <symbol> 不在 <XXIconFont> 映射表，请人工确认（建议属性名：<拼出的属性名>）`

---

## 4. 跨项目接入指引

把本套 skills 拷到新项目后：

1. 改本文件 §0 `class_prefix` 一行（业务类前缀）
2. 改本文件 §1 §2 §3，对齐新宿主的基类 / 设计系统 / iconfont 库命名
3. 跑一遍 `MAINTAINER_GUIDE.md` 里的「改类名」自检，确认还有没有遗漏的硬编码
4. 跑一遍 `figma-ios-preload-data/` 自检：`python3 -m src.cli --self-check-only`

> 数据包路径、节点字段语义（`design.json[node].iconfont` / `frame.relative` 等）是项目无关的，不需要改。

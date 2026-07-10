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

### 颜色 / 字体（映射表，优先）

| 配置 | 路径 |
|------|------|
| 颜色 map | `.cursor/bindings/color_map.json` |
| 字体 map | `.cursor/bindings/font_map.json` |
| Lux 示例 | `.cursor/bindings/examples/lux/` |

规则：命中 `map` → 原样输出 value；未命中 → `fallback`（标准 UIKit）。详见 [figma-ios-lux-uistyle-mapping](./figma-ios-lux-uistyle-mapping/SKILL.md)。

### 其它宿主 API（本轮未改为 map，仍按表）

| 抽象角色 | 当前宿主 API |
|---|---|
| 屏宽工具 | `LuxUtils.lux_screenWidth()` |
| 状态栏 + 导航栏总高 | `LuxUtils.lux_systemNavStatusBarHeight()` |
| 状态栏高度 | `LuxUtils.lux_systemStatusBarHeight()` |
| 导航栏组件 | `LuxNavigationView` + `LuxNavBarItem` |

---

## 3. iconfont

| 配置 | 路径 |
|------|------|
| iconfont map | `.cursor/bindings/iconfont_map.json` |
| Lux/YR/CR 示例 | `.cursor/bindings/examples/lux/iconfont_map.json` |

规则：用 `design.json[node].iconfont.symbol` 查 `map`；命中用 `font`/`text`；未命中用 `fallback` + TODO。  
**禁止**在 skill 里手工帕斯卡化或写死 `YRIconFont` 调用约定——公司差异只写在 JSON 里。  
详见 [figma-ios-iconfont-mapping](./figma-ios-iconfont-mapping/SKILL.md)。

---

## 4. 跨项目接入指引

把本套 skills 拷到新项目后：

1. 改本文件 §0 `class_prefix` 一行（业务类前缀）
2. 改本文件 §1（基类）与下方「其它宿主 API」；**颜色 / 字体 / iconfont 只改 `.cursor/bindings/*.json`**
3. 需要 Lux 时：`cp .cursor/bindings/examples/lux/{color,font,iconfont}_map.json .cursor/bindings/`
4. 跑一遍 `figma-ios-preload-data/` 自检：`python3 -m src.cli --self-check-only`

> 数据包路径、节点字段语义（`design.json[node].iconfont` / `frame.relative` 等）是项目无关的，不需要改。

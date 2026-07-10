# figma-ios-PROJECT_BINDING

> **权威配置**：[`.cursor/bindings/`](../bindings/README.md)（`host.json` + `color/font/iconfont_map.json`）。  
> 本文是可读摘要；**改宿主只改 bindings JSON**，改本文不会生效。

当前默认示例前缀为 **MK**（`MKUIStyle` / `MKIconFont` / `MKBase*`）。接入：

```bash
cp .cursor/bindings/examples/mk/*.json .cursor/bindings/   # 或自建 map/host
```

---

## 0. 类名前缀（class_prefix）

读 `host.json`：

- `class_prefix`（可为空）
- 空则用 `class_prefix_fallback`（本仓示例为 `MK`；自建 vanilla 可用 `App`）

**消费优先级（4 级，第一条命中即生效）**：

1. 用户消息显式声明（如「前缀 App」）— 见 workflow / `AGENTS.md`
2. CLI `--class-prefix`（若有外部 driver）
3. `host.json` 的 `class_prefix`（非空时）
4. `host.json` 的 `class_prefix_fallback`

所有新建顶层 `class` / `struct` / `protocol` 带此前缀。

**豁免**：`extension`；**引用** `host.bases` / map value 中的已有类型（不新建）；`private`/`fileprivate` 文件内辅助类型。

---

## 1. 基类

读 `host.json` → `bases`（示例：`MKBaseViewController` 等）：

| 抽象角色 | 字段 |
|---------|------|
| ViewController | `bases.view_controller` |
| CollectionViewController | `bases.collection_view_controller` |
| TableViewController | `bases.table_view_controller` |
| View | `bases.view` |

`base_is_objc == true` 时，重写基类方法必须加 `@objc`。  
`vc_required_overrides` 非空时，每个生成的 VC 必须按模板输出（占位符 `{has_custom_nav}` = 页面是否用了自定义导航）。

---

## 2. 颜色 / 字体 / iconfont

| 配置 | 路径 | 示例 value |
|------|------|------------|
| 颜色 | `bindings/color_map.json` | `MKUIStyle.mk_c12()` |
| 字体 | `bindings/font_map.json` | `MKUIStyle.mk_f14_m()` |
| iconfont | `bindings/iconfont_map.json` | `MKIconFont.shared().mk_*` |

命中 → **原样输出** map value；未命中 → 同文件 `fallback`（UIKit）。  
Skill：[design-token-mapping](./figma-ios-design-token-mapping/SKILL.md)、[iconfont-mapping](./figma-ios-iconfont-mapping/SKILL.md)。

---

## 3. 导航 / 工具 API

读 `host.json`：

| 需求 | 字段 | 示例 |
|------|------|------|
| 导航策略 | `navigation.strategy`：`system` \| `custom` | `custom` |
| 自定义导航类 | `navigation.custom_nav_class` / `custom_nav_item_class` | `MKNavigationView` |
| 屏宽 | `utils.screen_width` | `MKUtils.mk_screenWidth()` |
| 状态栏+导航高 | `utils.status_bar_nav_height` | `MKUtils.mk_systemNavStatusBarHeight()` |
| 状态栏高 | `utils.status_bar_height` | `MKUtils.mk_systemStatusBarHeight()` |

生成时**原样使用这些表达式**，不要在 skill 里写死工具类名。

---

## 4. 其它可选

| 字段 | 说明 |
|------|------|
| `layout_engine` | 如 `snapkit` |
| `interaction` | `target_action` / `rxswift` |
| `image_load_template` | 远程图，`{url}` 占位 |

---

## 5. 接入清单

1. 改 `bindings/host.json`（前缀、基类、导航、utils）
2. 改三张 `*_map.json`（或从 `examples/mk/` 复制）
3. `cd .cursor/figma-ios-preload-data && python3 -m src.cli --self-check-only`

数据包字段语义与宿主无关，无需改。

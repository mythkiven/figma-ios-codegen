# Bindings：宿主定制（权威）

阶段 2 生成代码时，**宿主差异只改本目录**。Skills / rules **不**写死设计系统类名。

当前仓库默认示例使用统一前缀 **MK**：

| API | 示例 |
|-----|------|
| 颜色 | `MKUIStyle.mk_c12()` |
| 字体 | `MKUIStyle.mk_f14_m()` |
| iconfont | `MKIconFont.iconFont(withSize: 24)` + `MKIconFont.shared().mk_icon_query_24` |
| 基类 / 前缀 | `MKBaseViewController` / `class_prefix: "MK"` |

## 文件

| 文件 | 用途 |
|------|------|
| `color_map.json` | 颜色事实 → Swift 代码片段 |
| `font_map.json` | 字体事实 → Swift 代码片段 |
| `iconfont_map.json` | Figma `symbol` → `{font, text}` |
| `host.json` | 类前缀、基类、导航、utils、布局/交互偏好 |

备份（与当前默认相同）：

```bash
cp examples/mk/*.json .
```

可读说明（与本文件一致）：[`figma-ios-PROJECT_BINDING.md`](../skills/figma-ios-PROJECT_BINDING.md)。

## 查表规则（强制）

1. 从数据包读出 Figma **事实**（`rgba(...)` / font / **symbol**）
2. 查对应 `map`
3. **命中** → **原样输出** value（可替换 `{size}` / `{r}` `{g}` `{b}` `{a}` 等占位符）
4. **未命中** → 用同文件 `fallback`（标准 UIKit）
5. **禁止**臆造未在 map 中的 `MK*` / 其它宿主 API；**禁止**把 value 再「翻译」一遍

阶段 1 **不再**往 `design.json` 写 `font_call` / `objc_property` / `lib_hint`；icon 代码只认本目录 `iconfont_map.json`。

## host.json

| 字段 | 含义 | 当前示例 |
|------|------|----------|
| `class_prefix` | 新建类型前缀 | `MK` |
| `class_prefix_fallback` | prefix 为空时的兜底 | `MK`（自建可改 `App`） |
| `bases.*` | VC / Collection / Table / View 基类 | `MKBaseViewController` 等 |
| `base_is_objc` | 基类是否 OC（重写需 `@objc`） | `true` |
| `vc_required_overrides` | VC 必带方法模板 | 见文件 |
| `navigation.*` | `system` \| `custom` + 自定义导航类 | `MKNavigationView` 等 |
| `utils.*` | 屏宽 / 状态栏高度表达式 | `MKUtils.mk_*()` |
| `layout_engine` / `interaction` / `image_load_template` | 可选偏好 | snapkit / rxswift / sd_setImage |

## 换成自己的基建

1. 改三张 `*_map.json`（一个色值/字体/symbol → 一段 Swift）
2. 改 `host.json`（前缀、基类、导航、utils）
3. 或清空各 `map`，把 `host` 改成纯 UIKit（`UIViewController` + `App` 前缀）后只用 fallback

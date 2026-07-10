# Bindings：企业定制配置

阶段 2 生成代码时，**企业差异只改本目录**。

当前默认映射使用统一前缀 **MK**（`MKUIStyle` / `MKIconFont` / `MKBase*`）。换宿主时改这些 JSON，或清空 `map` 只用 UIKit fallback。

## 文件

| 文件 | 用途 | 当前 |
|------|------|------|
| `color_map.json` | 颜色 → Swift 代码片段 | `MKUIStyle.mk_c*()` |
| `font_map.json` | 字体 → Swift 代码片段 | `MKUIStyle.mk_f*()` |
| `iconfont_map.json` | symbol → `{font,text}` | `MKIconFont.shared().mk_*` |
| `host.json` | 基类、前缀、导航、utils | `MK` / `MKBase*` |

`examples/lux/` 为同内容备份（历史目录名），便于对照或重置：

```bash
cp examples/lux/*.json .
```

## 查表规则（颜色 / 字体 / iconfont）

1. 从数据包读出 Figma 事实（rgba / font / **symbol**）
2. 查对应 `map`
3. **命中** → 原样输出 value（可替换 `{size}` / `{r}` 等）
4. **未命中** → 用同文件 `fallback`（标准 UIKit）

阶段 1 **不再**往 `design.json` 写 `font_call` / `objc_property` / `lib_hint`；icon 代码只认本目录 `iconfont_map.json`。

## host.json

| 字段 | 含义 |
|------|------|
| `class_prefix` | 业务类前缀（当前 `MK`） |
| `bases.*` | VC / Collection / Table / View 基类 |
| `base_is_objc` | 基类是否 OC（重写需 `@objc`） |
| `vc_required_overrides` | VC 必带方法模板 |
| `navigation.*` | `system` \| `custom` + 自定义导航类名 |
| `utils.*` | 屏宽 / 状态栏高度表达式 |
| `layout_engine` / `interaction` / `image_load_template` | 可选偏好 |

## 换成自己的基建

按「一个色值/字体/symbol → 一段代码」改 `map`；按宿主基类改 `host.json`。  
需要空白起步时，把各文件 `map` 清空并改 `host` 为 UIKit 即可。

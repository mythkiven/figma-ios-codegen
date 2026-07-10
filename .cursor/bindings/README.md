# Bindings：企业定制配置

阶段 2 生成代码时，**企业差异只改本目录**，不要改 skill 正文。

## 文件

| 文件 | 用途 |
|------|------|
| `color_map.json` | 颜色：命中 → 代码片段；未命中 → UIKit fallback |
| `font_map.json` | 字体：同上 |
| `iconfont_map.json` | iconfont symbol → `{font, text}` |
| `host.json` | 基类、类前缀、导航策略、屏宽/状态栏工具等 |

## 查表规则（颜色 / 字体 / iconfont）

1. 从数据包读出 Figma 事实（rgba / font / symbol）
2. 查对应 `map`
3. **命中** → 原样输出 value（可替换 `{size}` / `{r}` 等）
4. **未命中** → 用同文件 `fallback`

## host.json（结构性宿主）

| 字段 | 含义 |
|------|------|
| `class_prefix` | 业务类前缀；空则用 `class_prefix_fallback`（可再被用户消息覆盖） |
| `bases.*` | VC / Collection / Table / View 基类名 |
| `base_is_objc` | 基类是否 OC；`true` 时重写方法需 `@objc` |
| `vc_required_overrides` | 每个生成的 VC 必须带的方法模板；`{has_custom_nav}` = `true`/`false` |
| `navigation.strategy` | `system` = 系统导航栏；`custom` = 用 `custom_nav_class` |
| `utils.*` | 屏宽 / 状态栏高度等表达式 |
| `layout_engine` | 如 `snapkit` |
| `interaction` | 如 `target_action` / `rxswift` |
| `image_load_template` | 远程图加载模板，`{url}` 占位 |

## 接入

```bash
# 个人：保持默认空 map + vanilla host.json 即可

# 公司 Lux 示例：
cp examples/lux/color_map.json color_map.json
cp examples/lux/font_map.json font_map.json
cp examples/lux/iconfont_map.json iconfont_map.json
cp examples/lux/host.json host.json
```

`map` / host 里的代码字段必须是可编译 Swift 片段（或带占位符），不要只写 token 名。

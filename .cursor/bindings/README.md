# Bindings：企业定制映射表

阶段 2 生成颜色 / 字体 / iconfont 代码时，**优先查本目录映射表**；未命中再用 `fallback`（标准 UIKit）。

## 文件

| 文件 | 用途 | Key | Value |
|------|------|-----|-------|
| `color_map.json` | 颜色 | hex / `rgba(...)` / `r,g,b,a` | 一段可粘贴的 Swift 颜色表达式 |
| `font_map.json` | 字体 | `Family,Weight,Size` | 一段可粘贴的 Swift 字体表达式 |
| `iconfont_map.json` | 图标字体 | Figma symbol（如 `icon_next_12`） | `{ "font", "text" }` 两段表达式 |

## 查表规则（skill 强制）

1. 从数据包读出 Figma 事实（rgba / font / symbol）
2. 在对应 `map` 里查找
3. **命中** → 原样输出 `map` 里的代码（可替换 `{size}` / `{r}` 等占位符）
4. **未命中** → 用同文件的 `fallback` 模板

## 接入自己的设计系统

```bash
# 从空表开始自己填，或复制 Lux 示例再改
cp examples/lux/color_map.json color_map.json
cp examples/lux/font_map.json font_map.json
cp examples/lux/iconfont_map.json iconfont_map.json
```

`map` 里每一项的 value **必须是可编译的 Swift 片段**（或带占位符的模板），不要只写 token 名再让模型猜 API。

## 默认

仓库默认三张表的 `map` 为空 → 全部走 UIKit fallback，个人开发者开箱即用。  
公司 Lux 映射在 `examples/lux/`。

---
name: figma-ios-lux-uistyle-mapping
description: >-
  Maps Figma colors and fonts to company Lux design system (LuxUIStyle) for iOS.
  Reads normalized rgba/font fields directly from figma-ios-preload-data data package (design.json),
  then maps to LuxUIStyle methods (lux_c*, lux_f*, dinAlternate, etc.).
  Use when generating iOS color/font code from data package.
---

# LuxUIStyle 映射规则：数据包 → Swift

> 本 skill 涉及的 **宿主类**：`LuxUIStyle` / `UIColor.luxColor(...)` 等，定义见 [figma-ios-PROJECT_BINDING](../figma-ios-PROJECT_BINDING.md) §2。跨项目复用时改 `figma-ios-PROJECT_BINDING.md` + `lux_color_map.json` / `lux_font_map.json`，本文件不动。

## 🎯 核心原则

⚠️ **数据来源**：
- 颜色：`design.json[node_id].fills[].color`（已规范化为 `rgba(...)` 字符串）
- 字体：`design.json[node_id].font` 与 `text` 字段
- 评论覆盖：`design.json[node_id].comments` 中 confidence>=medium 的 color_change 评论

⚠️ **权威映射表**：
- 颜色映射：`.cursor/skills/figma-ios-lux-uistyle-mapping/lux_color_map.json`（168 个方法）
- 字体映射：`.cursor/skills/figma-ios-lux-uistyle-mapping/lux_font_map.json`（48 个方法）

⚠️ **禁止硬编码**：所有映射必须查询 JSON 文件，不可手写映射表！

⚠️ **禁止再调 MCP / Tailwind 解析**：原 `extract_styles_from_mcp.py` 流程已废弃。

---

## QUICK_REF

### 颜色映射（查表）

```python
import json

# 1. 读取映射表
color_map = json.load(open(".cursor/skills/figma-ios-lux-uistyle-mapping/lux_color_map.json"))

# 2. 查询 Figma 颜色 → LuxUIStyle
rgba_key = "255,255,255,0.9"  # 从 Figma 解析
method = color_map['reverse_map'].get(rgba_key)  # → "lux_c12_90"

# 3. 生成代码
# → LuxUIStyle.lux_c12_90()
```

**常用颜色速查**：

| Figma RGBA | LuxUIStyle | 说明 |
|-----------|-----------|------|
| `rgba(255,255,255,1.0)` | `lux_c12()` | 白色 |
| `rgba(255,255,255,0.9)` | `lux_c12_90()` | 白色 90% |
| `rgba(0,0,0,1.0)` | `lux_c1()` | 黑色 |
| `rgba(17,17,17,1.0)` | `lux_c2()` | 深灰 |
| `rgba(246,247,249,1.0)` | `lux_c10()` | 浅灰背景 |

---

### 字体映射（查表）

```python
import json

# 1. 读取映射表
font_map = json.load(open(".cursor/skills/figma-ios-lux-uistyle-mapping/lux_font_map.json"))

# 2. 查询 Figma 字体 → LuxUIStyle
key = "PingFang SC,Medium,14"  # family,weight,size
method = font_map['reverse_map'].get(key)  # → "lux_f14_m"

# 3. 生成代码
# → LuxUIStyle.lux_f14_m()
```

**常用字体速查**：

| Figma 字体 | LuxUIStyle | 说明 |
|-----------|-----------|------|
| PingFang SC 12pt Regular | `lux_f12()` | 正文 |
| PingFang SC 14pt Regular | `lux_f14()` | 正文 |
| PingFang SC 14pt Medium | `lux_f14_m()` | 标题 |
| PingFang SC 16pt Medium | `lux_f16_m()` | 大标题 |
| PingFang SC 16pt Semibold | `lux_f16_s()` | 强调 |

**支持字号**：8, 9, 10, 11, 12, 13, 14, 15, 16, 18, 20, 22, 24, 28, 30, 36

---

## 📋 查询函数

### 颜色查询函数

```python
def find_lux_color_method(rgba_str):
    """
    根据 RGBA 值查找对应的 LuxUIStyle 方法
    
    参数: rgba_str = "rgba(255,255,255,0.9)"
    返回: "lux_c12_90" 或 None
    """
    import json
    
    # 读取映射表
    color_map = json.load(open(".cursor/skills/figma-ios-lux-uistyle-mapping/lux_color_map.json"))
    
    # 解析 rgba → {'r': 255, 'g': 255, 'b': 255, 'a': 0.9}
    rgba = parse_rgba(rgba_str)
    
    # 构建查询 key
    key = f"{rgba['r']},{rgba['g']},{rgba['b']},{rgba['a']}"
    
    # 查询反向映射表
    method_name = color_map['reverse_map'].get(key)
    
    return method_name  # "lux_c12_90" 或 None
```

**使用示例**：

```python
# 示例 1：找到对应的 LuxUIStyle（推荐）
rgba_str = "rgba(255,255,255,0.9)"
method = find_lux_color_method(rgba_str)  # → "lux_c12_90"
if method:
    code = f"label.textColor = LuxUIStyle.{method}()"  # ✅ 正确
    # ❌ 禁止: f"label.textColor = LuxUIStyle.lux_c12().withAlphaComponent(0.9)"
else:
    # 无对应 LuxUIStyle（使用 hex + alpha）
    hex_color, alpha = rgba_to_hex_alpha(rgba_str)  # "#FFFFFF", 0.35
    code = f'label.textColor = UIColor.luxColor(withHexString: "{hex_color}", alpha: {alpha})'  # ✅

# 示例 2：opacity 已合并
# 数据包已把 Figma opacity 合并到 fills[].color 的 alpha 通道，
# 阶段 2 直接读到的就是 final color，不需要再 apply_opacity。
```

---

### 字体查询函数

```python
def map_font_to_lux(family, weight, size):
    """
    根据字体族、字重、字号映射到 LuxUIStyle 方法
    
    参数: family="PingFang SC", weight="Medium", size=14
    返回: "LuxUIStyle.lux_f14_m()" 或 None
    """
    import json
    
    # 读取映射表
    font_map = json.load(open(".cursor/skills/figma-ios-lux-uistyle-mapping/lux_font_map.json"))
    
    # 标准化 family（"PingFangSC" → "PingFang SC"）
    family_normalized = family.replace("-", " ").strip()
    if "PingFang" in family_normalized and "SC" not in family_normalized:
        family_normalized = "PingFang SC"
    
    # 标准化 weight
    weight_map = {
        "Regular": "Regular", "400": "Regular", "normal": "Regular",
        "Medium": "Medium", "500": "Medium",
        "Semibold": "Semibold", "600": "Semibold",
        "Bold": "Bold", "700": "Bold",
    }
    weight_normalized = weight_map.get(weight, weight)
    
    # 构建查询 key
    key = f"{family_normalized},{weight_normalized},{int(size)}"
    
    # 查询反向映射表
    method_name = font_map['reverse_map'].get(key)
    
    if method_name:
        return f"LuxUIStyle.{method_name}()"
    
    # 特殊处理：DIN 字体
    if "DIN" in family:
        return f"LuxUIStyle.dinAlternate(ofSize: {size})"
    
    return None
```

**使用示例**：

```python
# 示例 1：PingFang（在 LuxUIStyle 中）
lux_method = map_font_to_lux("PingFang SC", "Medium", 14)
# → "LuxUIStyle.lux_f14_m()"

# 示例 2：DIN（在 LuxUIStyle 中）
lux_method = map_font_to_lux("DIN Alternate", "Bold", 16)
# → "LuxUIStyle.dinAlternate(ofSize: 16)"

# 示例 3：不在 LuxUIStyle 中（需兜底）
lux_method = map_font_to_lux("HYYaKuHei", "85J", 14)
# → None
# 生成兜底代码：
code = f'UIFont(name: "HYYaKuHei-85J", size: 14) ?? LuxUIStyle.lux_f14_m()'
```

---

## 🔧 从数据包字段提取样式

### 颜色：来自 `design.json[node].fills[].color` 或 `node.text.color`

字段已是 `rgba(255,255,255,0.9)` 字符串格式，**直接查表**：

```python
# design.json 节点片段
node = {
  "id": "1:291",
  "fills": [{"type": "SOLID", "color": "rgba(255,255,255,0.9)"}],
  "text": {"value": "填写要求", "color": "rgba(255,255,255,0.9)"}
}

color_str = node["text"]["color"]                # "rgba(255,255,255,0.9)"
method = find_lux_color_method(color_str)        # "lux_c12_90"
```

> Figma `opacity` 已被数据包脚本合并到 `fills[].color` 的 alpha 通道，无需再 `apply_opacity`。

完整示例：

```swift
// design.json[1:291].text.color = "rgba(255,255,255,0.9)"
// 查询: 255,255,255,0.9 → lux_c12_90
label.textColor = LuxUIStyle.lux_c12_90()  // ✅

// design.json[1:292].text.color = "rgba(255,255,255,0.35)"
// 查询: 255,255,255,0.35 → None
label.textColor = UIColor.luxColor(withHexString: "#FFFFFF", alpha: 0.35)  // ✅
```

iconfont 颜色直接读 `node.iconfont.color`（同样是 `rgba(...)` 字符串）。

---

### 字体：来自 `design.json[node].font`

```python
# design.json 节点片段
node = {
  "id": "1:291",
  "font": {"family": "PingFang SC", "weight": "Medium", "size": 14, "tracking": null}
}

f = node["font"]
method = map_font_to_lux(f["family"], f["weight"], f["size"])
# → "LuxUIStyle.lux_f14_m()"
```

字段说明（数据包已规范化）：
- `family`：标准全名（`PingFang SC`、`DIN Alternate`、`HYYaKuHei` 等），不含下划线
- `weight`：`Regular` / `Medium` / `Semibold` / `Bold`（已统一，不会再出现 `400` / `500`）
- `size`：整数 pt
- `tracking`：可选字间距

完整示例：

```swift
// design.json[1:291].font = {family:"PingFang SC", weight:"Medium", size:14}
// 查询: PingFang SC,Medium,14 → lux_f14_m
titleLabel.font = LuxUIStyle.lux_f14_m()  // ✅

// design.json[1:293].font = {family:"HYYaKuHei", weight:"85J", size:14}
// 查询: 不在 LuxUIStyle 中
titleLabel.font = UIFont(name: "HYYaKuHei-85J", size: 14)
    ?? LuxUIStyle.lux_f14_m()  // ✅ 兜底
```

---

## ⚠️ 重要规则

### 禁止项

- ❌ **禁止使用 `withAlphaComponent()`**：
  ```swift
  // ❌ 错误：运行时计算透明度
  label.textColor = LuxUIStyle.lux_c12().withAlphaComponent(0.9)
  
  // ✅ 正确：直接使用预定义方法
  label.textColor = LuxUIStyle.lux_c12_90()
  ```

- ❌ 不要用 `UIColor.white.withAlphaComponent(...)`
- ❌ 不要用 `UIColor(red:green:blue:alpha:)`（除非渐变等特殊场景）
- ❌ 不要用 `UIFont.systemFont(ofSize:weight:)` 表达 PingFang
- ❌ 不要硬编码颜色/字体映射表

### 必须项

- ✅ **颜色查询流程**：
  1. 查询 `lux_color_map.json`
  2. 若存在对应方法 → 直接使用（如 `lux_c12_90()`）
  3. 若不存在 → 使用 `luxColor(withHexString:alpha:)`

- ✅ 字体查询必须使用 `lux_font_map.json`
- ✅ 数据包已合并 opacity 到 alpha，直接拿 `fills[].color` 查表即可
- ✅ 无对应方法时，用 `luxColor(withHexString:alpha:)` 或 `UIFont(name:) ?? 兜底`

---

## 📦 Swift 代码规范

### 依赖导入

```swift
import UIKit
import Lux
```

### 颜色使用

```swift
// 优先：LuxUIStyle 语义色
view.backgroundColor = LuxUIStyle.lux_c12()  // 白色
label.textColor = LuxUIStyle.lux_c2()  // 深灰

// 无对应语义色：luxColor
view.backgroundColor = UIColor.luxColor(withHexString: "#FFFFFF", alpha: 0.35)

// CGColor 属性：需 ?.cgColor
layer.borderColor = UIColor.luxColor(withHexString: "#FFFFFF", alpha: 0.15)?.cgColor
```

### 字体使用

```swift
// 优先：LuxUIStyle 规范字体
label.font = LuxUIStyle.lux_f14()  // PingFang SC Regular 14pt
label.font = LuxUIStyle.lux_f16_m()  // PingFang SC Medium 16pt
label.font = LuxUIStyle.dinAlternate(withSize: 16)  // DIN Alternate

// 非 LuxUIStyle 字体：兜底
label.font = UIFont(name: "HYYaKuHei-85J", size: 14) 
    ?? LuxUIStyle.lux_f14_m()  // 按字重相近选择兜底字体
```

---

## 📖 完整映射表

⚠️ **不要在代码中硬编码！**

完整映射表数据存储在 JSON 文件中：
- **颜色**：`.cursor/skills/figma-ios-lux-uistyle-mapping/lux_color_map.json`（168 个方法）
- **字体**：`.cursor/skills/figma-ios-lux-uistyle-mapping/lux_font_map.json`（48 个方法）

### 查看完整映射

```bash
# 查看所有颜色方法
cat .cursor/skills/figma-ios-lux-uistyle-mapping/lux_color_map.json | jq '.forward_map | keys'

# 查看所有字体方法
cat .cursor/skills/figma-ios-lux-uistyle-mapping/lux_font_map.json | jq '.forward_map | keys'

# 查询特定颜色
cat .cursor/skills/figma-ios-lux-uistyle-mapping/lux_color_map.json | jq '.reverse_map["255,255,255,0.9"]'
# → "lux_c12_90"

# 查询特定字体
cat .cursor/skills/figma-ios-lux-uistyle-mapping/lux_font_map.json | jq '.reverse_map["PingFang SC,Medium,14"]'
# → "lux_f14_m"
```

---

## 相关

- **总入口**（推荐流程、Skill 索引）：[figma-ios-playbook](../figma-ios-playbook/SKILL.md)
- **数据源**：`LuxUIStyle.m` / `LuxUIStyle.h`（`通用iOS控件/YPPLux/Pods/Classes/LuxUIStyle/`）

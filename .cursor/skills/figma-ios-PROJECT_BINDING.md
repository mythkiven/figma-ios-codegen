# figma-ios-PROJECT_BINDING

> **权威配置已迁到 JSON**：`.cursor/bindings/host.json` + `color/font/iconfont_map.json`。  
> 本文是可读说明；**改宿主时改 bindings，不要只改本文后以为生效。**

跨项目接入：

```bash
cp .cursor/bindings/examples/lux/*.json .cursor/bindings/   # 或自建 map/host
```

详见 [bindings/README.md](../bindings/README.md)。

---

## 0. 类名前缀（class_prefix）

读 `host.json`：

- `class_prefix`（可为空）
- 空则用 `class_prefix_fallback`（vanilla 默认 `App`）

**消费优先级（4 级，第一条命中即生效）**：

1. 用户消息显式声明（如「前缀 App」）— 见 workflow 规则
2. CLI `--class-prefix`（若有外部 driver）
3. `host.json` 的 `class_prefix`（非空时）
4. `host.json` 的 `class_prefix_fallback`

所有新建顶层 `class` / `struct` / `protocol` 带此前缀。

**豁免**：`extension`；**引用** `host.bases` / map value 中的已有类型（不新建）；`private`/`fileprivate` 文件内辅助类型。不必再列公司类名白名单。

---

## 1. 基类

读 `host.json` → `bases`：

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

| 配置 | 路径 |
|------|------|
| 颜色 | `bindings/color_map.json` |
| 字体 | `bindings/font_map.json` |
| iconfont | `bindings/iconfont_map.json` |

命中 → 输出 map value；未命中 → fallback。  
Skill：[design-token-mapping](./figma-ios-design-token-mapping/SKILL.md)、[iconfont-mapping](./figma-ios-iconfont-mapping/SKILL.md)。

---

## 3. 导航 / 工具 API

读 `host.json`：

| 需求 | 字段 |
|------|------|
| 导航策略 | `navigation.strategy`：`system` \| `custom` |
| 自定义导航类 | `navigation.custom_nav_class` / `custom_nav_item_class` |
| 屏宽 | `utils.screen_width` |
| 状态栏+导航高 | `utils.status_bar_nav_height` |
| 状态栏高 | `utils.status_bar_height` |

生成时**原样使用这些表达式**，不要在 skill 里写死公司工具类名。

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
2. 改三张 `*_map.json`（或从 `examples/lux/` 复制）
3. `python3 -m src.cli --self-check-only`（preload-data）

数据包字段语义与项目无关，无需改。

---
name: figma-ios-comments-integration
description: >-
  Apply Figma comments that are pre-matched to nodes by figma-ios-preload-data.
  Read confidence + parsed tags from comments.json, override fills/iconfont/text accordingly.
  Use when generating code from Figma with designer comments.
---

# Figma 评论集成（消费数据包）

阶段 2 不再获取或匹配评论。`figma-ios-preload-data` 已经在阶段 1 完成了：
- 拉取所有评论
- 解析 message → tags（iconfont / icon_correction / color / color_correction / rotation / 自由文本）
- 命中节点（坐标 hit-test + 关键词 boost + iconfont 祖先重定向）
- 给出 confidence
- **iconfont 修正已被脚本主动应用**：评论里的 `parsed.iconfont_name` 在 `confidence>=medium` 时已直接覆盖 `nodes[best_node_id].iconfont.symbol`，并标 `source=comment` + `original_symbol`。阶段 2 直接读 `iconfont.symbol` 即可，**不需要再二次比对**。

## 数据来源

| 文件 | 字段 |
|---|---|
| `{data_dir}/comments.json` | `comments[comment_id]` |
| `{data_dir}/design.json` | `nodes[node_id].comments = [comment_id, ...]`（反向索引）|

## comments.json 字段速查

```json
{
  "comments": {
    "1693773932": {
      "id": "1693773932",
      "message": "这个是iconfont：icon_next_12",
      "user": "岩竹",
      "created_at": "2026-03-26T10:30:00Z",
      "resolved_at": null,
      "parsed": {
        "tags": ["iconfont", "icon_correction"],
        "iconfont_name": "icon_next_12",
        "color": null
      },
      "match": {
        "best_node_id": "I1:343;1:342;30:8689",
        "confidence": "high",
        "candidates": [
          {"node_id": "...", "score": 50.0, "reasons": ["bbox_hit","iconfont_keyword_boost"]},
          ...
        ]
      }
    }
  }
}
```

## 处置规则

| confidence | 处置 |
|---|---|
| `high` | **直接覆盖**节点信息（如 iconfont 名称、颜色、尺寸）|
| `medium` | 覆盖，并在生成代码注释中标注「评论建议（confidence=medium，作者=xxx）」|
| `low` | **不覆盖**，但在生成的 README "待人工确认" 列表中列出原文 |
| `unmatched`（无 best_node_id）| 同 low |

已 resolved 的评论（`resolved_at != null`）**忽略**。

## 覆盖规则（按 tag）

| tag | 覆盖目标字段 |
|---|---|
| `iconfont` / `icon_correction` | `node.iconfont.symbol = parsed.iconfont_name`（高于 Figma 原命名）|
| `color_change` | 覆盖 `node.fills[].color` 或 `node.text.color` |
| `size_change` | 覆盖 `node.font.size` 或 `node.frame.absolute.{w,h}`（按上下文判断）|
| 自由文本 | 不覆盖任何字段，仅作为生成代码的 `// 评论：xxx` 注释 |

## 生成代码示例

```swift
// Figma node: I1:343;1:342;30:8689
// 评论修正（high）：iconfont/icon_query_24 → icon_next_12（作者：岩竹，2026-03-26）
let backIcon = UILabel()
backIcon.font = MKIconFont.iconFont(withSize: 24)      // iconfont_map.font
backIcon.text = MKIconFont.shared().mk_icon_next_12    // iconfont_map.text
```

## 自检清单

- [ ] 已读 `comments.json`
- [ ] 对每条 `confidence>=medium` 的评论应用了覆盖
- [ ] 生成代码中标注了 confidence 与作者
- [ ] `low` / `unmatched` 已写入 README 待确认列表
- [ ] resolved 评论已跳过

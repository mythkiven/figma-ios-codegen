# 流水线步骤（与 `src/pipeline.py` 同步）

## 总览

1. `parse_url`（仅 `design` / `file`）
2. `file_meta` → `version_hash`；meta 失败 → 跳过缓存命中并清空目录重拉
3. 缓存命中且产物齐全 → 直接返回
4. **并行**拉取 tree / comments / variables
5. `flatten` → `tag_hints` → `build_index`
6. `match_all`（可选 `comment_safety`）→ iconfont 回写（要求 `is_safe`）
7. `download_assets` / `fetch_screenshot`
8. 写 `design.json` / `index.json` / `comments.json` / `audit.json` / `variables.json`
9. 最后写 `manifest.json` → LRU

## 评论匹配

1. `node_offset` → `absolute_point = anchor.absolute + offset`
2. bbox 命中（scope = raw_node_id 子树）
3. 关键词加权（iconfont / color / rotation）
4. 最近邻兜底（半径 80）
5. confidence：high / medium / low / unmatched

## 切图（iOS）

- 请求 scale 2 与 3 的 CDN URL，下载到 `.imageset`
- `Contents.json` **只列出实际存在的档位**
- 失败节点计入 `download_failed_count`，并写入 `manifest.summary.warnings`

## 截图

- scale 来自 `config.default_screenshot_scale`（example 默认 `1`；缺省配置回退亦为 `1`）

## 失败与警告

| 情况 | 行为 |
|------|------|
| URL 缺 node-id / board/make | `ValueError`，CLI exit 1 |
| meta 失败 | warning + 强制重建 |
| 401 | token 冷却 + 池内 failover |
| 403 | 立即失败（Variables 由 fetcher 吞掉并跳过） |
| 429 | `Retry-After` 冷却（可解析时） |
| Variables 403/404 | 跳过，包内无 variables |
| 切图/截图下载失败 | warning，不中断整包 |
| `/v1/images/` 未配 path_mappings | 直连官方（默认）；与 `/v1/files/` 代理互不绑定 |

细节字段见 [DATA_PACKAGE_SCHEMA.md](./DATA_PACKAGE_SCHEMA.md)。

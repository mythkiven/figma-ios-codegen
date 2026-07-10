# MCP 接口定义

> 本项目对外暴露的 MCP 工具。各端 Cursor 项目通过这些工具调用本服务。

## 设计原则

1. **不返回大 payload**：数据包写盘 + 返回路径，避免 stdio 阻塞
2. **支持按需查询**：阶段 2 通常只需要部分节点，不必加载完整 design.json
3. **幂等**：同一个 URL 多次调用 = 1 次 API + N 次缓存读
4. **状态清晰**：每次调用返回 `data_dir` + `summary` + `warnings`

## 工具列表

### 1. `fetch_figma_design` ⭐ 主入口

将 Figma URL 转换成数据包，返回缓存路径。

**输入**：
```jsonc
{
  "url": "https://www.figma.com/design/V6D6Uaw6H7zVNxTRcc1As9/Untitled?node-id=1-280",
  "platforms": ["ios"],            // 可选，需切图的端：ios/android/harmony/kuikly
  "force_refresh": false,          // 强制重新拉取，跳过缓存
  "with_screenshot": true,         // 是否生成设计稿截图
  "with_assets": true              // 是否下载切图（false = 仅生成 JSON）
}
```

**输出**：
```jsonc
{
  "data_dir": "/Users/.../cache/V6D6Uaw6H7zVNxTRcc1As9/1-280/a3f2b1c4/",
  "from_cache": false,             // true = 命中缓存
  "elapsed_ms": 4823,
  "manifest": {
    "schema_version": "1.0.0",
    "source": {...},
    "summary": {
      "total_nodes": 175,
      "node_type_counts": {...},
      "asset_count": 12,
      "iconfont_count": 8,
      "comment_count": 4,
      "has_dark_mode": false,
      "warnings": []
    },
    "files": {...}
  }
}
```

**错误**：
| 错误 | code | 说明 |
|---|---|---|
| `INVALID_URL` | 4001 | URL 无法解析 |
| `MISSING_TOKEN` | 4002 | FIGMA_TOKEN 未配置 |
| `FILE_NOT_FOUND` | 4003 | Figma 文件不存在或无权访问 |
| `NODE_NOT_FOUND` | 4004 | 指定 nodeId 在文件中不存在 |
| `RATE_LIMIT` | 4291 | Figma API 限流 |
| `INTERNAL` | 5000 | 内部错误（建议查看日志） |

---

### 2. `query_figma_node` 按需查询

读取数据包中的指定节点信息。**避免大模型一次性吃掉整个 design.json**。

**输入**：
```jsonc
{
  "data_dir": "/Users/.../cache/.../a3f2b1c4/",
  "node_ids": ["1:291", "1:292"],
  "depth": "self",                 // self / with_children / subtree
  "include_comments": true,        // 一并返回挂在这些节点上的评论
  "include_assets_meta": false     // 一并返回切图元数据（不返回二进制）
}
```

**输出**：
```jsonc
{
  "nodes": {
    "1:291": { /* Node Object */ },
    "1:292": { /* Node Object */ }
  },
  "comments": {
    "1693773932": { /* Comment Object */ }
  },
  "assets_meta": {}
}
```

---

### 3. `query_figma_subtree` 子树查询

获取某个根节点的完整子树（用于构建一个组件/页面的代码）。

**输入**：
```jsonc
{
  "data_dir": "/Users/.../cache/.../a3f2b1c4/",
  "root_node_id": "1:288",         // 子树根
  "max_depth": null,               // null = 不限
  "include_wrappers": true,        // false = 跳过 _role.is_single_child_wrapper
  "include_comments": true
}
```

**输出**：
```jsonc
{
  "root": "1:288",
  "nodes": {
    "1:288": {...},
    "1:290": {...},
    "1:291": {...}
  },
  "comments": {...},
  "stats": {
    "node_count": 8,
    "max_depth": 3
  }
}
```

---

### 4. `list_figma_assets` 列出切图

返回某个端的切图清单 + 节点关联。

**输入**：
```jsonc
{
  "data_dir": "/Users/.../cache/.../a3f2b1c4/",
  "platform": "ios"                // ios/android/harmony/kuikly/_common
}
```

**输出**：
```jsonc
{
  "platform": "ios",
  "assets_dir": "/Users/.../assets/ios/",
  "assets": {
    "29-107": {
      "node_id": "29:107",
      "asset_name": "img_231f7_background",
      "files": [
        {"scale": 2.0, "path": "img_231f7_background.imageset/...@2x.png"},
        {"scale": 3.0, "path": "img_231f7_background.imageset/...@3x.png"}
      ]
    }
  }
}
```

---

### 5. `get_figma_screenshot` 获取设计稿截图

返回截图路径（不返回二进制）。

**输入**：
```jsonc
{
  "data_dir": "/Users/.../cache/.../a3f2b1c4/",
  "node_id": null                  // null = 整页；指定 = 该节点单独截图（可能触发新 API 调用）
}
```

**输出**：
```jsonc
{
  "path": "/Users/.../screenshot.png",
  "size": {"w": 750, "h": 1624}
}
```

---

### 6. `invalidate_cache` 失效缓存

主动清理某个文件的缓存（设计师改了图，但你想立刻拿到最新）。

**输入**：
```jsonc
{
  "file_key": "V6D6Uaw6H7zVNxTRcc1As9",
  "node_id": null                  // null = 清该 fileKey 所有 nodeId
}
```

**输出**：
```jsonc
{
  "removed_dirs": ["..."],
  "freed_bytes": 1234567
}
```

## 阶段 2 典型调用流程

```python
# 1. 入口：拿数据包
result = fetch_figma_design(url=user_url, platforms=["ios"])
data_dir = result["data_dir"]
manifest = result["manifest"]

# 2. 校验 schema 版本
assert manifest["schema_version"].startswith("1."), "schema 不兼容"

# 3. 看摘要做决策
if manifest["summary"]["has_dark_mode"]:
    add_warning("Figma 检测到 Dark Mode，本次仅生成 Default Mode")

# 4. 按需查询节点（避免大上下文）
subtree = query_figma_subtree(data_dir, root_node_id="1:288")

# 5. 拿切图清单
assets = list_figma_assets(data_dir, platform="ios")

# 6. 阶段 2 各端 skill 开始生成代码 ...
```

## 部署形态

### 本地 stdio MCP（开发）
```bash
cd figma-ios-preload-data/
python -m src.mcp_server
```

### 团队共享 HTTP MCP（生产）
```bash
docker run -d \
  -e FIGMA_TOKEN=xxx \
  -v ./cache:/app/cache \
  -p 8080:8080 \
  figma-ios-preload-data:latest
```

### Cursor 配置
```jsonc
// .cursor/mcp.json
{
  "mcpServers": {
    "figma-data": {
      "command": "python",
      "args": ["-m", "src.mcp_server"],
      "cwd": "/path/to/figma-ios-preload-data",
      "env": {
        "FIGMA_TOKEN": "${FIGMA_TOKEN}"
      }
    }
  }
}
```

# MCP 接口（契约 only）

> **本开源包不附带可运行 MCP server。**  
> 默认入口：`python3 -m src.cli "<figma_url>" --platforms ios`。  
> 下文定义可选外部 MCP 若自建时应实现的工具形状，便于与本地 CLI 产物对齐。

## 工具：`fetch_figma_design`

### 入参

```json
{
  "url": "https://www.figma.com/design/<fileKey>/...?node-id=1-280",
  "platforms": ["ios"],
  "with_screenshot": true,
  "with_assets": true,
  "force_refresh": false
}
```

### 出参（与 CLI 一致）

```json
{
  "data_dir": "/abs/path/to/cache/...",
  "from_cache": false,
  "elapsed_ms": 1234,
  "manifest": { "...": "同 manifest.json" },
  "warnings": []
}
```

`data_dir` 内文件布局见 [DATA_PACKAGE_SCHEMA.md](./DATA_PACKAGE_SCHEMA.md)。

## 实现提示（给自建者）

- 内部直接调用 `src.pipeline.build_data_package(...)` 即可，无需再封装一套 fetch。
- 传输大 payload 时返回路径，不要把整个 `design.json` 塞进 stdio。
- 本仓库 **没有** `python -m src.mcp_server`，也没有 Docker 镜像定义。

## 与 MODE=local 的关系

Agent workflow（`figma-ios-codegen-workflow.mdc`）优先本地 CLI；仅当工作区无 preload 目录且已注册本工具时才走 MCP。

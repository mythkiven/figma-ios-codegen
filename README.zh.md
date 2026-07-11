# figma-ios-codegen

把 **Figma 设计稿变成基础 iOS UIKit（Swift）**：阶段 1 Python 预解析数据包，阶段 2 Agent skills（Cursor / Claude / Codex）生成代码。

> 本仓库**不是** MCP server。默认是本地 CLI + Agent 规则。可选 MCP 见 `.cursor/figma-ios-preload-data/docs/MCP_INTERFACE.md`。

英文说明见 [README.md](./README.md)。许可证：[MIT](./LICENSE)

## 快速开始

```bash
cp .cursor/figma-ios-preload-data/config.example.json \
   .cursor/figma-ios-preload-data/config.json
# 填写 figma_tokens

cd .cursor/figma-ios-preload-data
python3 -m src.cli "https://www.figma.com/design/<fileKey>/...?node-id=1-280" \
    --platforms ios
```

流程见 **`AGENTS.md`**。宿主定制见 [`.cursor/bindings/`](.cursor/bindings/README.md)（默认 MK 示例）。

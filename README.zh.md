# figma-ios-codegen

[English](./README.md) · [中文](./README.zh.md)

**Figma → iOS UIKit（Swift）代码生成**：确定性数据包 + Agent skills（Cursor / Claude Code / Codex）。

从 Figma 链接生成**基础 UI**（布局、样式、mock），避免把整份 REST JSON 塞进模型上下文。

> **不是 MCP server。** 默认：本地 Python CLI + Agent 规则。可选 MCP 仅有接口文档，不附带可运行服务。

许可证：[MIT](./LICENSE)

## 为什么用它？

| 痛点 | 常见做法 | 本仓库 |
|------|----------|--------|
| Figma 原始 JSON 撑爆上下文 | 直接丢进对话 | 阶段 1 → 精简 `design.json` + `audit.json` |
| 模型臆造色值 / icon API | 硬编码「设计系统」 | `.cursor/bindings/*_map.json` |
| 页面只做了一半 | 「先主体后细节」 | `AGENTS.md` 全量节点门禁 |
| 只适配一个 IDE | 仅 Cursor rules | `AGENTS.md` + `CLAUDE.md` 多客户端 |

## 快速开始

```bash
git clone git@github.com:mythkiven/figma-ios-codegen.git
cd figma-ios-codegen

cp .cursor/figma-ios-preload-data/config.example.json \
   .cursor/figma-ios-preload-data/config.json
# 填写 figma_tokens

cd .cursor/figma-ios-preload-data
python3 -m src.cli "https://www.figma.com/design/<fileKey>/...?node-id=1-280" \
    --platforms ios
```

然后在 Cursor / Claude / Codex 中按 **`AGENTS.md`** 生成 UI。

### 发给 Agent 的一句话

```
Read https://github.com/mythkiven/figma-ios-codegen/blob/main/AGENTS.md
and follow the Figma → iOS UIKit workflow (data package first, then skills).
```

宿主定制见 [`.cursor/bindings/`](.cursor/bindings/README.md)。安全与贡献见 [SECURITY.md](./SECURITY.md)、[CONTRIBUTING.md](./CONTRIBUTING.md)。

# FAQ

[English](./faq.md) · [中文](./faq.zh.md) · [Docs home](./README.md)

### How do I convert Figma to iOS Swift UIKit code?

Run the Phase 1 CLI on a frame URL with `?node-id=`, then let an agent follow [`AGENTS.md`](../AGENTS.md) / the workflow rule to emit Swift from the package. Step-by-step: [Getting started](./getting-started.md).

### Does this replace Locofy / Anima / Figma Dev Mode?

No. Those are productized exporters. This is an **open Agent-skill + preload pipeline**: you control bindings, coverage rules, and host base classes.

### Cursor-only? How do Claude / Codex use this?

Not Cursor-only. `.cursor/` is a shared path name. Phase 1 is the CLI; Phase 2 reads `AGENTS.md` + the playbook. Claude Code / Codex need an **explicit** Read of the workflow mdc and skills. See [Using with agents](./using-with-agents.md).

### Is this an MCP server?

No. Local CLI by default. An optional MCP-shaped contract is documented in [mcp-interface.md](./mcp-interface.md); **no runnable MCP server is shipped**.

### SwiftUI?

Not yet. Current skills target **UIKit**.

### Where do I put my design-system APIs?

In [`.cursor/bindings/`](../.cursor/bindings/README.md) (`color_map.json`, `font_map.json`, `iconfont_map.json`, `host.json`). Miss → UIKit fallback. Do not hard-code host APIs inside skills.

### Why is codegen bad on this file?

Often the Figma file isn’t machine-readable enough. See [Design conventions](./design-conventions.md), then re-run Phase 1 with `--force-refresh`.

### Can I avoid hammering the Figma API?

Yes: finished-package cache + optional `path_mappings` proxy. See [Architecture](./architecture.md) and the [preload README](../.cursor/figma-ios-preload-data/README.md).

### Who should read PROJECT_MAINTAINER_GUIDE?

Humans maintaining the skill tree — **not** codegen Agents. See the banner at the top of that file.

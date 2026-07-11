# Getting started

[English](./getting-started.md) · [中文](./getting-started.zh.md) · [Docs home](./README.md)

## Requirements

- System `python3` (no mandatory pip deps for Phase 1)
- A [Figma Personal Access Token](https://www.figma.com/developers/api#access-tokens)
- An iOS **12+ UIKit** host project (skills target UIKit, not SwiftUI)
- Cursor / Claude Code / Codex (or any agent that reads `AGENTS.md`)

## 1. Clone and configure

```bash
git clone git@github.com:mythkiven/figma-ios-codegen.git
cd figma-ios-codegen

cp .cursor/figma-ios-preload-data/config.example.json \
   .cursor/figma-ios-preload-data/config.json
# Edit config.json → set figma_tokens (never commit this file)

# Optional self-hosted API buffer (429 mitigation):
# cp .cursor/figma-ios-preload-data/proxy_config.example.json \
#    .cursor/figma-ios-preload-data/proxy_config.json
```

Integrity check:

```bash
cd .cursor/figma-ios-preload-data
python3 -m src.cli --self-check-only
```

## 2. Phase 1 — build the data package

Share a Figma **frame** link that includes `?node-id=` (select the frame, then Share → Copy link).

```bash
python3 -m src.cli "https://www.figma.com/design/<fileKey>/...?node-id=1-280" \
    --platforms ios
```

The CLI prints `data_dir`. That directory is the **only** input for Phase 2.

Useful flags: `--force-refresh`, `--no-assets`, `--no-screenshot`. Details: [preload README](../.cursor/figma-ios-preload-data/README.md).

## 3. Phase 2 — generate baseline UI with an Agent

1. Point bindings at your host (or keep the MK example): [`.cursor/bindings/`](../.cursor/bindings/README.md)
2. Open this repo in your agent IDE (**Cursor / Claude Code / Codex** — not Cursor-only; see [Using with agents](./using-with-agents.md))
3. Paste:

```
Read AGENTS.md and follow the Figma → iOS UIKit workflow
(data package first, then .cursor/skills/figma-ios-playbook).

Figma: https://www.figma.com/design/<fileKey>/...?node-id=<id>
```

**Claude Code / Codex:** they do not auto-load Cursor `.mdc` the same way — also ask them to Read `.cursor/rules/figma-ios-codegen-workflow.mdc` and the playbook. Details: [Using with agents](./using-with-agents.md).

The agent must follow `AGENTS.md` + playbook; it must **not** call Figma REST again in Phase 2.

## 4. What “done” means (Phase 2)

- Baseline UI: layout, styles, mocks, interaction stubs
- Full node coverage (see commercial-delivery / workflow gates)
- Business / API work marked `// TODO(阶段3):` — **out of scope** here

Next: [Architecture overview](./architecture.md) · [Design conventions](./design-conventions.md) · [FAQ](./faq.md)

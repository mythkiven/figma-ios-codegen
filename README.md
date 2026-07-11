# figma-ios-codegen

[English](./README.md) · [中文](./README.zh.md) · [**Docs**](./docs/README.md)

**Figma → iOS UIKit (Swift) codegen** with a deterministic data package and Agent skills for Cursor / Claude Code / Codex.

Generate **baseline UI** (layout, styles, mocks) from a Figma URL—without pasting raw Figma JSON into the LLM context.

> **Not an MCP server.** Default path: local Python CLI + Agent rules/skills. Optional MCP is documented, not shipped.

License: [MIT](./LICENSE)

## Core advantages

1. **Enterprise-ready Figma → code** — Design conventions, full-screen coverage gates, host bindings, comment safety, and optional API buffering—built for team rollout, not one-off demos.
2. **Preflight data cleaning** — Phase 1 normalizes nodes before any LLM runs.
3. **Optional self-hosted buffer** — `path_mappings` in front of Figma REST.
4. **Finished-package cache** — Reuse `cache/…` for the same version (build lock).
5. **Host bindings, not invented tokens** — `.cursor/bindings/*_map.json`.
6. **Full-screen coverage gate** — Whole frame, not “hero first.”
7. **Comment-aware corrections** — Designer comments can fix icon symbols.
8. **Agent-native, IDE-agnostic** — One `AGENTS.md` for Cursor / Claude / Codex.

## Documentation

All public docs live under [`docs/`](./docs/README.md). Direct links:

### Product

| Doc | Description |
|-----|-------------|
| [Docs home](./docs/README.md) | Full index |
| [Getting started](./docs/getting-started.md) | Install, Phase 1 CLI, Agent one-liner |
| [Architecture](./docs/architecture.md) | Phases, cache, boundaries |
| [Design conventions](./docs/design-conventions.md) | Figma handoff rules with design |
| [FAQ](./docs/faq.md) | MCP, Locofy, SwiftUI, bindings |

### Phase 1 (preload)

| Doc | Description |
|-----|-------------|
| [Preload architecture](./docs/preload-architecture.md) | CLI modules, cache, proxy, token pool |
| [Pipeline](./docs/preload-pipeline.md) | Fetch steps and failure handling |
| [Data package schema](./docs/data-package-schema.md) | `design.json` field contract |
| [MCP contract](./docs/mcp-interface.md) | Optional interface shape (not shipped) |
| [CLI README](./.cursor/figma-ios-preload-data/README.md) | Command-line usage |

### Phase 2 / engineering

| Doc | Description |
|-----|-------------|
| [`AGENTS.md`](./AGENTS.md) | Agent iron rules |
| [Workflow rule](./.cursor/rules/figma-ios-codegen-workflow.mdc) | Cursor details |
| [Playbook](./.cursor/skills/figma-ios-playbook/SKILL.md) | Skill entry |
| [Bindings](./.cursor/bindings/README.md) | Host token maps |
| [CONTRIBUTING](./CONTRIBUTING.md) / [SECURITY](./SECURITY.md) | Contribute & security |

Chinese index: [`docs/README.zh.md`](./docs/README.zh.md).

## Why this?

| Problem | Typical approach | With this repo |
|---------|------------------|----------------|
| Figma REST blows up context | Dump raw JSON | Phase 1 → `design.json` + `audit.json` |
| Rate limits | Hit Figma every time | Package cache + optional proxy |
| Invented tokens | Hardcoded design system | `.cursor/bindings/*_map.json` |
| Half-screen delivery | Incremental UI | Full node coverage gate |
| One IDE only | Cursor-only rules | `AGENTS.md` + `CLAUDE.md` |

## Quick start

```bash
git clone git@github.com:mythkiven/figma-ios-codegen.git
cd figma-ios-codegen

cp .cursor/figma-ios-preload-data/config.example.json \
   .cursor/figma-ios-preload-data/config.json
# set figma_tokens

cd .cursor/figma-ios-preload-data
python3 -m src.cli "https://www.figma.com/design/<fileKey>/...?node-id=1-280" \
    --platforms ios
```

Then paste to your agent:

```
Read https://github.com/mythkiven/figma-ios-codegen/blob/main/AGENTS.md
and follow the Figma → iOS UIKit workflow (data package first, then skills).
```

Full walkthrough: [Getting started](./docs/getting-started.md).

**Requires:** `python3`, Figma PAT, iOS 12+ UIKit host.

## For teams

Design handoff rules → **[Design conventions](./docs/design-conventions.md)**  
Host tokens → [`.cursor/bindings/`](./.cursor/bindings/README.md)

## Layout

```
docs/                        # Public documentation (canonical)
.cursor/
├── skills/
├── rules/
├── bindings/
├── figma-ios-preload-data/  # Phase-1 CLI (stub pointer under docs/)
└── config/
```

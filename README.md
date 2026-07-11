# figma-ios-codegen

[English](./README.md) · [中文](./README.zh.md) · [**Docs**](./docs/README.md)

**Figma → iOS UIKit (Swift) codegen** with a deterministic data package and Agent skills for Cursor / Claude Code / Codex.

Generate **baseline UI** (layout, styles, mocks) from a Figma URL—without pasting raw Figma JSON into the LLM context.

> **Not an MCP server.** Default path: local Python CLI + Agent rules/skills. Optional MCP is documented, not shipped.

License: [MIT](./LICENSE)

## Documentation

Unified public docs live under [`docs/`](./docs/README.md):

| Doc | For |
|-----|-----|
| [Getting started](./docs/getting-started.md) | Install, Phase 1 CLI, Agent one-liner |
| [Architecture](./docs/architecture.md) | Phases, cache, boundaries |
| [Design conventions](./docs/design-conventions.md) | Figma handoff rules with design |
| [FAQ](./docs/faq.md) | MCP, Locofy, SwiftUI, bindings |

Chinese: [`docs/README.zh.md`](./docs/README.zh.md).

## Core advantages

1. **Preflight data cleaning** — Phase 1 normalizes nodes, roles, layout hints, iconfont, comments, and `audit.json` *before* any LLM runs.
2. **Optional self-hosted buffer** — `path_mappings` can front Figma REST so teams don’t hammer the official API.
3. **Finished-package cache** — Same `fileKey + nodeId + version` reuses `cache/…` (with per-node build lock).
4. **Host bindings, not invented tokens** — `.cursor/bindings/*_map.json`; miss → UIKit fallback.
5. **Full-screen coverage gate** — Whole frame, not “hero first.”
6. **Comment-aware corrections** — Designer comments can fix icon symbols (with safety filters).
7. **Agent-native, IDE-agnostic** — One `AGENTS.md` for Cursor / Claude Code / Codex.

## Why this?

| Problem | Typical approach | With this repo |
|---------|------------------|----------------|
| Figma REST blows up agent context | Dump raw JSON into chat | Phase 1 → `design.json` + `audit.json` |
| Rate limits / repeated fetches | Hit Figma every attempt | Package cache + optional path proxy |
| LLM invents colors / icon APIs | Hardcoded design-system guesses | `.cursor/bindings/*_map.json` |
| Half the screen is “done later” | Incremental UI | Full node coverage gate |
| Works only in one IDE | Cursor-only rules | `AGENTS.md` + `CLAUDE.md` |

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

Then open this repo in your agent and paste:

```
Read https://github.com/mythkiven/figma-ios-codegen/blob/main/AGENTS.md
and follow the Figma → iOS UIKit workflow (data package first, then skills).
```

Full walkthrough: [Getting started](./docs/getting-started.md).

**Requires:** `python3`, Figma PAT, iOS 12+ UIKit host.

## For teams

Agree on Figma authoring with design (hierarchy, naming, components, export rules):  
→ **[Design conventions](./docs/design-conventions.md)**

Host tokens / base classes: [`.cursor/bindings/`](./.cursor/bindings/README.md).

## Layout

```
docs/                        # Public documentation hub
.cursor/
├── skills/                  # Phase-2 Agent skills
├── rules/                   # Cursor workflow (↔ AGENTS.md)
├── bindings/                # Host tokens
├── figma-ios-preload-data/  # Phase-1 CLI + package docs
└── config/
```

## Security & contributing

- Keep `config.json` / `proxy_config.json` gitignored; never commit real tokens. See [SECURITY.md](./SECURITY.md).
- [CONTRIBUTING.md](./CONTRIBUTING.md) · [Docs home](./docs/README.md)

---

⭐ Star if you ship Figma → iOS often—issues and binding examples help keep the pipeline honest.

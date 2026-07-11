# figma-ios-codegen

[English](./README.md) · [中文](./README.zh.md) · [Docs](./docs/README.md)

**Enterprise Figma → iOS UIKit (Swift) codegen**: clean the data first, then let the Agent write UI—without dumping raw Figma JSON into the model context.

Works with Cursor / Claude Code / Codex · Delivers runnable baseline UI (layout / styles / mocks) · [MIT](./LICENSE)

![Figma link → Agent skills → UIKit](./docs/pic/workflow.png)

> Not an MCP server, and not a Locofy-style commercial exporter. Default path: local Python CLI + open Agent skills.

## Core advantages

1. **Enterprise-ready** — Design conventions, full-screen coverage gates, host bindings, comment safety, optional API buffering—for team rollout, not one-off demos  
2. **Preflight cleaning** — Phase 1 emits `design.json` + `audit.json` before any LLM runs  
3. **Self-hosted buffer** — `path_mappings` in front of Figma REST to cut 429s  
4. **Package cache** — Reuse `cache/…` for the same `fileKey + nodeId + version` (build lock)  
5. **Host bindings** — Color / font / iconfont maps; miss → UIKit (no invented tokens)  
6. **Full-screen gate** — Whole frame, not “hero first, rest later”  
7. **Comment corrections** — Designer comments can rewrite icons (with safety filters)  
8. **One rule set, many IDEs** — A single `AGENTS.md` for Cursor / Claude / Codex  

## Why this?

| Problem | Typical approach | With this repo |
|---------|------------------|----------------|
| Figma JSON blows up context | Dump into chat | Phase 1 → compact package |
| Rate limits / 429 | Hit Figma every time | Package cache + optional proxy |
| Invented colors / icon APIs | Hardcoded “design system” | `.cursor/bindings/*_map.json` |
| Half-screen delivery | “Hero first” | Full node coverage gate |
| One IDE only | Cursor-only rules | `AGENTS.md` + `CLAUDE.md` |

## 60-second start

```bash
git clone git@github.com:mythkiven/figma-ios-codegen.git
cd figma-ios-codegen

cp .cursor/figma-ios-preload-data/config.example.json \
   .cursor/figma-ios-preload-data/config.json   # set figma_tokens; never commit

cd .cursor/figma-ios-preload-data
python3 -m src.cli "https://www.figma.com/design/<fileKey>/...?node-id=1-280" \
    --platforms ios
```

Paste to your agent:

```
Read AGENTS.md and follow the Figma → iOS UIKit workflow
(data package first, then .cursor/skills/figma-ios-playbook).
```

Requires: `python3` · Figma PAT · iOS 12+ UIKit host  
Full walkthrough → [Getting started](./docs/getting-started.md) · [Cursor / Claude / Codex](./docs/using-with-agents.md)

## For teams

| Need | Doc |
|------|-----|
| Align Figma authoring with design | [Design conventions](./docs/design-conventions.md) |
| Plug in your design system / base VC | [Bindings](./.cursor/bindings/README.md) |
| See phase boundaries | [Architecture](./docs/architecture.md) |

## Documentation

Everything public lives under [`docs/`](./docs/README.md):

[Getting started](./docs/getting-started.md) · [Using with agents](./docs/using-with-agents.md) · [Architecture](./docs/architecture.md) · [Design conventions](./docs/design-conventions.md) · [FAQ](./docs/faq.md) · [Schema](./docs/data-package-schema.md) · [Preload architecture](./docs/preload-architecture.md) · [Pipeline](./docs/preload-pipeline.md) · [MCP contract](./docs/mcp-interface.md) · [CLI](./.cursor/figma-ios-preload-data/README.md) · [`AGENTS.md`](./AGENTS.md) · [Playbook](./.cursor/skills/figma-ios-playbook/SKILL.md) · [Changelog](./CHANGELOG.md)

中文文档 → [`docs/README.zh.md`](./docs/README.zh.md)

## Layout

```
docs/                        # Public docs (canonical)
docs/pic/                    # Images (README / social / launch)
.cursor/skills/              # Phase-2 Agent skills
.cursor/bindings/            # Host tokens
.cursor/figma-ios-preload-data/  # Phase-1 CLI
AGENTS.md                    # Cross-IDE Agent entry
```

---

⭐ Star if you ship **Figma → iOS** in a team—issues and binding examples keep the pipeline honest.

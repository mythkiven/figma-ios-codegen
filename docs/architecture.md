# Architecture overview

[English](./architecture.md) · [中文](./architecture.zh.md) · [Docs home](./README.md)

## Three phases

```
Figma URL
    │
    ▼
┌─────────────────────────────────────────┐
│ Phase 1 — figma-ios-preload-data (CLI) │
│ Deterministic package · no LLM          │
│ design.json / audit / assets / …        │
└─────────────────────────────────────────┘
    │
    ▼
┌─────────────────────────────────────────┐
│ Phase 2 — Agent skills + bindings       │
│ Baseline Swift UIKit UI · mocks         │
│ TODO(阶段3) for business / API          │
└─────────────────────────────────────────┘
    │
    ▼
Phase 3 — PRD + real APIs (out of this repo)
```

| Phase | Who runs it | Output | LLM? |
|-------|-------------|--------|------|
| **1** | Local Python CLI | Cached data package under `cache/…` | No |
| **2** | Cursor / Claude / Codex | Baseline UIKit Swift | Yes (skills) |
| **3** | Your team / another session | Production wiring | Out of scope |

Default codegen target: **Swift + UIKit**. Not SwiftUI. Not a shipped MCP server.

## What Phase 1 stores (facts only)

- Normalized nodes: geometry, fills, fonts, `vector_geometry`, `_role`, `_layout_hint`
- Comments matched to nodes (iconfont corrections may rewrite `symbol`)
- `audit.json` high-risk checklist for Phase 2
- iOS imagesets under `assets/ios/` when `--platforms ios`
- **No** host API names (`MKUIStyle`, etc.) — those stay in `.cursor/bindings/`

Authoritative field contract: [DATA_PACKAGE_SCHEMA.md](../.cursor/figma-ios-preload-data/docs/DATA_PACKAGE_SCHEMA.md).  
Module / cache / proxy details: [ARCHITECTURE.md](../.cursor/figma-ios-preload-data/docs/ARCHITECTURE.md).

## What Phase 2 consumes

1. `{data_dir}/` package only (+ bindings JSON)
2. Skill tree routed by [`AGENTS.md`](../AGENTS.md) → playbook / workflow rule
3. Coverage gates: full node map, audit reconciliation, no “half screen”

## Caching & rate limits

| Layer | Role |
|-------|------|
| Finished package `cache/{file}/{node}/{hash}/` | Skip rebuild when version unchanged |
| Optional `path_mappings` proxy | Buffer `/v1/files/` (images opt-in) to avoid hammering Figma |
| Token pool | 429 / 401 failover inside the CLI |

## Boundaries

| In this repo | Not in this repo |
|--------------|------------------|
| Preload CLI + schema | Runnable MCP server |
| Agent skills for UIKit | Locofy / Anima replacement product |
| MK example bindings | Your private design-system source of truth (you maintain maps) |
| Phase 2 baseline UI | Phase 3 ViewModel / networking / analytics |

Next: [Getting started](./getting-started.md) · [Design conventions](./design-conventions.md)

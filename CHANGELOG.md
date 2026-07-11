# Changelog

All notable releases of **figma-ios-codegen** are documented here.

## [0.1.0] — 2026-07-11

First public open-source release.

### What's included

- **Phase 1** — `figma-ios-preload-data` CLI: Figma URL → deterministic data package (`design.json`, `audit.json`, comments, iOS assets, cache)
- **Phase 2** — Agent skills + `AGENTS.md` / workflow for **baseline Swift UIKit** UI
- **Docs** — `docs/` hub (getting started, architecture, design conventions, schema, FAQ)
- **Bindings** — configurable `.cursor/bindings/` (MK example; clear maps → UIKit fallback)
- **CI** — GitHub Actions: `--self-check-only` + `pytest`

### Requirements

- System `python3` + `pytest` (CI installs pytest; locally `pip install pytest` if needed)
- A **Figma Personal Access Token** in `config.json` (copy from `config.example.json`; never commit secrets)
- An **iOS 12+ UIKit** host project
- Cursor / Claude Code / Codex (or any agent that reads `AGENTS.md`)

### Boundaries (read before starring / adopting)

| In scope | Out of scope |
|----------|----------------|
| Baseline UI: layout, styles, mocks, interaction stubs | Phase 3: PRD, real APIs, ViewModel, analytics |
| Swift + **UIKit** | **SwiftUI** (not yet) |
| Local CLI + Agent skills | Shipped **MCP server** (contract only in `docs/mcp-interface.md`) |
| iOS asset packing | Android / Harmony / Kuikly packing = **placeholder** only |
| Example MK bindings | Your production design-system (you must edit maps) |

### Honest expectations

1. Clone → configure token → run Phase 1 → ask an Agent to follow `AGENTS.md`. This is **not** one-click production codegen.
2. Output quality tracks how machine-readable the Figma file is — see [design conventions](./docs/design-conventions.md).
3. Review generated Swift before shipping; rotate any token that may have leaked.

### Links

- [Getting started](./docs/getting-started.md) · [中文快速开始](./docs/getting-started.zh.md)
- [Architecture](./docs/architecture.md) · [Security](./SECURITY.md)

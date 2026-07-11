# figma-ios-codegen

[English](./README.md) · [中文](./README.zh.md)

**Figma → iOS UIKit (Swift) codegen** with a deterministic data package and Agent skills for Cursor / Claude Code / Codex.

Generate **baseline UI** (layout, styles, mocks) from a Figma URL—without pasting raw Figma JSON into the LLM context.

> **Not an MCP server.** Default path: local Python CLI + Agent rules/skills. Optional `fetch_figma_design` MCP is documented, not shipped.

License: [MIT](./LICENSE)

## Core advantages

1. **Preflight data cleaning** — Phase 1 normalizes nodes, roles, layout hints, iconfont, comments, and `audit.json` *before* any LLM runs. Agents read facts, not raw Figma REST blobs.
2. **Optional self-hosted buffer** — `path_mappings` can front `/v1/files/` (and optionally `/v1/images/`) with your own HTTP cache/proxy so teams don’t hammer the official Figma API on every regen.
3. **Finished-package cache** — Same `fileKey + nodeId + version` reuses `cache/…` on disk; `--force-refresh` only when you need a rebuild (with a per-node build lock).
4. **Host bindings, not invented tokens** — Colors / fonts / iconfont map through `.cursor/bindings/*_map.json`; miss → plain UIKit fallback.
5. **Full-screen coverage gate** — Workflow rules require the whole frame, not “hero first, rest later.”
6. **Comment-aware corrections** — Designer comments can fix icon symbols (with safety filters) and stay traceable in the package.
7. **Agent-native, IDE-agnostic** — One `AGENTS.md` / skill tree for Cursor, Claude Code, and Codex — not a closed MCP-only product.

## Why this?

| Problem | Typical approach | With this repo |
|---------|------------------|----------------|
| Figma REST payloads blow up agent context | Dump raw JSON into chat | Phase 1 → compact `design.json` + `audit.json` |
| Rate limits / repeated fetches | Hit Figma on every attempt | Package cache + optional path proxy |
| LLM invents colors / icon APIs | Hardcoded “design system” guesses | `.cursor/bindings/*_map.json` (hit → emit; miss → UIKit) |
| Half the screen is “done later” | Incremental / incomplete UI | Full node coverage gate in `AGENTS.md` + workflow rule |
| Works only in one IDE | Cursor-only rules | `AGENTS.md` + `CLAUDE.md` for Cursor / Claude / Codex |

## For teams: Figma conventions with design

Phase 2 quality tracks how “machine-readable” the file is. Align with design on:

### Structure & naming

1. **Hierarchy, not a flat dump** — Screen → section → row/card → control. Keep intermediate frames if they own layout/clipping; don’t put hundreds of siblings on one level.
2. **Semantic layer names** — Prefer `Header` / `PriceRow` / `SubmitButton` over `Frame 12` / `Group 3` / `Rectangle`. Agents and heuristics use names.
3. **Prefer a shared component library** — Ship Button / Selector / Stepper / Toggle / Tag as named **Components**; use **Instances** + **Variants** for states instead of duplicated free-floating layers.

### Exports, icons, comments

4. **Export only leaf decoration** — OK for illustrations/backgrounds. **Never** export a group that still contains `TEXT`, business Instances, or iconfont (that freezes copy and kills states — see `export_asset_with_semantic_children`).
5. **Icons as iconfont components** — Names should match the app (e.g. `icon_query_24`). If wrong, comment on the node: `这个是iconfont：icon_next_12` (Phase 1 matches and rewrites).
6. **Put intent in Figma comments** — Icon ids, special colors, “don’t rotate”, etc. Slack chat never enters the package.

### Layout & generability

7. **Prefer Auto Layout** for structure — spacing/padding/axis become `auto_layout` in the package; more stable than pure absolute stacks.
8. **Align tokens with bindings** — Shared Variables / type scales map cleanly to `.cursor/bindings/color_map.json` and `font_map.json`.
9. **Mark placeholders** — Masks, Home Indicator, temp gray blocks: name with `mask` / `placeholder` or use near-zero opacity so they aren’t painted as real UI.
10. **One screen = one Frame + `node-id` link** — Select the frame before Share; URL must include `?node-id=`.

After design updates conventions, re-run Phase 1 (use `--force-refresh` when needed), then generate via `AGENTS.md`. Details: `.cursor/skills/figma-ios-to-code-conventions`, `figma-ios-vector-vs-code`, `figma-ios-standard-components`.

## What you get

1. **Phase 1** — Figma URL → normalized package (no LLM): nodes, comments, assets, screenshot, audit  
2. **Phase 2** — package → baseline Swift UI via skills + host bindings  
3. **Phase 3** — PRD / API (out of scope here; mark `// TODO(阶段3):`)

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

Then open this repo in Cursor / Claude Code / Codex and ask to generate UI from the Figma link (or from the printed `data_dir`).

**Requires:** system `python3`, a Figma Personal Access Token, iOS 12+ UIKit host project.

### Paste to your agent

```
Read https://github.com/mythkiven/figma-ios-codegen/blob/main/AGENTS.md
and follow the Figma → iOS UIKit workflow (data package first, then skills).
```

## Layout

```
.cursor/
├── skills/                  # Figma → iOS codegen skills
├── rules/                   # Cursor workflow (aligned with AGENTS.md)
├── bindings/                # Host tokens (host + color/font/iconfont maps)
├── figma-ios-preload-data/  # Phase 1 CLI
└── config/
```

## Host bindings

Edit [`.cursor/bindings/`](.cursor/bindings/README.md) (default **MK** example in `examples/mk/`):

| File | Example values |
|------|----------------|
| `color_map.json` | `MKUIStyle.mk_c*()` |
| `font_map.json` | `MKUIStyle.mk_f*()` |
| `iconfont_map.json` | `MKIconFont.shared().mk_*` |
| `host.json` | `MK` / `MKBaseViewController` / `MKUtils.mk_*()` |

Clear maps + plain `UIViewController` host if you only want UIKit fallbacks.

## FAQ

### How do I convert Figma to iOS Swift UIKit code?

Run the Phase 1 CLI on a Figma frame URL, then let an agent follow `AGENTS.md` / `.cursor/rules/figma-ios-codegen-workflow.mdc` to emit Swift from the package.

### Does this replace Locofy / Anima / Figma Dev Mode?

No. Those are productized exporters. This is an **open Agent-skill + preload pipeline**: you control bindings, coverage rules, and host base classes.

### Is this an MCP server?

No. Local CLI by default. MCP is optional and not included as a runnable server.

### SwiftUI?

Not yet. Current skills target **UIKit**.

## Security

- Keep `config.json` / `proxy_config.json` gitignored; copy from `*.example.json`.
- Never commit a real Figma Personal Access Token.
- See [SECURITY.md](./SECURITY.md).

## Contributing

See [CONTRIBUTING.md](./CONTRIBUTING.md).

---

⭐ Star if you ship Figma → iOS often—issues and binding examples help keep the pipeline honest.

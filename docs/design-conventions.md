# Design conventions (Figma handoff)

[English](./design-conventions.md) · [中文](./design-conventions.zh.md) · [Docs home](./README.md)

Phase 2 quality depends on how **machine-readable** the Figma file is. Align design and engineering on the rules below (they map to skills / `audit.json` gates).

## Structure & naming

1. **Hierarchy, not a flat dump** — Screen → section → row/card → control. Keep intermediate frames if they own layout/clipping; don’t put hundreds of siblings on one level.
2. **Semantic layer names** — Prefer `Header` / `PriceRow` / `SubmitButton` over `Frame 12` / `Group 3` / `Rectangle`. Agents and heuristics use names.
3. **Prefer a shared component library** — Ship Button / Selector / Stepper / Toggle / Tag as named **Components**; use **Instances** + **Variants** for states instead of duplicated free-floating layers.

## Exports, icons, comments

4. **Export only leaf decoration** — OK for illustrations/backgrounds. **Never** export a group that still contains `TEXT`, business Instances, or iconfont (that freezes copy and kills states — see `export_asset_with_semantic_children` in `audit.json`).
5. **Icons as iconfont components** — Names should match the app (e.g. `icon_query_24`). If wrong, comment on the node: `这个是iconfont：icon_next_12` (Phase 1 matches and rewrites).
6. **Put intent in Figma comments** — Icon ids, special colors, “don’t rotate”, etc. Slack chat never enters the package.

## Layout & generability

7. **Prefer Auto Layout** for structure — spacing/padding/axis become `auto_layout` in the package; more stable than pure absolute stacks.
8. **Align tokens with bindings** — Shared Variables / type scales map cleanly to `.cursor/bindings/color_map.json` and `font_map.json`.
9. **Mark placeholders** — Masks, Home Indicator, temp gray blocks: name with `mask` / `placeholder` or use near-zero opacity so they aren’t painted as real UI.
10. **One screen = one Frame + `node-id` link** — Select the frame before Share; URL must include `?node-id=`.

## After design updates

1. Re-run Phase 1 (`--force-refresh` when the frame changed but cache might stick).
2. Generate with an agent following [`AGENTS.md`](../AGENTS.md).

Deeper skill rules: [`figma-ios-to-code-conventions`](../.cursor/skills/figma-ios-to-code-conventions/SKILL.md), [`figma-ios-vector-vs-code`](../.cursor/skills/figma-ios-vector-vs-code/SKILL.md), [`figma-ios-standard-components`](../.cursor/skills/figma-ios-standard-components/SKILL.md).

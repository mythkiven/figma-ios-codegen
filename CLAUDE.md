# CLAUDE.md

Claude Code entry for this repo. Runtime rules live in root `AGENTS.md` (Figma → data package → iOS UIKit).

@AGENTS.md

## How to run here (Claude Code)

1. Phase 1 (terminal or ask the agent): from `.cursor/figma-ios-preload-data`, run  
   `python3 -m src.cli "<figma_url_with_node-id>" --platforms ios`
2. Phase 2: **Read** `.cursor/rules/figma-ios-codegen-workflow.mdc`, then follow  
   `.cursor/skills/figma-ios-playbook/SKILL.md` (and linked skills under `.cursor/skills/`).
3. Host tokens: `.cursor/bindings/` only — do not invent design-system APIs.

`.cursor/` is a shared path name (CLI + skills + bindings), not “Cursor-only.”  
Human guide: [`docs/using-with-agents.zh.md`](docs/using-with-agents.zh.md) · [EN](docs/using-with-agents.md)

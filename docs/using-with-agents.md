# Using with Cursor / Claude Code / Codex

[English](./using-with-agents.md) · [中文](./using-with-agents.zh.md) · [Docs home](./README.md)

This repo is **not Cursor-only**. Paths under `.cursor/` hold shared runtime assets (CLI, skills, bindings). Phase 1 is plain Python; Phase 2 is any agent that can read `AGENTS.md` and the skill files.

## Same for every client

1. Clone and set `config.json` → [Getting started](./getting-started.md)
2. Run Phase 1 CLI → get `data_dir`
3. Point `.cursor/bindings/` at your host (or keep the MK example)
4. Ask the agent to follow **`AGENTS.md`** → playbook → skills; Phase 2 must **not** call Figma REST again

| Asset | Path | Role |
|-------|------|------|
| Cross-IDE entry | [`AGENTS.md`](../AGENTS.md) | Required rules for every agent |
| Workflow (Cursor-native) | [`.cursor/rules/figma-ios-codegen-workflow.mdc`](../.cursor/rules/figma-ios-codegen-workflow.mdc) | Auto-loaded in Cursor; others should **Read** it when doing Figma→code |
| Skill entry | [`.cursor/skills/figma-ios-playbook/SKILL.md`](../.cursor/skills/figma-ios-playbook/SKILL.md) | Phase 2 playbook |
| Bindings | [`.cursor/bindings/`](../.cursor/bindings/README.md) | Host color / font / iconfont / `host.json` |
| Preload CLI | [`.cursor/figma-ios-preload-data/`](../.cursor/figma-ios-preload-data/README.md) | Phase 1 |

## Cursor

1. Open this repo as the workspace
2. Give a Figma frame URL (`?node-id=`) and ask for UIKit codegen
3. Cursor loads `figma-ios-codegen-workflow.mdc` by description; skills under `.cursor/skills/` apply when the agent selects them

You can still paste the prompt below if the rule did not fire.

## Claude Code

1. Open this repo (Claude Code reads root [`CLAUDE.md`](../CLAUDE.md), which pulls in `AGENTS.md`)
2. Claude Code does **not** auto-apply Cursor `.mdc` rules or Cursor “Agent Skills” discovery the same way — you must point it at the files
3. Paste (or say the equivalent):

```
Read AGENTS.md and .cursor/rules/figma-ios-codegen-workflow.mdc.
Then follow .cursor/skills/figma-ios-playbook/SKILL.md for Figma → iOS UIKit.
Figma URL: <paste frame link with node-id>
(or data_dir: <path from Phase 1>)
```

4. If Phase 1 is not done yet, ask it to run the CLI from `.cursor/figma-ios-preload-data` first (or run the CLI yourself and only pass `data_dir`)

Optional: after clone, run Phase 1 yourself in a terminal, then start Claude Code with only the codegen ask — fewer tokens, clearer session.

## Codex / other AGENTS.md clients

1. Open the repo so the tool loads root `AGENTS.md`
2. Same paste as Claude Code (paths are relative to repo root)
3. Ensure the agent can execute shell for Phase 1, or you run the CLI and hand it `data_dir`

## One-shot prompt (any client)

```
Read AGENTS.md and follow the Figma → iOS UIKit workflow
(data package first, then .cursor/skills/figma-ios-playbook).

Figma: https://www.figma.com/design/<fileKey>/...?node-id=<id>
```

## What not to expect

- No hosted web UI — clone + CLI + agent
- Skills live under `.cursor/skills/` even when you are not in Cursor (path name only)
- Do not load `figma-ios-PROJECT_MAINTAINER_GUIDE.md` into the codegen agent

Next: [Getting started](./getting-started.md) · [Architecture](./architecture.md) · [FAQ](./faq.md)

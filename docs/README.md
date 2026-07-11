# Documentation

[English](./README.md) · [中文](./README.zh.md)

Public docs for **figma-ios-codegen**: Figma → iOS UIKit (Swift) via a Phase-1 data package and Agent skills.

> Implementation details for the preload CLI live under [`.cursor/figma-ios-preload-data/docs/`](../.cursor/figma-ios-preload-data/docs/). Agent runtime rules live in [`AGENTS.md`](../AGENTS.md). This folder is the **human-facing** map.

## Start here

| Audience | Read |
|----------|------|
| Trying the repo for the first time | [Getting started](./getting-started.md) |
| Want the big picture (phases, boundaries) | [Architecture overview](./architecture.md) |
| Design + eng aligning on Figma files | [Design conventions](./design-conventions.md) |
| Host design-system / base classes | [Host bindings](../.cursor/bindings/README.md) |
| Common questions | [FAQ](./faq.md) |

## By topic

### Product & workflow

| Doc | What it covers |
|-----|----------------|
| [Getting started](./getting-started.md) | Token, Phase-1 CLI, Agent paste line |
| [Architecture overview](./architecture.md) | Phase 1 → 2 → 3, what ships / what doesn’t |
| [Design conventions](./design-conventions.md) | Figma authoring rules for better codegen |
| [FAQ](./faq.md) | MCP, Locofy, SwiftUI, tokens |

### Phase 1 (preload CLI)

| Doc | Path |
|-----|------|
| Preload README | [`.cursor/figma-ios-preload-data/README.md`](../.cursor/figma-ios-preload-data/README.md) |
| Module architecture | [ARCHITECTURE.md](../.cursor/figma-ios-preload-data/docs/ARCHITECTURE.md) |
| Pipeline steps | [PIPELINE.md](../.cursor/figma-ios-preload-data/docs/PIPELINE.md) |
| Package schema | [DATA_PACKAGE_SCHEMA.md](../.cursor/figma-ios-preload-data/docs/DATA_PACKAGE_SCHEMA.md) |
| Optional MCP contract | [MCP_INTERFACE.md](../.cursor/figma-ios-preload-data/docs/MCP_INTERFACE.md) |

### Phase 2 (Agent)

| Doc | Path |
|-----|------|
| Cross-IDE Agent entry | [`AGENTS.md`](../AGENTS.md) |
| Cursor workflow rule | [`.cursor/rules/figma-ios-codegen-workflow.mdc`](../.cursor/rules/figma-ios-codegen-workflow.mdc) |
| Skill playbook (runtime) | [figma-ios-playbook](../.cursor/skills/figma-ios-playbook/SKILL.md) |
| Host binding summary | [PROJECT_BINDING](../.cursor/skills/figma-ios-PROJECT_BINDING.md) |

### Maintainers (not for codegen Agents)

| Doc | Path |
|-----|------|
| Skill system maintainer guide | [PROJECT_MAINTAINER_GUIDE](../.cursor/skills/figma-ios-PROJECT_MAINTAINER_GUIDE.md) |
| Contributing | [`CONTRIBUTING.md`](../CONTRIBUTING.md) |
| Security | [`SECURITY.md`](../SECURITY.md) |

## Repo landing pages

- English README: [`../README.md`](../README.md)
- Chinese README: [`../README.zh.md`](../README.zh.md)

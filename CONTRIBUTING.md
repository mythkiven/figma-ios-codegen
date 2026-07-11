# Contributing

Thanks for improving **figma-ios-codegen**.

## Before you open a PR

1. Keep Phase 1 (`figma-ios-preload-data`) deterministic and free of LLM-only logic.
2. Host-specific APIs belong in `.cursor/bindings/*.json`, not hard-coded in skills.
3. Update `AGENTS.md` if you add/rename a `.cursor/rules/*.mdc` file.
4. Run preload self-check when touching Phase 1:

```bash
cd .cursor/figma-ios-preload-data
python3 -m src.cli --self-check-only
python -m pytest -q
```

## Docs language

- `README.md` is English (discovery / SEO).
- `README.zh.md` is Chinese.
- Prefer updating both when changing install or workflow steps.

## Scope boundaries

- In scope: data package schema, skills, bindings conventions, Agent workflow.
- Out of scope by default: company drivers, private proxies, Phase 3 PRD/API integration.

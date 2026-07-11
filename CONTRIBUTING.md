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

- `README.md` is English (discovery / SEO); `README.zh.md` is Chinese.
- **Public docs hub:** [`docs/`](./docs/README.md) (EN) / [`docs/README.zh.md`](./docs/README.zh.md) (ZH). Prefer updating both when changing install, architecture, or design conventions.
- Agent runtime entry remains [`AGENTS.md`](./AGENTS.md); do not duplicate workflow iron rules into `docs/` beyond short pointers.
- Releases: update [`CHANGELOG.md`](./CHANGELOG.md) before tagging; see [`docs/release-notes.md`](./docs/release-notes.md).

## Scope boundaries

- In scope: data package schema, skills, bindings conventions, Agent workflow.
- Out of scope by default: company drivers, private proxies, Phase 3 PRD/API integration.

# figma-ios-codegen

Turn **Figma designs into baseline iOS UIKit (Swift)** with a deterministic data package + Agent skills (Cursor / Claude Code / Codex).

Phase 1: Figma URL → normalized JSON package (no LLM).  
Phase 2: package → Swift UI via skills + `.cursor/bindings/` (host design tokens).  
Phase 3 (out of scope): PRD / API wiring.

> **Not an MCP server.** Default path is local Python CLI + Agent rules/skills. Optional `fetch_figma_design` MCP is documented but not shipped.

License: [MIT](./LICENSE)

## Layout

```
.cursor/
├── skills/                  # Figma → iOS codegen skills
├── rules/                   # Workflow (aligned with AGENTS.md)
├── bindings/                # Host customization (host + color/font/iconfont maps)
├── figma-ios-preload-data/  # Phase 1: Figma URL → data package
└── config/
```

## Quick start

```bash
# 1. Figma token
cp .cursor/figma-ios-preload-data/config.example.json \
   .cursor/figma-ios-preload-data/config.json
# edit figma_tokens

# 2. Build data package
cd .cursor/figma-ios-preload-data
python3 -m src.cli "https://www.figma.com/design/<fileKey>/...?node-id=1-280" \
    --platforms ios

# 3. Generate UI with Cursor / Claude Code / Codex using Agent rules
```

Workflow for all clients: **`AGENTS.md`** (Claude Code loads via **`CLAUDE.md`** → `@AGENTS.md`). Cursor also loads `.cursor/rules/figma-ios-codegen-workflow.mdc`.

## Host bindings

Edit [`.cursor/bindings/`](.cursor/bindings/README.md) (default **MK** example in `examples/mk/`):

1. `color_map.json` → e.g. `MKUIStyle.mk_c*()`; miss → UIKit  
2. `font_map.json` → e.g. `MKUIStyle.mk_f*()`; miss → UIKit  
3. `iconfont_map.json` → e.g. `MKIconFont.shared().mk_*`  
4. `host.json` → e.g. `MK` / `MKBaseViewController` / `MKUtils.mk_*()`

Or clear maps and use a plain UIKit host.

## Security

- Keep `config.json` / `proxy_config.json` local (gitignored). Copy from `*.example.json`.
- Never commit a real Figma Personal Access Token.

## Suggested GitHub topics

`figma` · `ios` · `uikit` · `swift` · `codegen` · `design-to-code` · `cursor` · `agent-skills` · `figma-api`

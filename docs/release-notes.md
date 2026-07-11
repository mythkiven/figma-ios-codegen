# Release notes (for maintainers)

When cutting a GitHub Release / tag, paste or adapt the matching section from [`CHANGELOG.md`](../CHANGELOG.md).

## Checklist

1. `cd .cursor/figma-ios-preload-data && python -m src.cli --self-check-only && python -m pytest -q`
2. Bump / confirm version section in `CHANGELOG.md`
3. Tag `vX.Y.Z` on `main` and `gh release create` with CHANGELOG body
4. Confirm CI is green on the tag commit

## First public release talking points (`v0.1.0`)

- Phase 1 CLI + Phase 2 Agent skills for **UIKit baseline UI**
- Needs Figma PAT; bindings must be customized (MK is an example)
- Not an MCP server; not Locofy; not SwiftUI; not Phase 3 business wiring
- Non-iOS `--platforms` are placeholders — do not over-claim in social posts

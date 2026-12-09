# @bcl/design-system — Nocturne

Unified design language for all bcl1713 visual output: web apps, dashboards, docs, and graphics.
**`DESIGN.md` is law.** This package is the machine-readable enforcement of it.

## Install (build-time Git dependency)

```bash
npm install github:bcl1713/design-system        # or pnpm / bun / yarn equivalent
```

Then import the theme once at your app entry (Tailwind v4):

```css
@import "@bcl/design-system/web/theme.css";
```

Theme switching is attribute-based: set `data-theme="light"` on `<html>` for the
daylight fallback; dark is the default.

## What's in the box

| Path | Purpose |
|---|---|
| `DESIGN.md` | Locked-in Nocturne specification. Read before any visual work. |
| `web/theme.css` | Tailwind v4 `@theme inline` stylesheet — the single source of truth for tokens. |
| `tokens.json` | Machine-readable mirror of every dark + light token (docs/charts/graphics read this). |
| `web/components/` | Copy-pasteable shadcn/Tailwind overrides: card, dense table, button, badge, toggle. Semantic tokens only. |
| `docs/` | Typst template + WeasyPrint stylesheets mapped to light tokens (dark brief variant included). |
| `graphics/` | Mermaid theme config, Matplotlib/Plotly rcParams, generated SVG palette block. |
| `scripts/lint-tokens.py` | Deterministic linter: flags hardcoded hex/RGB/HSL and unapproved fonts. Run before shipping. |
| `scripts/generate.py` | Regenerates `tokens.json`, `docs/print-tokens-*.css`, and `graphics/svg-palette.svg` from `web/theme.css`. |
| `scripts/propagate.sh` | Bumps `@bcl/design-system` + rebuilds downstream repos in one pass. |
| `docs/migration-checklist.md` | Phase 2 audit-and-refactor checklist for existing repos. |

## Token flow (single direction, no drift)

```
web/theme.css  --generate.py-->  tokens.json  --generate.py-->  print-tokens-*.css, svg-palette.svg
                                     |
                                     +--> graphics/rcparams.py (matplotlib/plotly read at runtime)
```

Never hand-edit generated files. Change `web/theme.css`, run `python scripts/generate.py`,
run `python scripts/lint-tokens.py`, commit everything together.

## Lint before you ship

```bash
python scripts/lint-tokens.py path/to/repo-or-files...   # defaults to cwd
```

Exit code 1 = violations. Allowed raw-color files are explicitly allowlisted in the
script (generated mirrors only).

## Propagate token changes downstream

```bash
./scripts/propagate.sh ~/code/homelab-dashboard ~/code/starlink-dashboard
# or with no args: reads .design-system-repos (one repo path per line) from the repo root
```

## Consuming from non-JS contexts

- **Docs/PDF:** `docs/nocturne.css` + `docs/print-tokens-light.css` (or `-dark.css`) for WeasyPrint; `docs/nocturne.typ` for Typst.
- **Charts:** `from graphics import rcparams; rcparams.apply()` (matplotlib) or `rcparams.plotly_template()` (Plotly).
- **Mermaid:** paste `themeVariables` from `graphics/mermaid-theme.json` into your config.
- **SVG/branding:** `graphics/svg-palette.svg` contains a `<defs>` swatch block for every token in both themes.

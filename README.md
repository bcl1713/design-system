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
| `scripts/generate.py` | Builds the JSON, print CSS, Typst, SVG and Mermaid mirrors from `web/theme.css`. |
| `scripts/propagate.sh` | Bumps `@bcl/design-system` + rebuilds downstream repos in one pass. |
| `docs/migration-checklist.md` | Phase 2 audit-and-refactor checklist for existing repos. |

## Token flow (single direction, no drift)

```
web/theme.css  --generate.py-->  tokens.json  -->  graphics/rcparams.py
                            |->  docs/print-tokens-*.css
                            |->  docs/nocturne.typ (layout from docs/nocturne.typ.in)
                            |->  graphics/svg-palette.svg
                            +->  graphics/mermaid-theme.json
```

Edit colors in `web/theme.css` and the brief layout in `docs/nocturne.typ.in`.
The generator replaces placeholders such as `{{accent-primary}}` with light
theme colors so the generated Typst file remains standalone.
Never hand-edit the mirrors. Run `python3 scripts/generate.py`, then
`python3 -B -m unittest discover -s tests` and `npm run check`.
The tests rebuild all six outputs from clean inputs and compare their bytes.

## Check before you ship

Run `npm run check` in this checkout (no install required). It runs token lint
and `python3 -B scripts/check-contrast.py`. Both must pass. The gate checks
both themes on canvas, surface and elevated with unrounded WCAG ratios.
All text, including badges and enabled button labels at rest and hover, needs
4.5:1. The separate large text/UI color floor is 3:1. Component checks read the
static TSX variant maps and theme aliases. Keep these checks in sync if changing
component structure. Pass an alternate tokens.json path for palette experiments.

To lint consumer code separately

```bash
python scripts/lint-tokens.py path/to/repo-or-files...   # defaults to cwd
```

Exit code 1 = violations. Allowed raw-color files are explicitly allowlisted in the
script (generated mirrors only).

## Propagate token changes downstream

Use a pinned Git dependency for Tailwind consumers that can fetch this public
repository at build time. The package is private to npm publication. Public
consumers can fetch Git without a deploy key. Keep mirrors for package-less
sites and offline builds. Mission planner also needs public CSS, JSON and
standalone SVGs, which importing the theme alone would leave stale.

Prepare a local manifest using `.design-system-repos.example`. Paths resolve
from the calling directory. Use one entry per line, without shell quoting or
tilde expansion. A bare path retains the dependency workflow.
`vendor:plain PATH` targets an app with `app/static/` and includes fonts.
`vendor:mission PATH` targets the mission-planner directory with both CSS
copies, custom-property JSON and one marked style per existing SVG.
Keep these directories in place. Only generated style regions change in SVGs.

```bash
# Read-only mirror audit, skips dependency entries
./scripts/propagate.sh --check --manifest .design-system-repos
# After approval and merge, from a clean checkout of the approved revision
DESIGN_SYSTEM_REF="$(git rev-parse HEAD)" ./scripts/propagate.sh --manifest .design-system-repos
```

With no arguments the script uses `.design-system-repos`. Explicit dependency
paths still work. The write command can install and build dependency repos.
Mirror entries use `python3 -B scripts/vendor-nocturne.py [--check] PROFILE PATH`.
This validates tokens.json against theme.css, renders twice, compares SHA256
digests, reports file deltas and verifies writes. Check mode exits nonzero
on drift or errors. Review changes per repository before committing them.
Copied components need separate updates.

### Graph mirrors

`vendor:workmap PATH` updates `nocturne.css`. `vendor:backstory PATH` writes
only `static/src/nocturne-graph.css`. Rebuild Backstory separately with
`npm run build` after updating the mirror.

For Backstory checks, provide a trusted native esbuild 0.28.2 executable
outside the target checkout on `PATH` or set `ESBUILD_BINARY_PATH` to its
absolute path. The override takes precedence. A missing, incompatible or
failing builder makes the check fail. No packages are installed and no
downstream build scripts run.

After verifying the mirror, `--check` bundles `static/src/graph.css` and its
imports from the Backstory directory with `--bundle --format=esm --minify
--log-level=info`. It compares stdout byte for byte with `static/graph.css`
without writing files. Keep these options and the version in sync with
Backstory's `scripts/build-assets.mjs` and `package.json`. This checks CSS
freshness only. It does not validate the intended gradient behavior, other
assets or what a deployed server returns.

## Consuming from non-JS contexts

- **Docs/PDF:** `docs/nocturne.css` + `docs/print-tokens-light.css` (or `-dark.css`) for WeasyPrint; `docs/nocturne.typ` for Typst.
- **Charts:** `from graphics import rcparams; rcparams.apply()` (matplotlib) or `rcparams.plotly_template()` (Plotly).
- **Mermaid:** paste `themeVariables` from `graphics/mermaid-theme.json` into your config.
- **SVG/branding:** `graphics/svg-palette.svg` contains a `<defs>` swatch block for every token in both themes.

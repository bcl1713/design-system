# Phase 2 — Nocturne Migration Checklist (for EDITH)

Audit-and-refactor plan for sweeping existing bcl1713 repos onto
`@bcl/design-system`. Phase 1 (foundation) is done: the package exists with
`DESIGN.md`, `web/theme.css`, `tokens.json`, components, docs/graphics
mappings, `scripts/lint-tokens.py`, and `scripts/propagate.sh`.

**Golden rule:** `DESIGN.md` is law; `web/theme.css` is the only place raw
colors may live; every repo must pass `scripts/lint-tokens.py` with zero
violations before its PR is merged.

---

## Step 0 — Prep (once)

- [ ] Clone/locate `design-system` (github.com/bcl1713/design-system, branch `main`).
- [ ] Install the `nocturne-design-system` Hermes skill and follow it for all visual work.
- [ ] Confirm `npm run check` (token lint and WCAG contrast) runs clean inside the design-system repo itself.

## Step 1 — Inventory & baseline audit (per repo)

For each repo with visual output (web apps, dashboards, docs sites, graphics):

- [ ] Record repo, stack (Tailwind version, framework), and current theming approach.
- [ ] Baseline lint: `python3 <design-system>/scripts/lint-tokens.py <repo>` — save the violation list; this is the work queue.
- [ ] Identify ad-hoc overrides to rip out:
  - [ ] `tailwind.config.*` custom color palettes / font overrides (Tailwind v3) or `@theme` blocks outside theme.css (v4)
  - [ ] Global CSS files defining their own `--color-*`/hex palettes, dark-mode class soup (`dark:` variants hardcoding values)
  - [ ] Component-level hardcoded hex/rgb/hsl (the linter finds these)
  - [ ] Unapproved fonts in `font-family` declarations
  - [ ] CSS frameworks/presets fighting the token system (keep the framework, drop its palette)
- [ ] Flag structural anti-patterns per DESIGN.md §4 (giant heroes, `p-8`/`p-12` padding in utility views, neon glows, gradient stacks) for the refactor pass.

## Step 2 — Wire up the design system (per repo)

- [ ] Add the dependency: `npm install github:bcl1713/design-system` (or the local remote spec).
- [ ] Import the theme at the app entry, replacing conflicting base styles:
  ```css
  @import "@bcl/design-system/web/theme.css";
  ```
  (Tailwind v4: keep the single `@import "tailwindcss"` chain intact — theme.css already imports it. For v3 repos, either upgrade to v4 or port tokens into the v3 config as a one-off; prefer v4.)
- [ ] Remove the ad-hoc overrides found in Step 1 — deletion, not layering.
- [ ] Ensure the app root renders against tokens: body background/color come from theme.css `@layer base`; verify no competing `body {}` rules remain.
- [ ] Wire theme switching where the app has one: `data-theme="light"` attribute on `<html>`; default dark.

## Step 3 — Component & view refactor (per repo)

- [ ] Replace bespoke cards/tables/buttons/badges/toggles with the `web/components/` overrides (copy-paste or import).
- [ ] Apply density rules: 12–16px card padding, 8–12px gaps, `rounded-card`/`rounded-control`, hairline `border-border` depth instead of shadows.
- [ ] Tables/dashboards/counters: `tabular-nums`; metrics/timestamps/IPs/logs in `font-mono`.
- [ ] Accent discipline: primary actions → `accent`; secondary highlights/tags → `accent-alt`; `ok`/`warn`/`err` strictly for health, alerts, validation.
- [ ] Docs/charts in the repo: switch to `docs/nocturne.css` + token CSS, `graphics/rcparams.py`, `graphics/mermaid-theme.json`; read colors from `tokens.json`, never literals.

## Step 4 — Verify compliance (per repo)

- [ ] `python3 <design-system>/scripts/lint-tokens.py <repo>` → **0 violations** (paste output into the PR).
- [ ] Repo builds clean (`npm run build` or equivalent) — local only, no CI.
- [ ] Visual smoke: dark mode default + `data-theme="light"` fallback; check contrast on text-muted over bg-surface and accent-on-canvas buttons.
- [ ] Grep sanity: check for pure black backgrounds and pure white text in dark mode. Keep color literals in `web/theme.css` and its generated mirrors only.

## Step 5 — Propagate & report

- [ ] When design-system tokens change later, run `scripts/propagate.sh <repo dirs>` (or maintain `.design-system-repos`) and re-verify.
- [ ] One PR per repo: lint output + before/after screenshots or notes + list of removed overrides.
- [ ] Report sweep status back to Pepper (repo → done/blocked + reasons) so the fleet tracker stays current.

## Suggested sweep order

1. Dashboards first (homelab-dashboard, starlink-dashboard, network-dashboard) — most token-heavy, biggest visual payoff.
2. Web apps next (lifeos, association-web, image-sharing-app, nicehatharry, redwoodblog).
3. Docs/graphics outputs (Backstory renderings, report templates) — tokens.json/rcparams consumers.
4. Anything without a UI: no migration needed; just ensure generated graphics use the mappings.

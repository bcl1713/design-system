# Nocturne Design System Specification

## 1. Core Aesthetic
- **Theme:** Dark-first, low-glare nocturnal palette (Tokyo Night / Catppuccin Mocha hybrid) with a high-contrast light fallback (`[data-theme="light"]`).
- **Density:** High information density. Favor compact grids, tight padding (`12px–16px` cards, `8px–12px` gaps), and scannable tables over airy marketing layouts.
- **Geometry:** Softened, modern rounding (`6px` controls/inputs, `10px` cards/modals, `9999px` badges). No sharp `0px` brutalist corners.
- **Depth:** Use `1px` hairline borders (`--border-subtle`) and subtle surface elevation shifts rather than heavy drop shadows.

## 2. Typography
- **Primary (UI/Prose):** `Inter`, `Geist`, or system sans-serif.
- **Monospace (Data/Code/Telemetry):** `JetBrains Mono` or `Fira Code`. Use for metrics, timestamps, IP addresses, logs, and code—never for body prose.
- **Tabular Nums:** Always apply `font-variant-numeric: tabular-nums` to dashboards, tables, and counters.

## 3. Color Usage
- Never hardcode hex, RGB, or HSL values in components. Use semantic tokens exclusively.
- Graph canvases may use one subtle neutral gradient via `--graph-background`, which blends `--bg-surface` and `--bg-canvas`.
- **Accent discipline:** `--accent-primary` (sapphire) for primary actions and active states; `--accent-secondary` (mauve) for secondary highlights or tags.
- **Semantic states:** Reserve `--status-ok`, `--status-warn`, and `--status-err` strictly for system health, alerts, and validation.

## 4. Anti-Patterns (Strictly Forbidden)
- Excess whitespace, giant hero sections, or gratuitous `p-8`/`p-12` padding in utility apps.
- Pure black backgrounds or pure white text in dark mode.
- Neon glow effects, heavy glassmorphism blur stacks, or decorative purple-to-blue gradients.

## 5. Component, Layout & Mobile Guardrails
- **Iconography:** Standardize on a single vector icon library (e.g., Lucide) with uniform stroke weight (`1.5px–1.75px`) and sizing (`16px` nav/inline, `20px` headers). Raw Unicode glyphs (`◇`, `✦`, `◎`) and emojis are strictly forbidden in UI chrome.
- **Focus States:** Never apply persistent focus borders to static headings or containers on load. Interactive elements must use `:focus-visible` (not `:focus`) and inherit `--radius-control` or `--radius-card`.
- **Mobile Navigation:** Never collapse top-level navigation into a multi-row grid on mobile. Use a single compact top bar (`≤56px`) with a collapsible drawer or a single-row horizontally scrollable tab strip (`overflow-x-auto whitespace-nowrap`).
- **Button Integrity:** Action buttons must use `whitespace-nowrap` so labels never wrap onto two lines; keep copy to 1–3 words. Secondary/ghost buttons must include a `1px solid var(--border-subtle)` border for light-mode affordance and explicit spacing (`gap-3`, ≥12px) from adjacent actions.
- **Directional & Action Links:** Inline navigation links — especially those carrying a trailing arrow (`View all →`) — must be `inline-flex items-center gap-1 whitespace-nowrap shrink-0` so the label and arrow stay together and never wrap awkwardly or orphan the arrow on mobile.
- **Action Group Spacing:** Any row of adjacent controls (button + button, or button + link) must live in a single flex container with `flex-wrap items-center gap-3` (12px minimum) — never ad-hoc margins or tighter gaps that crowd on narrow viewports.
- **Monospace Overflow:** All container tags, image hashes, URLs, and paths inside cards must live in a `min-w-0` flex container with single-line `truncate` (`text-overflow: ellipsis`) so strings never break mid-word next to action icons.
- **Card Density & Footers:** Limit entity cards to title, 1 status pill, and 1 concise metadata line; tuck verbose diagnostic or eligibility disclaimers into the inspect drawer or a tooltip. Standardize card footers so metadata uses a uniform layout across every card, with action icons pinned to a non-shrinking (`shrink-0`) right slot.
- **Empty States:** Hard cap of one status sentence (≤15 words) plus 1–2 actions. Zero secondary explanatory paragraphs — move architectural or setup caveats into a tooltip or the destination page.
- **Peripheral Metadata:** Build versions, commit hashes, and environment strings belong strictly in a sidebar footer or terminal page footer—never floating between content cards.

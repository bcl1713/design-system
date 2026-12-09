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
- **Accent discipline:** `--accent-primary` (sapphire) for primary actions and active states; `--accent-secondary` (mauve) for secondary highlights or tags.
- **Semantic states:** Reserve `--status-ok`, `--status-warn`, and `--status-err` strictly for system health, alerts, and validation.

## 4. Anti-Patterns (Strictly Forbidden)
- Excess whitespace, giant hero sections, or gratuitous `p-8`/`p-12` padding in utility apps.
- Pure `#000000` backgrounds or pure `#ffffff` text in dark mode.
- Neon glow effects, heavy glassmorphism blur stacks, or generic purple-to-blue gradients.

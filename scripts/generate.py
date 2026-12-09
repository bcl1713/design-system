#!/usr/bin/env python3
"""Regenerate all machine-readable Nocturne mirrors from web/theme.css.

Single source of truth: web/theme.css. This script derives:
  - tokens.json               (machine-readable token mirror)
  - docs/print-tokens-light.css / print-tokens-dark.css (WeasyPrint token blocks)
  - graphics/svg-palette.svg  (<defs> swatch block for both themes)

Run: python scripts/generate.py   (from anywhere; paths resolve relative to repo root)
Deterministic: same theme.css in -> same bytes out.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THEME_CSS = ROOT / "web" / "theme.css"

BLOCK_RE = re.compile(r"(?m)^\s*(?P<selector>:root|\[data-theme=\"light\"\])\s*\{(?P<body>[^{}]*)\}")
DECL_RE = re.compile(r"(?m)^\s*(?P<name>--[\w-]+)\s*:\s*(?P<value>[^;]+);")
FONT_RE = re.compile(r'--font-(?P<kind>[\w-]+)\s*:\s*(?P<value>[^;]+);')


def parse_blocks(css: str) -> dict[str, dict[str, str]]:
    themes: dict[str, dict[str, str]] = {}
    for m in BLOCK_RE.finditer(css):
        key = "dark" if m.group("selector") == ":root" else "light"
        themes[key] = {
            dm.group("name").removeprefix("--"): dm.group("value").strip()
            for dm in DECL_RE.finditer(m.group("body"))
        }
    return themes


def parse_fonts(css: str) -> dict[str, list[str]]:
    fonts: dict[str, list[str]] = {}
    theme_block = re.search(r"@theme inline\s*\{(?P<body>[^{}]*)\}", css, re.S)
    if not theme_block:
        return fonts
    for m in FONT_RE.finditer(theme_block.group("body")):
        raw = m.group("value").strip()
        parts = [p.strip().strip('"').strip("'") for p in raw.split(",")]
        fonts[m.group("kind")] = [p for p in parts if p]
    return fonts


def build_tokens(themes: dict[str, dict[str, str]], fonts: dict[str, list[str]]) -> dict:
    return {
        "name": "nocturne",
        "version": "1.0.0",
        "generatedBy": "scripts/generate.py",
        "generatedFrom": "web/theme.css",
        "doNotEdit": "Regenerate with scripts/generate.py after changing web/theme.css.",
        "themes": themes,
        "typography": fonts,
    }


def build_print_css(tokens: dict, theme: str) -> str:
    props = tokens["themes"][theme]
    lines = [
        "/* GENERATED FILE - do not edit. Mirror of tokens.json themes.%s." % theme,
        "/* Regenerate with: python scripts/generate.py */",
        ":root {",
    ]
    for name, value in props.items():
        lines.append("  --%s: %s;" % (name, value))
    lines.append("}")
    return "\n".join(lines) + "\n"


def build_svg(tokens: dict) -> str:
    themes = tokens["themes"]
    dark = themes["dark"]
    label_fill = dark["text-muted"]
    title_fill = dark["text-primary"]
    stroke = dark["border-subtle"]
    order = [
        "bg-canvas", "bg-surface", "bg-elevated", "border-subtle",
        "text-primary", "text-muted",
        "accent-primary", "accent-secondary",
        "status-ok", "status-warn", "status-err",
    ]
    swatch_w, swatch_h, gap = 120, 72, 12
    cols = len(order)
    row_h = swatch_h + 34
    width = cols * (swatch_w + gap) + gap
    height = 2 * row_h + gap + 40

    out: list[str] = []
    out.append('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
               'viewBox="0 0 %d %d" role="img" aria-label="Nocturne token palette">'
               % (width, height, width, height))
    out.append("  <defs>")
    for theme in ("dark", "light"):
        for name in order:
            value = themes[theme][name]
            out.append('    <linearGradient id="nocturne-%s-%s" x1="0" y1="0" x2="0" y2="1">'
                       % (theme, name))
            out.append('      <stop offset="0" stop-color="%s"/>' % value)
            out.append('      <stop offset="1" stop-color="%s" stop-opacity="0.85"/>' % value)
            out.append("    </linearGradient>")
    out.append("  </defs>")
    for row_i, theme in enumerate(("dark", "light")):
        y0 = 24 + row_i * row_h
        out.append('  <text x="%d" y="%d" font-family="Inter, system-ui, sans-serif" '
                   'font-size="13" fill="%s">%s theme</text>'
                   % (gap, y0 - 8, title_fill, theme.capitalize()))
        for col_i, name in enumerate(order):
            x = gap + col_i * (swatch_w + gap)
            out.append('  <rect x="%d" y="%d" width="%d" height="%d" rx="6" '
                       'fill="url(#nocturne-%s-%s)" stroke="%s"/>'
                       % (x, y0, swatch_w, swatch_h, theme, name, stroke))
            out.append('  <text x="%d" y="%d" font-family="Inter, system-ui, sans-serif" '
                       'font-size="10" fill="%s">%s</text>'
                       % (x, y0 + swatch_h + 14, label_fill, name))
    out.append("</svg>")
    return "\n".join(out) + "\n"


def main() -> int:
    css = THEME_CSS.read_text(encoding="utf-8")
    themes = parse_blocks(css)
    if set(themes) != {"dark", "light"}:
        print("error: expected :root and [data-theme=\"light\"] blocks in theme.css", file=sys.stderr)
        return 1
    fonts = parse_fonts(css)
    tokens = build_tokens(themes, fonts)

    targets = {
        ROOT / "tokens.json": json.dumps(tokens, indent=2) + "\n",
        ROOT / "docs" / "print-tokens-light.css": build_print_css(tokens, "light"),
        ROOT / "docs" / "print-tokens-dark.css": build_print_css(tokens, "dark"),
        ROOT / "graphics" / "svg-palette.svg": build_svg(tokens),
    }
    for path, content in targets.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        print("wrote %s" % path.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

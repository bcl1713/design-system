#!/usr/bin/env python3
"""WCAG AA ship gate adapted from the Nocturne skill's contrast probe."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import generate

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_TOKENS = ROOT / "tokens.json"
SURFACES = ("canvas", "surface", "elevated")
COLORS = ("accent-primary", "accent-secondary", "status-ok", "status-warn", "status-err")
NORMAL, UI = 4.5, 3.0


def rgb(value):
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
        raise ValueError(f"unsupported color {value!r}")
    return tuple(c / 255 for c in bytes.fromhex(value[1:]))


def luminance(color):
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in color]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def ratio(fg, bg):
    l1, l2 = sorted([luminance(fg), luminance(bg)], reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


def over(fg, bg, alpha):
    return tuple(a * alpha + b * (1 - alpha) for a, b in zip(fg, bg))


def variants(component, mapping, expected):
    # Only support the static class maps used by these copyable components.
    source = (ROOT / f"web/components/{component}.tsx").read_text()
    body = source.split(f"const {mapping} = {{", 1)[-1].split("} as const;", 1)[0]
    body = re.sub(r"/\*.*?\*/", "", body, flags=re.S)
    rows = {}
    for line in body.strip().splitlines():
        if not line.strip():
            continue
        match = re.fullmatch(r'\s*(\w+): "([^"]+)",?\s*', line)
        if not match or match[1] in rows:
            raise ValueError(f"unsupported {component} variant {line!r}")
        rows[match[1]] = match[2]
    if set(rows) != set(expected):
        raise ValueError(f"update contrast checks for {component} variants")
    return rows


def paint(classes, hover, aliases, tokens, base):
    styles = {}
    for item in classes.split():
        if item.startswith("hover:"):
            if not hover:
                continue
            item = item[6:]
        prop, _, value = item.partition("-")
        if prop == "border":
            continue
        if prop not in ("bg", "text", "opacity"):
            raise ValueError(f"unsupported class {item}")
        styles[prop] = value

    fg = tokens[aliases[styles["text"]]]
    bg = base
    if "bg" in styles:
        name, _, percent = styles["bg"].partition("/")
        bg = over(tokens[aliases[name]], base, int(percent or 100) / 100)
    # Element opacity applies to the entire painted group, including the label.
    alpha = int(styles.get("opacity", 100)) / 100
    return over(fg, base, alpha), over(bg, base, alpha)


def pairs(tokens, aliases, badges, buttons):
    for name in SURFACES:
        base = tokens["bg-" + name]
        for key in ("text-primary", "text-muted", *COLORS):
            yield key, name, tokens[key], base, NORMAL
            if key in COLORS:
                yield "ui-" + key, name, tokens[key], base, UI
        for tone, classes in badges.items():
            yield "badge-" + tone, name, *paint(classes, False, aliases, tokens, base), NORMAL
        for variant, classes in buttons.items():
            for hover in (False, True):
                label = "button-" + variant + ("-hover" if hover else "")
                yield label, name, *paint(classes, hover, aliases, tokens, base), NORMAL


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tokens", type=Path, nargs="?", default=DEFAULT_TOKENS)
    args = parser.parse_args()
    try:
        css = generate.THEME_CSS.read_text()
        aliases = dict(re.findall(r"--color-([\w-]+):\s*var\(--([\w-]+)\)", css))
        badges = variants("badge", "tones", ("neutral", "accent", "ok", "warn", "err"))
        buttons = variants("button", "variants", ("primary", "secondary", "ghost", "danger"))
        themes = json.loads(args.tokens.read_text())["themes"]
        if args.tokens.resolve() == DEFAULT_TOKENS and themes != generate.parse_blocks(css):
            raise ValueError("stale tokens.json, run scripts/generate.py")
        failures = 0
        for theme in ("dark", "light"):
            tokens = {k: rgb(v) for k, v in themes[theme].items() if not k.startswith("radius-")}
            for label, surface, fg, bg, threshold in pairs(tokens, aliases, badges, buttons):
                r = ratio(fg, bg)
                ok = r >= threshold
                failures += not ok
                print(f"{'pass' if ok else 'FAIL'} {theme}/{label} on {surface}: "
                      f"{r:.2f}:1 (need {threshold:.1f})")
        print(f"\n{failures} failure(s)")
        return int(bool(failures))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Nocturne token linter — deterministic, zero dependencies.

Scans HTML, CSS, TSX, and SVG files and flags:
  1. Hardcoded color literals: #hex (3-8 digits), rgb()/rgba()/hsl()/hsla()
  2. Unapproved font families in `font-family:` declarations
  3. Bare `:focus` selectors in CSS/TSX (DESIGN.md section 5: interactive
     elements must use `:focus-visible`; `:focus-within` is a distinct
     pseudo-class and stays allowed)
  4. Unicode symbols/emojis (Unicode category S*, emoji planes) inside
     `<nav>`, `<button>`, and `<a>` element text in HTML/TSX (DESIGN.md
     section 5 iconography rule). Typographic punctuation (dashes, middle
     dot, curly quotes) is allowed; raw icon glyphs and emojis are not.

Approved fonts (DESIGN.md section 2): Inter, Geist, JetBrains Mono, Fira Code,
plus generic/system fallbacks (system-ui, ui-sans-serif, ui-monospace,
sans-serif, monospace).

Allowed raw-color files (generated mirrors + the token source itself):
  web/theme.css, docs/print-tokens-light.css, docs/print-tokens-dark.css,
  graphics/svg-palette.svg

Escape hatch: any line containing `lint-tokens:allow` is skipped (use sparingly;
prefer semantic tokens).

Usage:
  python3 scripts/lint-tokens.py [path ...]   # defaults to current directory

Exit code: 0 = clean, 1 = violations found.
"""
from __future__ import annotations

import re
import sys
import unicodedata
from pathlib import Path

SCAN_EXTS = {".html", ".css", ".tsx", ".svg"}
FOCUS_EXTS = {".css", ".tsx"}    # bare-:focus check scope (section 5 focus states)
MARKUP_EXTS = {".html", ".tsx"}  # nav/button/a glyph check scope (section 5 iconography)
SKIP_DIRS = {".git", "node_modules", "dist", "build", ".next", "out", "coverage", "vendor", ".venv"}

# Repo-relative files allowed to carry raw color values (all generated or the source of truth).
ALLOWLIST = {
    "web/theme.css",
    "docs/print-tokens-light.css",
    "docs/print-tokens-dark.css",
    "graphics/svg-palette.svg",
}

APPROVED_FONTS = {
    "inter", "geist", "jetbrains mono", "fira code",
    "system-ui", "ui-sans-serif", "ui-monospace", "sans-serif", "monospace",
}

# Hex color literal. The trailing lookahead rejects identifier continuations so
# ID selectors like `#add-open`, `#face{`, or `#fade-menu` are not mistaken for
# 3-digit hex colors; a real color is only ever followed by `;`, `}`, `)`, `,`,
# whitespace, or end-of-value — never a word char, hyphen, or `{`.
HEX_RE = re.compile(r"(?<![\w&])#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})(?![\w\-{])")
FUNC_RE = re.compile(r"\b(rgba?|hsla?)\s*\(")
FONT_DECL_RE = re.compile(r"(?i)font-family\s*:\s*([^;\"'<>}]+)")
FONT_NAME_RE = re.compile(r'"([^"]+)"|\'([^\']+)\'|([A-Za-z][A-Za-z0-9 _-]*)')


def iter_files(roots: list[Path]):
    seen: set[Path] = set()
    for root in roots:
        if root.is_file():
            candidates = [root]
        else:
            candidates = sorted(p for p in root.rglob("*") if p.is_file())
        for path in candidates:
            if path.suffix.lower() not in SCAN_EXTS:
                continue
            if any(part in SKIP_DIRS for part in path.parts):
                continue
            resolved = path.resolve()
            if resolved in seen:
                continue
            seen.add(resolved)
            yield path


def rel_key(path: Path, roots: list[Path]) -> str:
    for root in roots:
        base = root if root.is_dir() else root.parent
        try:
            return path.resolve().relative_to(base.resolve()).as_posix()
        except ValueError:
            continue
    return path.name


def check_font_families(line: str) -> list[str]:
    findings = []
    for m in FONT_DECL_RE.finditer(line):
        for fm in FONT_NAME_RE.finditer(m.group(1)):
            raw = fm.group(1) or fm.group(2) or fm.group(3) or ""
            name = raw.strip().strip("\"'").lower()
            if not name or name in ("none", "inherit", "unset"):
                continue
            if name not in APPROVED_FONTS:
                findings.append("unapproved font family %r" % raw.strip())
    return findings


# --- Section 5 checks: bare :focus selectors and markup glyphs -------------

BARE_FOCUS_RE = re.compile(r":focus(?!-visible)(?!-within)")
MARKUP_ELEMENT_RE = re.compile(r"<(nav|button|a)(?=[\s/>])", re.IGNORECASE)
TAG_RE = re.compile(r"<[^>]*>")
COMMENT_RE = re.compile(r"<!--.*?-->|{\s*/\*.*?\*/\s*}", re.DOTALL)


def check_bare_focus(lineno: int, line: str) -> list[str]:
    """Flag bare `:focus` selectors; `:focus-visible`/`:focus-within` are OK."""
    if "lint-tokens:allow" in line:
        return []
    if BARE_FOCUS_RE.search(line):
        return [
            "%d: bare :focus selector — use :focus-visible (DESIGN.md section 5)"
            % lineno
        ]
    return []


def forbidden_glyph(char: str) -> bool:
    """True for Unicode symbols/emojis; typographic punctuation is allowed."""
    cp = ord(char)
    if cp == 0x20E3 or 0x1F000 <= cp <= 0x1FAFF:  # keycap emoji, emoji planes
        return True
    return unicodedata.category(char).startswith("S")


def iter_markup_spans(text: str) -> list[tuple[int, int, str]]:
    """Outermost <nav>/<button>/<a> spans as (start, end, tag); nested ones drop."""
    spans = []
    for m in MARKUP_ELEMENT_RE.finditer(text):
        tag = m.group(1).lower()
        open_end = text.find(">", m.start())
        if open_end == -1 or text[open_end - 1] == "/":
            continue  # unterminated or self-closing: no text content
        close = text.lower().find("</%s>" % tag, open_end)
        if close == -1:
            continue
        spans.append((m.start(), close + len(tag) + 3, tag))
    spans.sort(key=lambda s: (s[0], -s[1]))
    outer: list[tuple[int, int, str]] = []
    last_end = -1
    for span in spans:
        if span[0] >= last_end:
            outer.append(span)
            last_end = span[1]
    return outer


def check_markup_glyphs(text: str) -> list[str]:
    """Flag Unicode symbols/emojis inside nav/button/a element text."""
    findings = []
    lines = text.splitlines()
    for start, end, tag in iter_markup_spans(text):
        content = COMMENT_RE.sub(" ", text[start:end])
        content = TAG_RE.sub(" ", content)  # drop tags and their attributes
        lineno = text.count("\n", 0, start) + 1
        for char in content:
            if char == "\n":
                lineno += 1
                continue
            if not forbidden_glyph(char):
                continue
            if "lint-tokens:allow" in (lines[lineno - 1] if lineno <= len(lines) else ""):
                continue
            findings.append(
                "%d: forbidden Unicode symbol %r (U+%04X) in <%s> element"
                % (lineno, char, ord(char), tag)
            )
    return findings


def lint_file(path: Path, root_hint: Path | None) -> list[str]:
    findings: list[str] = []
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        return ["unreadable: %s" % exc]
    ext = path.suffix.lower()
    for lineno, line in enumerate(text.splitlines(), start=1):
        if "lint-tokens:allow" in line:
            continue
        for m in HEX_RE.finditer(line):
            findings.append("%d: hardcoded hex color %s" % (lineno, m.group(0)))
        for m in FUNC_RE.finditer(line):
            findings.append("%d: hardcoded %s() color function" % (lineno, m.group(1)))
        findings.extend("%d: %s" % (lineno, f) for f in check_font_families(line))
        if ext in FOCUS_EXTS:
            findings.extend(check_bare_focus(lineno, line))
    if ext in MARKUP_EXTS:
        findings.extend(check_markup_glyphs(text))
    return findings


def main(argv: list[str]) -> int:
    roots = [Path(a) for a in argv] if argv else [Path.cwd()]
    for root in roots:
        if not root.exists():
            print("error: path does not exist: %s" % root, file=sys.stderr)
            return 1

    # Resolve allowlist relative to this script's repo when scanning inside it,
    # otherwise allowlist by basename match within the scanned tree.
    repo_root = Path(__file__).resolve().parent.parent
    violations = 0
    scanned = 0
    for path in iter_files(roots):
        scanned += 1
        key = rel_key(path, roots)
        try:
            repo_rel = path.resolve().relative_to(repo_root).as_posix()
        except ValueError:
            repo_rel = None
        if key in ALLOWLIST or (repo_rel and repo_rel in ALLOWLIST):
            continue
        found = lint_file(path, repo_root)
        if found:
            violations += len(found)
            print("%s" % path)
            for f in found:
                print("  %s" % f)

    print("\n%d file(s) scanned, %d violation(s)%s"
          % (scanned, violations, "" if violations == 0 else " — fix before shipping"))
    return 1 if violations else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

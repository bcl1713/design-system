#!/usr/bin/env python3
"""Nocturne token linter — deterministic, zero dependencies.

Scans HTML, CSS, TSX, and SVG files and flags:
  1. Hardcoded color literals: #hex (3-8 digits), rgb()/rgba()/hsl()/hsla()
  2. Unapproved font families in `font-family:` declarations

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
from pathlib import Path

SCAN_EXTS = {".html", ".css", ".tsx", ".svg"}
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

HEX_RE = re.compile(r"(?<![\w&])#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})(?![0-9a-fA-F])")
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


def lint_file(path: Path, root_hint: Path | None) -> list[str]:
    findings: list[str] = []
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        return ["unreadable: %s" % exc]
    for lineno, line in enumerate(text.splitlines(), start=1):
        if "lint-tokens:allow" in line:
            continue
        for m in HEX_RE.finditer(line):
            findings.append("%d: hardcoded hex color %s" % (lineno, m.group(0)))
        for m in FUNC_RE.finditer(line):
            findings.append("%d: hardcoded %s() color function" % (lineno, m.group(1)))
        findings.extend("%d: %s" % (lineno, f) for f in check_font_families(line))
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

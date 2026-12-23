#!/usr/bin/env bash
# Nocturne propagation — bump @bcl/design-system and rebuild downstream repos in one pass.
#
# Usage:
#   scripts/propagate.sh [--check] [--manifest FILE | repo-dir ...]
#     --check verifies mirrors without writes and skips dependency repos.
#     With no args, reads repo paths (one per line) from
#     <design-system-root>/.design-system-repos  (see .design-system-repos.example)
#
# Env overrides:
#   DESIGN_SYSTEM_REF   git ref to pin            (default: main)
#   DESIGN_SYSTEM_PKG   package spec              (default: github:bcl1713/design-system)
#                         e.g. a local remote: DESIGN_SYSTEM_PKG=file:///srv/git/design-system
#   PROPAGATE_SKIP_INSTALL=1   only bump deps + lint + build-assumptions, skip package manager install
#
# Per repo it: bumps the dependency spec, installs, builds (if a build script
# exists), and runs scripts/lint-tokens.py. Prints a summary; exits 1 if any
# repo failed.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(dirname "$SCRIPT_DIR")"
REF="${DESIGN_SYSTEM_REF:-main}"
PKG="${DESIGN_SYSTEM_PKG:-github:bcl1713/design-system}"
SPEC="${PKG}#${REF}"

declare -a REPOS=()
CHECK=()
if [[ ${1:-} == --check ]]; then
  CHECK=(--check)
  shift
fi
if [[ $# == 0 || $1 == --manifest ]]; then
  manifest="$ROOT/.design-system-repos"
  if (( $# )); then
    if [[ $# != 2 || -z ${2:-} || ${2:-} == -* ]]; then
      echo "usage: propagate.sh [--check] --manifest FILE" >&2
      exit 2
    fi
    manifest="$2"
  fi
  if [[ ! -f $manifest || ! -r $manifest ]]; then
    echo "manifest must be a readable regular file: $manifest" >&2
    exit 2
  fi
  while IFS= read -r line || [[ -n $line ]]; do
    [[ $line =~ ^[[:space:]]*(#|$) ]] || REPOS+=("$line")
  done < "$manifest"
else
  for arg in "$@"; do
    if [[ $arg == -* ]]; then
      echo "unexpected option $arg (place --check before targets)" >&2
      exit 2
    fi
  done
  REPOS=("$@")
fi

pick_manager() {
  local dir="$1"
  if [ -f "$dir/pnpm-lock.yaml" ] && command -v pnpm >/dev/null 2>&1; then echo pnpm
  elif [ -f "$dir/bun.lockb" ] || [ -f "$dir/bun.lock" ]; then echo bun
  elif [ -f "$dir/yarn.lock" ] && command -v yarn >/dev/null 2>&1; then echo yarn
  else echo npm
  fi
}

declare -a FAILED=()
declare -a SKIPPED=()

for repo in "${REPOS[@]}"; do
  if [[ $repo =~ ^[[:space:]]*vendor: ]]; then
    if [[ $repo =~ ^[[:space:]]*vendor:(plain|mission|workmap|backstory)[[:space:]]+(.+)$ ]]; then
      python3 -B "$SCRIPT_DIR/vendor-nocturne.py" "${CHECK[@]}" \
        "${BASH_REMATCH[1]}" -- "${BASH_REMATCH[2]}" || FAILED+=("$repo")
    else
      echo "invalid vendor entry: $repo" >&2
      FAILED+=("$repo")
    fi
    continue
  fi
  if (( ${#CHECK[@]} )); then
    echo "SKIP  $repo (dependency repo, mirror check only)"
    SKIPPED+=("$repo")
    continue
  fi
  # Resolve to an absolute path.
  if [ ! -d "$repo" ]; then
    echo "SKIP  $repo (not a directory)"
    SKIPPED+=("$repo")
    continue
  fi
  repo="$(cd "$repo" && pwd)"

  if [ ! -f "$repo/package.json" ]; then
    echo "SKIP  $repo (no package.json)"
    SKIPPED+=("$repo")
    continue
  fi

  if ! grep -q '"@bcl/design-system"' "$repo/package.json"; then
    echo "SKIP  $repo (@bcl/design-system not yet a dependency — migrate it first)"
    SKIPPED+=("$repo")
    continue
  fi

  echo "== $repo"
  manager="$(pick_manager "$repo")"
  status=0

  # 1. Bump the dependency spec (dependencies, and devDependencies if present there).
  (cd "$repo" && npm pkg set "dependencies.@bcl/design-system=$SPEC") || status=1
  if grep -q '"@bcl/design-system"' "$repo/package.json" \
     && node -e 'const p=require(process.argv[1]); process.exit(p.devDependencies && "@bcl/design-system" in p.devDependencies ? 0 : 1)' "$repo/package.json" 2>/dev/null; then
    (cd "$repo" && npm pkg set "devDependencies.@bcl/design-system=$SPEC") || status=1
  fi

  # 2. Install.
  if [ "${PROPAGATE_SKIP_INSTALL:-0}" != "1" ]; then
    echo "   install: $manager"
    case "$manager" in
      pnpm) (cd "$repo" && pnpm install) || status=1 ;;
      bun)  (cd "$repo" && bun install)  || status=1 ;;
      yarn) (cd "$repo" && yarn install) || status=1 ;;
      npm)  (cd "$repo" && npm install)  || status=1 ;;
    esac
  fi

  # 3. Build if the repo defines one.
  if node -e 'const p=require(process.argv[1]); process.exit(p.scripts && p.scripts.build ? 0 : 1)' "$repo/package.json" 2>/dev/null; then
    echo "   build: $manager run build"
    case "$manager" in
      pnpm) (cd "$repo" && pnpm run build) || status=1 ;;
      bun)  (cd "$repo" && bun run build)  || status=1 ;;
      yarn) (cd "$repo" && yarn build)     || status=1 ;;
      npm)  (cd "$repo" && npm run build)  || status=1 ;;
    esac
  fi

  # 4. Token lint.
  echo "   lint: lint-tokens.py"
  python3 "$ROOT/scripts/lint-tokens.py" "$repo" || status=1

  if [ "$status" -eq 0 ]; then
    echo "   OK"
  else
    echo "   FAILED"
    FAILED+=("$repo")
  fi
done

echo
echo "Summary: ${#REPOS[@]} target(s), ${#FAILED[@]} failed, ${#SKIPPED[@]} skipped"
if [ "${#FAILED[@]}" -gt 0 ]; then
  printf '  failed: %s\n' "${FAILED[@]}"
  exit 1
fi

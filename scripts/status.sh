#!/usr/bin/env bash
# Resumen de estado: `git status -sb` y último commit del paraguas y de cada submodule.
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

show() {
  local label="$1" dir="$2"
  echo "==> $label"
  if ! git -C "$dir" rev-parse --git-dir >/dev/null 2>&1; then
    echo "  (no inicializado: git submodule update --init --recursive)"
    echo
    return
  fi
  git -C "$dir" status -sb | sed 's/^/  /'
  echo "  último commit: $(git -C "$dir" log -1 --format='%h %s (%cr)' 2>/dev/null || echo 'sin commits')"
  echo
}

show "urea-platform" "$ROOT"
show "front" "$ROOT/front"
show "back" "$ROOT/back"

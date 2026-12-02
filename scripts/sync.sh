#!/usr/bin/env bash
# Pone cada submodule en su rama main y la actualiza (fast-forward only).
# Evita el detached HEAD que deja `git clone --recurse-submodules`.
# Si un submodule tiene cambios sin commitear, avisa y no lo toca.
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SUBMODULES=(front back)
BRANCH=main

cd "$ROOT" || exit 1

# Asegura que los submodules estén inicializados (no cambia commits ya checkouteados).
git submodule update --init >/dev/null 2>&1 || true

failed=0
for sm in "${SUBMODULES[@]}"; do
  echo "==> $sm"
  if ! git -C "$sm" rev-parse --git-dir >/dev/null 2>&1; then
    echo "  ERROR: '$sm' no está inicializado. Ejecuta: git submodule update --init --recursive" >&2
    failed=1
    continue
  fi
  if [ -n "$(git -C "$sm" status --porcelain)" ]; then
    echo "  AVISO: '$sm' tiene cambios sin commitear. No se toca; haz commit o stash y reintenta." >&2
    continue
  fi
  if git -C "$sm" checkout "$BRANCH" && git -C "$sm" pull --ff-only; then
    echo "  OK: $sm en $BRANCH -> $(git -C "$sm" rev-parse --short HEAD)"
  else
    echo "  ERROR: no se pudo actualizar '$sm' (¿commits locales divergentes con origin/$BRANCH?)." >&2
    failed=1
  fi
done

exit "$failed"

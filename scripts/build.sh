#!/usr/bin/env bash
# Compila back y luego front. Si back aún no tiene build, avisa y continúa.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

build_back() {
  local dir="$ROOT/back"
  echo "==> back"
  if [ -f "$dir/package.json" ]; then
    (cd "$dir" && npm ci && npm run build --if-present)
  elif [ -f "$dir/pom.xml" ]; then
    (cd "$dir" && mvn -B package)
  elif [ -f "$dir/build.gradle" ] || [ -f "$dir/build.gradle.kts" ]; then
    (cd "$dir" && ./gradlew build)
  elif [ -f "$dir/go.mod" ]; then
    (cd "$dir" && go build ./cmd/... ./internal/...)
  elif [ -f "$dir/Cargo.toml" ]; then
    (cd "$dir" && cargo build)
  else
    echo "  AVISO: back no tiene build todavía (no hay package.json, pom.xml, build.gradle, go.mod ni Cargo.toml). Se omite." >&2
  fi
}

build_front() {
  local dir="$ROOT/front"
  echo "==> front"
  if [ ! -f "$dir/package.json" ]; then
    echo "  ERROR: front/package.json no existe. Ejecuta: git submodule update --init --recursive" >&2
    return 1
  fi
  local major
  major="$(node -p 'process.versions.node.split(".")[0]')"
  if [ "$major" -lt 22 ]; then
    echo "  ERROR: front requiere Node >= 22 (detectado: $(node -v))." >&2
    return 1
  fi
  (cd "$dir" && npm ci && npm run build)
}

case "${1:-all}" in
  back) build_back ;;
  front) build_front ;;
  all) build_back; build_front ;;
  *) echo "Uso: $0 [all|back|front]" >&2; exit 2 ;;
esac

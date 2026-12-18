#!/bin/sh
# The product Xu compiler owns the backend; this repository owns the evaluator.
set -eu
SITE_ROOT=$(CDPATH= cd -- "$(dirname "$0")/.." && pwd -P)
SDK_PATH="${XU_ROOT:-$SITE_ROOT/../xu}"
HAS_CUSTOM_OUT=0
for arg in "$@"; do
  case "$arg" in
    --out|--out=*) HAS_CUSTOM_OUT=1 ;;
  esac
done
set -- --sdk "$SDK_PATH" "$@"
if [ -n "${XU_BIN:-}" ]; then
  set -- --compiler "$XU_BIN" "$@"
fi
python3 "$SITE_ROOT/scripts/build-typed-playground.py" "$@"
if [ "$HAS_CUSTOM_OUT" -eq 0 ]; then
  NEXUS_PATH="${NEXUS_ROOT:-}"
  if [ -z "$NEXUS_PATH" ]; then
    if [ -f "$SITE_ROOT/build/nexus/xu.xun" ]; then
      NEXUS_PATH="$SITE_ROOT/build/nexus"
    else
      NEXUS_PATH="$SITE_ROOT/../nexus"
    fi
  fi
  if [ -n "${XU_BIN:-}" ]; then
    python3 "$SITE_ROOT/scripts/build-mascot-wasm.py" --sdk "$SDK_PATH" --compiler "$XU_BIN" --nexus "$NEXUS_PATH"
  else
    python3 "$SITE_ROOT/scripts/build-mascot-wasm.py" --sdk "$SDK_PATH" --nexus "$NEXUS_PATH"
  fi
fi

#!/usr/bin/env bash
set -euo pipefail
HERE=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
SRC=$(git -C "$HERE" rev-parse --show-toplevel)
ROOT=${XC3_CLOUD_ENV:-$SRC/.xc3-cloud}
# A single committed source snapshot for all checks. Avoid different versions or undisclosed local files.
[[ -z $(git -C "$SRC" status --porcelain) ]] || { echo 'Commit or isolate changes before running snapshot checks.' >&2; exit 2; }
SHA=$(git -C "$SRC" rev-parse HEAD)
OUT="$ROOT/build/check-$SHA"
mkdir -p "$OUT" "$ROOT/logs" "$ROOT/cache/npm"
exec > >(tee "$ROOT/logs/check-$SHA.log") 2>&1
export PATH="$ROOT/.venv/bin:$ROOT/rust/bin:$PATH"
export PYTHONDONTWRITEBYTECODE=1
printf 'Commit: %s\n' "$SHA"
cd -- "$SRC"
python tools/ci/check_no_game_data.py
git diff --check HEAD~1...HEAD
python -m unittest discover -s tools/tests -p 'test_*.py' -v
cmake -S "$HERE/portable" -B "$OUT/hdr" -G Ninja -DCMAKE_BUILD_TYPE=Release -DXC3_SOURCE="$SRC"
cmake --build "$OUT/hdr" --parallel 4
ctest --test-dir "$OUT/hdr" --verbose --output-on-failure
# These original Rust modules are standalone; no WebKit/Windows runtime required.
mkdir -p "$OUT/rust"
for module in ini cpu; do
  rustc --edition 2021 --test "$SRC/launcher/src-tauri/src/$module.rs" -o "$OUT/rust/$module-tests"
  "$OUT/rust/$module-tests"
done
# Copy ONLY the committed launcher source; keep dependency cache and all build results outside the repo.
mkdir -p "$OUT/launcher-source"
git archive "$SHA" launcher | tar -x -C "$OUT/launcher-source"
cd -- "$OUT/launcher-source/launcher"
npm ci --ignore-scripts --no-audit --no-fund --cache "$ROOT/cache/npm" --prefer-offline
npm run build
test -s dist/index.html
printf '\nPASS: source guard, Python tests, portable HDR cases, standalone Rust INI/CPU tests, launcher frontend build.\n'
printf 'NOT RUN: Windows runtime, complete Rust/Tauri backend, game boot and GPU acceptance.\n'

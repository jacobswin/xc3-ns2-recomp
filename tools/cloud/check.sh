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
cmake -S "$HERE/portable" -B "$OUT/hdr" -G Ninja -DCMAKE_BUILD_TYPE=Release -DXC3_SOURCE="$SRC" \
  -DSDL3_DIR="${XC3_SDL3_DIR:-}"
cmake --build "$OUT/hdr" --parallel 4
ctest --test-dir "$OUT/hdr" --verbose --output-on-failure
# Includes the original INI/CPU cases and the real setup, dump and settings modules.
export CARGO_HOME="$ROOT/cache/cargo"
cargo test --locked --offline --manifest-path "$HERE/launcher/Cargo.toml" --target-dir "$OUT/rust" --lib
# Copy ONLY the committed launcher source; keep dependency cache and all build results outside the repo.
mkdir -p "$OUT/launcher-source"
git archive "$SHA" launcher | tar -x -C "$OUT/launcher-source"
cd -- "$OUT/launcher-source/launcher"
npm ci --ignore-scripts --no-audit --no-fund --cache "$ROOT/cache/npm" --offline
npm test
npm run build
test -s dist/index.html
printf '\nPASS: source guard, Python tests, HDR, paced audio, pad mapping, orientation, hints and pad selection, portable Rust launcher tests, frontend tests and build.\n'
printf 'NOT RUN: Windows runtime, complete Rust/Tauri backend, game boot and GPU acceptance.\n'

#!/usr/bin/env bash
# Reproducible source-only Linux cloud toolchain; no game files, no system writes.
set -euo pipefail
HERE=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
SRC=$(git -C "$HERE" rev-parse --show-toplevel)
export XC3_CLOUD_ENV=${XC3_CLOUD_ENV:-$SRC/.xc3-cloud}
ROOT="$XC3_CLOUD_ENV"
mkdir -p "$ROOT"/{cache/wheels,logs,build}
PYTHON=${PYTHON:-python3}
"$PYTHON" -c 'import sys; assert sys.version_info[:2] == (3,12), "Select Python 3.12 in the Cloud image"'
[[ -x "$ROOT/.venv/bin/python" ]] || "$PYTHON" -m venv "$ROOT/.venv"
PY="$ROOT/.venv/bin/python"
# Cache verified wheels if missing, or restore an existing cache without network.
if ! "$PY" -m pip install --no-index --find-links="$ROOT/cache/wheels" --require-hashes -r "$HERE/requirements-hashed.txt"; then
  "$PY" -m pip download --only-binary=:all: --require-hashes --no-deps -r "$HERE/requirements-hashed.txt" -d "$ROOT/cache/wheels"
  "$PY" -m pip install --no-index --find-links="$ROOT/cache/wheels" --require-hashes -r "$HERE/requirements-hashed.txt"
fi
"$PY" -m pip check
"$PY" -c 'import capstone,lz4.block,zstandard,unicorn; from importlib.metadata import version; assert version("capstone") == "5.0.9"'
"$ROOT/.venv/bin/cmake" --version | head -n1
"$ROOT/.venv/bin/ninja" --version
[[ -x "$ROOT/rust/bin/rustc" && -x "$ROOT/rust/bin/cargo" && -x "$ROOT/rust/bin/rustfmt" ]] || "$PYTHON" "$HERE/install-rust.py"
"$ROOT/rust/bin/rustc" --version
"$ROOT/rust/bin/cargo" --version
node --version
npm --version
g++ --version | head -n1
git --version

# Populate the portable launcher test cache, using the same serde versions as Tauri.
export PATH="$ROOT/rust/bin:$PATH"
export CARGO_HOME="$ROOT/cache/cargo"
cargo fetch --locked --manifest-path "$HERE/launcher/Cargo.toml"

# Resolve locked frontend dependencies during setup, while network is available.
(cd "$SRC/launcher" && npm ci --ignore-scripts --no-audit --no-fund --cache "$ROOT/cache/npm" --prefer-offline)

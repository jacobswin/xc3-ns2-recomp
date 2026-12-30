# Source in a Bash session, not globally.
XC3_CLOUD_ENV=${XC3_CLOUD_ENV:-$(git -C "$(dirname -- "${BASH_SOURCE[0]}")" rev-parse --show-toplevel)/.xc3-cloud}
export XC3_CLOUD_ENV
export PATH="$XC3_CLOUD_ENV/rust/bin:$XC3_CLOUD_ENV/.venv/bin:$PATH"
export CARGO_HOME="$XC3_CLOUD_ENV/cache/cargo"
export PIP_CACHE_DIR="$XC3_CLOUD_ENV/cache/pip"
export npm_config_cache="$XC3_CLOUD_ENV/cache/npm"
export PYTHONDONTWRITEBYTECODE=1

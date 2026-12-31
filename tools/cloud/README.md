# Cloud development (source only)

Use a Linux x86-64 Codex Cloud environment with Python 3.12, Node.js 22.12+ or 24, Git and a C++20 compiler. Set the setup script to `bash tools/cloud/bootstrap.sh` and run `bash tools/cloud/check.sh` after committing changes to an isolated branch. To activate tools in a shell, `source tools/cloud/activate.sh`.

The setup uses project-local, ignored `.xc3-cloud/` and validated wheels and Rust release archives. It does not need secrets or game data. Internet access is needed for initial setup only (PyPI, static.rust-lang.org, index.crates.io, static.crates.io, registry.npmjs.org); cached dependencies are reused. Checks include Python, HDR arithmetic, active controller selection, portable Rust launcher modules, Node frontend tests and the Vite build. No game-specific assets, generated game code, keys, saves, shaders or runtime outputs may be uploaded. Preserve the upstream license and source attribution. The actual Windows-only runtime and complete Tauri backend must pass the existing Windows CI and then acceptance on Windows hardware. The checks use offline Cargo and npm caches. Keep the portable Cargo.lock aligned with launcher/src-tauri/Cargo.lock when updating serde. Cloud checks are not evidence of successful gameplay.

See [P0 validation](../../docs/P0-VALIDATION.md) for the Windows gates and the separate, local-only hardware procedure.

The portable C++ runner also executes svc_audio_paced (the real queue with a controlled clock and logging stubs), play_pad, play_orient and play_hints. The separate pad_selection executable checks the custom input bridge, including held controls and raw fallback. Run `python tools/cloud/launcher_smoke.py` after `npm --prefix launcher run build` in an environment with Python Playwright and Chromium for a separate offline UI smoke test. The browser intercepts requests locally and uses synthetic Tauri responses. It does not exercise Windows IPC or real devices.

### Optional SDL3 input suites

After the standard bootstrap, run the following from the repo root. The extra bootstrap verifies the same SDL3 tarball as the Windows runtime and builds a local headless library. It needs curl, tar and access to the official SDL GitHub release on the first run. Both suites then run offline in the same snapshot as the base checks.

```bash
bash tools/cloud/bootstrap-sdl.sh
source tools/cloud/activate.sh
export XC3_SDL3_DIR="$XC3_CLOUD_ENV/cache/sdl3-3.4.18/build"
bash tools/cloud/check.sh
```

The optional groups cover the settings parser and migrations (`play_config`) and the timestamp-driven input engine (`play_engine`). Physical controllers and the Windows overlay still require separate validation.

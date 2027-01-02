# Xenoblade Chronicles 3 Recomp launcher

Tauri 2 launcher for the Xenoblade Chronicles 3 (Nintendo Switch 2 Edition) static recompilation. It ships no game
files and never writes to your .nup. It unpacks your own `.nup` into the install folder (`nup_dump/`), runs the setup engine
(`xc3_setup.py`) on your PC, and starts `xc3_boot.exe` with the game's `game/romfs` and `game/dlc` folders.

- Build: `npm install`, then `npm run tauri build -- --no-bundle`; the exe is `src-tauri/target/release/xc3-launcher.exe`.
- Development: `npm run tauri dev`; `cargo test` in `src-tauri` runs the unit tests.
- Setup state is read from `<install>/setup/status.json`, so a paused setup continues where it stopped. The full log is `setup.log`
  in the same folder.
- Settings edit `nxrt.ini` in the install folder (graphics, upscaler, frame rate); `launch.env` is read at Play.
- Edit the original vector mark in `icon/xc3.svg` and run `npm run icons` from `launcher/`. Tauri generates the native window and EXE icons. The sidebar and favicon reuse the bundled 256 px PNG. Verify with `npm run icons -- --check`.

### Launcher artwork

The bundled image (`src/assets/daybreak.webp`) is an AI-generated landscape created for this project. The launcher uses no official artwork, game screenshots or remote image sources. The default is embedded in the frontend and works offline.

Choose **Launcher → Choose image** to change the Home artwork and the window background. JPG, PNG and WebP are supported up to 16 MiB and 40 megapixels. The launcher saves a resized JPEG copy (up to 2048 pixels on the longer side) immediately, without the source path or metadata. The copy lives beside `launcher.json` as `wallpaper.jpg.b64`, including under `work/launcher` in isolated installs. **Restore default** removes only the saved copy. No image is uploaded.

### F1 menu language

New installations follow the launcher's resolved display language at game start. The launcher defaults to the
system display language. The F1 header and **Overlay → Menu language** let you switch immediately, including
back to **Follow launcher**. The detailed performance HUD follows F1. Game text and voice settings stay independent.

The launcher also exposes this setting under **Language** after the game creates controls.ini.
The [fps] menu_lang preference accepts auto, en, zh-CN, zh-TW, ja, fr, pt, sv and de. Existing zh and english
values keep their previous meaning. Use auto to opt back into following the launcher. A standalone runtime
with no launcher language or an unsupported language falls back to English. External launcher packs do not
install fonts or translations in the runtime.

### Desktop navigation preview

The visual reference for navigation, installation choices and status cards is
[Cybermoon14's GPL launcher](https://github.com/Cybermoon14/xc3-ns2-recomp/tree/61540edb759d0c24bb4efbd3e7b58c49c361edce/launcher).
This implementation uses the existing Tauri commands, local landscape and XC3 mark. It imports no WPF source,
graphics or network services from that project. The new SVG monitor was drawn for this launcher. It displays
the browser’s standard connected-device layout and analog values, with raw indices for nonstandard mappings.
It does not write mappings, change the game’s input behavior or install drivers.

Graphics, Performance, Controls, Sound, Language and Launcher share one draft. Save commits the changed
fields across these categories. Revert discards that draft. Interface language and wallpaper still apply
immediately. Diagnostics opens the local logs, the game directory and the existing INI editor. The preview
branch displays its build revision and preview status separately from the release version used by the updater.

For offline verification, build with `npm ci` and `npm run build` here, then run these commands from the
repository root with Python Playwright and Chromium available.

```sh
python3 tools/cloud/launcher_smoke.py
python3 tools/cloud/launcher_workspace.py
python3 tools/cloud/portable_ui.py
```

The tests use synthetic IPC replies. Test actual WebView2 devices, file pickers and game launch on Windows separately.

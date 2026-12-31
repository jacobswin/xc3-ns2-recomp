# Xenoblade Chronicles 3 Recomp launcher

Tauri 2 launcher for the Xenoblade Chronicles 3 (Nintendo Switch 2 Edition) static recompilation. It ships no game
files and never writes to your .nup. It unpacks your own `.nup` into the install folder (`nup_dump/`), runs the setup engine
(`xc3_setup.py`) on your PC, and starts `xc3_boot.exe` with the game's `game/romfs` and `game/dlc` folders.

- Build: `npm install`, then `npm run tauri build -- --no-bundle`; the exe is `src-tauri/target/release/xc3-launcher.exe`.
- Development: `npm run tauri dev`; `cargo test` in `src-tauri` runs the unit tests.
- Setup state is read from `<install>/setup/status.json`, so a paused setup continues where it stopped. The full log is `setup.log`
  in the same folder.
- Settings edit `nxrt.ini` in the install folder (graphics, upscaler, frame rate); `launch.env` is read at Play.
- The icon is drawn by `icon/make_icon.py` (no outside artwork); `npx tauri icon icon/icon.png -o src-tauri/icons` makes the sizes.

### Launcher artwork

The bundled image (`src/assets/daybreak.webp`) is an AI-generated landscape created for this project. The launcher uses no official artwork, game screenshots or remote image sources. The default is embedded in the frontend and works offline.

Choose **Settings → Launcher → Choose image** to replace the Play and Setup artwork and the window background. JPG, PNG and WebP are supported up to 16 MiB and 40 megapixels. The launcher saves a resized JPEG copy (up to 2048 pixels on the longer side) immediately, without the source path or metadata. The copy lives beside `launcher.json` as `wallpaper.jpg.b64`, including under `work/launcher` in isolated installs. **Restore default** removes only the saved copy. No image is uploaded.

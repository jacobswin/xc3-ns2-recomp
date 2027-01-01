# Applying settings during play

This is a source review for 0.1.0-rc.1. Windows hardware measurements are still required.

| Where | Examples | When the change takes effect |
| --- | --- | --- |
| Launcher UI | Language and wallpaper | In the launcher on selection |
| Launcher game settings | Edits to nxrt.ini or controls.ini | Save while the game and Setup are idle. The next game process reads the files |
| F1 preview | Contrast, saturation, black level, gamma, picture presets | While editing. Revert restores the saved picture. Apply & Save persists it |
| F1 direct controls | Menu language and FPS overlay controls | The menu language updates immediately. The host receives overlay changes on its settings queue |
| F1 Apply & Save | Master volume, frame cap, pad and mouse settings, window mode, monitor, upscaler, sharpness and DLSS preset | Queued for the running host. Effective hardware modes depend on the current device and installed libraries |
| F1 Apply & Save with restart | Output resolution, ultrawide, 3D render quality, frame generation and mirror capture | Saved for the next start. Windowed size can change live and is separate from the output resolution |

Some F1 rows use “Live” for changes that require Apply & Save but do not require a restart. This can be
confusing next to sliders that preview immediately. In this candidate the visual treatment changes, and
the existing apply behavior stays intact.

## Implementation evidence

- In `launcher/src-tauri/src/main.rs`, `write_settings` calls `idle`, snapshots affected INI files and
  writes them through `settings::apply`. There is no launcher-to-running-game settings transport.
- In `third_party/fefw-recomp/runtime/src/gfx/play/play_ui.cpp`, compare `extras::set_picture_live`,
  `set_fps_live`, `apply_now` and `revert_to_saved`. They take different paths.
- In the adjacent `play.cpp`, `UiHost::apply` queues a snapshot. `apply_pending_settings` consumes it at
  an update boundary and calls the audio, display, input and graphics handlers. `apply_game3d_settings`
  distinguishes active upscaler updates from startup-only output and swapchain choices.

## Follow-up work

1. Label each option as preview, apply or restart. Check these labels against the handler in all languages.
2. Start with volume, the frame cap and picture controls. Send typed changes to the running process
   through a local user-scoped channel, validate bounds, and apply them on the existing queue. Confirm
   the accepted values before updating the launcher. Preserve unapplied F1 edits and allow cancellation.
3. Keep startup-only changes separate. Avoid concurrent INI writes. Check a closed game, two instances,
   rapid slider motion, disconnection, F1 and launcher conflicts and persistence across restart.
4. On Windows compare a preview slider, an applied audio setting and a restart-only output setting.
   Check what the display shows before Apply, after Apply and after a clean restart.

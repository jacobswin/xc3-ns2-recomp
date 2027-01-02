# Independent controller confirm preferences

The Launcher and F1 menu share `[prompts] menu_confirm` in the installation's
`controls.ini`. `[prompts] confirm` is the independent game preference.

| Setting | Auto on PlayStation | Auto on Xbox | Auto on Switch |
|---|---|---|---|
| Menu (Launcher/F1) | Cross confirms, Circle cancels | A confirms, B cancels | A confirms, B cancels |
| Game | Circle confirms, Cross cancels | A confirms, B cancels | Console layout |

Both accept `auto`, `south` and `east` (physical button positions).
Upgrade/install retains any explicitly saved legacy `confirm`; it does not
silently overwrite a player's saved mapping. Select Auto under Game confirm
to opt into the controller-specific defaults. The Switch game layout remains
positional even if a non-default game confirm preference is selected. Explicit
game remaps still take precedence and do not change the Launcher/F1 controls.
The physical menu navigation is independent of the game's icon style.

The Launcher saves the preference to controls.ini and refreshes navigation
after settings saves, focus changes, and returning from gameplay. F1 applies
and saves the same key. After leaving an overlay, controller input remains
captured until buttons and sticks return to neutral; then a new press is
delivered using the game mapping. Use the F1 key or configured menu chord
to open the overlay. Actual controller and game/GPU acceptance remain
necessary after automated testing.

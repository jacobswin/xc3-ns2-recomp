# Windows x64 portable package

Download **XC3-Recomp-0.1.0-Windows-x64.zip** from [v0.1.0](https://github.com/jacobswin/xc3-ns2-recomp/releases/tag/v0.1.0). The CI artifact is named XC3-Test-<revision>-Windows-x64.zip and has the same bytes. The shader tools and verification chunks are for CI only.

## Versions and updates

The first stable version is 0.1.0. Keep the version
in the Tauri configuration, Cargo and npm manifests and lockfiles identical. The package builder compares
these values and writes both version markers. The launcher sidebar, About and Updates show this version.
The short Git revision distinguishes source builds and is never compared as a version.

Portable installations make no automatic update request. Choose **Updates → Check now** in Windows with
PowerShell 7 installed. This checks public stable metadata only. Candidates recognize the matching final.
Open the GitHub button, verify the stable ZIP and extract it in a new folder. The checker never installs an
unsigned binary. The separate signed launcher replacement path still requires a matching trusted publisher.
Release ZIPs use the same bytes as the Windows CI artifact. Compare the SHA-256 before extracting.

See [live settings](LIVE-SETTINGS.md) for the current F1 behavior and the remaining launcher work.

## Headless shader recovery

For **0.1.0 (407e029)**, if the link step passed and shader setup stopped after about 120 seconds
with `Streamline presentCommon() was not observed`, keep the existing cache and saves. A zero
missing-block count can be normal on an upgrade. The old prefill read the player's DLSS settings,
then treated a Streamline presentation error as a failure when the offscreen pass ended.

1. Close the game and launcher. Place [XC3-Resume-Setup.cmd](../tools/run/XC3-Resume-Setup.cmd)
   beside the existing `xc3-launcher.exe` and run the script without elevation.
2. Choose **Setup → Resume**. Wait for completion. Close this launcher without playing.
3. Start `xc3-launcher.exe` normally. The script only sets temporary variables for that launcher
   session and its children. Regular setup may still update its own build files and cache.

The permanent fix applies these overrides only to the two offscreen children. To verify on Windows,
select DLSS or Auto with frame generation, use an isolated install requiring a prefill and confirm
the setup-only TAAU message. Check that normal Play still uses the saved choices. A cache hit
that skips prefill does not exercise this fix. Other errors, including a missing Vulkan loader,
require separate diagnosis. Never upload raw logs, game files, saves or shader data.

## Windows 11 test

1. Extract the whole ZIP to a fresh, short, writable local path such as `F:\XC3Test`. Leave the enclosed
   `XC3-Test-<short commit>` directory and `xc3-isolated.flag` intact. Keep the package separate from any existing
   installation and outside cloud sync. Allow approximately 60 GB free space, 16 GB RAM and a Vulkan 1.3 driver.
2. Run `xc3-launcher.exe`. Check the About version against `PAYLOAD-VERSION` and the short commit against
   the folder name. This package stores launcher settings under `work/launcher` and skips automatic update checks.
3. In Setup, pick your own unencrypted NS2 Edition 3.0.0 file or an already unpacked folder. The program
   `040074F013262001` and data add-on `010074F013263009` are required. Add-ons 1–4 are optional. The launcher
   starts Setup after a valid first selection. The input is read locally. No decryption, key entry or upload is required.
4. Allow extraction, local ARM64 translation, native compilation and linking, shader translation and warm-up to finish.
   After an interruption, reopen Setup to resume. Press Play when ready. Verify boot, scene rendering, audio, controls,
   F1, F10 and a second launch on the real PC.
5. For local diagnosis, PowerShell 7 can read the status from inside the test directory.

```powershell
pwsh -NoProfile -File .\Get-XC3Evidence.ps1
Get-Content -LiteralPath .\setup\status.json -Raw | ConvertFrom-Json | Select-Object -ExpandProperty steps
Get-Content -LiteralPath .\setup.log -Tail 30
```

When **Link the game** stops, keep the installation in place. The stage includes C++ compilation as well as
the final link. Exit code 1 alone does not identify the cause. Run the following with the updated checker.
If using an older test ZIP, download the checker separately and point `-Run` at the existing isolated test root.

```powershell
pwsh -NoProfile -File .\Get-XC3Evidence.ps1 -Run 'F:\XC3Test\XC3-Test-<commit>' -LinkOnly
```

This read-only mode also accepts a renamed directory when the isolation, payload and source markers match.
It reports the latest attempt and the previous recorded failure separately for the launcher and engine logs.
Only share the one-line JSON if needed. The category is a diagnostic hint. Missing entries and `Incomplete`
can indicate an active run or an interruption before status reporting. Do not restart a running setup.
For a confirmed memory error, try lowering parallel build jobs to 2 in the launcher before resuming.

Also inspect `setup/setup.log`, `setup/prefill.log` and `work/logs` locally when present. Keep archives, title data,
generated code, caches, keys, saves and raw logs off GitHub and cloud services. The package omits the optional pipeline
seed. Driver caches and title-specific results are produced on the local machine. Initial play may have additional stalls.

## Rebuilding the public tools

Use a fresh checkout of the commit in `SOURCE.txt`. The Windows jobs in `.github/workflows/check.yml` specify the
runner, tool versions, build order and acceptance checks. The shader job runs `python tools/ci/portable_deps.py shaders`.
The native job reads its `build/portable/shader-tools.zip`, runs `python tools/ci/stage_portable.py prepare`, builds
with `./tools/ci/windows-p0.ps1 -Stage Build -Portable` and runs `python tools/ci/stage_portable.py build`.
Compiler sources come from the tracked fefw-recomp tree plus the documented patches and profile in
`tools/lifter/stage-vendored.py`. Source URLs, checksums, notices and package manifests are in
`tools/ci/windows-portable.lock.json`, `tools/build/requirements-embed.txt` and the ZIP's `licenses/` directory.
The shader translator uses the original pinned commit through a mirror with a separately pinned archive digest.

CI verifies every archived file and extracts the actual ZIP. The isolated test uses a generated plaintext fixture,
seven tiny generated modules and standalone shader tests. It checks package imports, native linking and loading the
runtime DLL with the developer PATH removed. It skips game-dependent shader extraction and boot. Hardware and
real-input acceptance remain local. This workflow does not create releases or change stable branches.

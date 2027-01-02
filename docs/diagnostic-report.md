# Issue diagnostic report (launcher workspace)
In About, select **Start recording**, reproduce the issue (you may navigate to other pages), then return to About and select **Stop and preview**. This is an opt-in, in-memory session, erased by Discard or launcher exit. No raw log file, paths, process IDs, ROM hashes, screenshots, cache, save, or game data are read by this feature.

The report includes launcher version/short revision, platform, up to 64 sanitized setup/game state events, a literal SETUP_FAILED category and numeric game exit codes where available. GPU driver version and simplified frame time in milliseconds can be entered from personal observations (not automatic runtime telemetry). The form accepts optional user-written reproduction steps/expected behavior and removes common accidental secrets or paths; arbitrary personal text may still require manual review. The rendered JSON is exactly what is sent to the local file creation command; it only accepts a new .json destination and never overwrites an existing file.

The editable Markdown issue draft is also local; no request to GitHub, no automatic URL opening, clipboard write, upload or issue creation occurs. Users can edit, copy and submit themselves. Editing the input form invalidates the previous export until the preview is refreshed; refreshing regenerates the draft. Existing update checks, unrelated to diagnostics, remain governed by the launcher settings.

## Verification
Use `node --test launcher/tests/diagnostic-report.test.js` to test session lifecycle, strict projection, redaction, count and value limits, and local rendering. Native file dialog and hardware-specific observations require real Windows/Linux UI acceptance; no claim of automatic GPU/runtime metric collection is made.

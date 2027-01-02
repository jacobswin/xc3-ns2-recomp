# Incremental portable payload update (development milestone)

This is a manual, local Windows x64 portable-package upgrade, not the signed
launcher self-update and not a network delta download. It deliberately leaves
the existing signed-launcher policy unchanged. It does not publish a release,
start the game, fetch credentials or upload files.

## Launcher Updates page (recommended)

In a portable build that includes these tools, open **Updates** and choose **Choose
ZIP and preview**. Select a complete official stable ZIP downloaded from the
project release. The launcher reads the fixed public GitHub stable release
metadata (no local file/path is submitted), matches the unique official Windows
x64 ZIP by digest and length, and verifies the package version and each member
against the original portable manifest. Preview shows added, replaced and removed
managed files, preserved data and potential Setup stages. Unchanged files are not
staged or rewritten; only Setup can definitively determine which stages are stale.

Choose **Confirm upgrade and open PowerShell 7** after reviewing the preview.
This creates a separate sibling handoff folder using only manifest-verified
components of the currently installed generic Python runtime and updater. It
never executes the downloaded candidate itself or exits/kills the launcher.
A visible independent PowerShell 7 console asks you to close the launcher,
game and Setup, then type `YES`. It checks processes and all package hashes again
before apply, and displays the result and exact recovery/archival commands. Cancel
or close the console without entering YES to leave the installation unchanged.
Keep the handoff folder and journal until you accept the update. Do not start the
launcher/game during the transaction. If the console refuses because a process is
still open, close it and use the retry command printed there.

Choose **Preview transaction rollback** separately and confirm only if the
reported rollback is intended. The same external console handles rollback; the
current launcher never replaces its own files. When you accept the current version or successfully rolled-back result, choose
**Accept current version and archive previous transaction** on the Updates page.
This is read-only first and shows the transaction state. Only a committed or
rolled-back transaction, or a staging-only transaction with a durable initial
manifest and plan proving no installed managed files were changed, can be archived.
A prepared/unrecovered transaction or an unverifiable missing journal is blocked.
After a separate explicit confirmation, the updater locks and verifies the exact
previewed transaction and renames the sibling backup directory without deleting
anything. The page displays the retained backup path and confirms that the next
update can proceed. Standard Rollback no longer addresses an archived transaction.
The console ArchiveTransaction command remains available as a recovery alternative.
If a partial update prevents the launcher opening, use the original handoff
console/folder's rollback command. Public GitHub metadata/network failure causes
GUI verification to refuse, not to fall back to unsigned execution.

The previously published v0.1.0 does not contain this new UI; it can be upgraded
with the manual entry point below once a trusted stable candidate containing the
new updater exists. No actual successor release is created by development tests.

## Before updating

1. Close the launcher, setup process and game. Do not reopen them until the
   update or recovery has completed. Back up important saves and settings.
2. Download the official stable ZIP for this repository, obtain its SHA-256
   independently from the official release metadata, and compare it with
   PowerShell 7: `Get-FileHash -Algorithm SHA256 -LiteralPath $zip`.
   A digest establishes byte integrity, **not** an executable signature; only
   proceed if you trust the release publisher. Never execute an unverified ZIP.
3. Extract the verified new candidate to a separate directory, not on top of
   the install. Open PowerShell 7 in the extracted candidate. The old install
   needs the original SHA256SUMS, PAYLOAD-VERSION, SOURCE.txt and app/.payload.
   Manually modified/missing managed files or unmanaged collisions cause refusal.

## Commands

Preview (checks complete ZIP and installed packaged-file hashes; no writes):

~~~powershell
pwsh -NoProfile -File .\Update-XC3.ps1 -Install 'F:\XC3' -Bundle $zip -ExpectedSha256 $sha
~~~

Apply only after reading the preview:

~~~powershell
pwsh -NoProfile -File .\Update-XC3.ps1 -Install 'F:\XC3' -Bundle $zip -ExpectedSha256 $sha -Apply
~~~

Identical packaged files are not written. Only added, removed or changed
manifested generic files are staged and replaced. A same-volume sibling
transaction retains backups and a recovery journal. Low disk space, invalid ZIP
members, unknown root files, downgrades, case-only renames and reparse-point
paths fail closed. A concurrent updater mutation is refused. The PowerShell
entry point also refuses visible processes executing from the target directory;
this is not a substitute for closing the game and launcher yourself.

The generated executable, root runtime DLLs, root configuration, saves, shader
cache, game data, build tree, and setup manifest are not copied or removed by the
updater. The existing launcher's setup gate compares its stage fingerprints
against the new payload on next start; select **Finish upgrade** if requested.
That engine retains valid existing build work and selectively runs stale stages.
This update does not itself rebuild anything.

## Recovery

If a file replacement fails, the updater attempts to restore the original
packaged files. After an interruption or if you want to undo a successful
update, keep the candidate outside the target and run:

~~~powershell
pwsh -NoProfile -File .\Update-XC3.ps1 -Install 'F:\XC3' -Rollback
~~~

The journal and backup must remain intact. Recovery refuses to overwrite files
changed since the transaction; do not launch the game from a partially updated
installation. Rollback covers only the packaged payload, not independently
changed/generated data or any later Setup execution. Test and roll back before
running Setup if you need the prior generated executable to remain compatible.

After accepting the update/rollback, archive the transaction before the next
update using the page above or the manual command below. The backup is retained, not deleted:

~~~powershell
pwsh -NoProfile -File .\Update-XC3.ps1 -Install 'F:\XC3' -ArchiveTransaction
~~~

An archived backup needs deliberate manual handling; the standard Rollback
command applies to the current transaction only.


### Rollback acceptance: before and after Finish upgrade

**A transaction backup is not a complete installation snapshot.** If preserving the
ability to start the exact previous generated build matters, close the game,
launcher and Setup and make a consistent local snapshot before applying the new
package (at minimum: whole installation including version markers, generated
executable and DLLs, build outputs and install-manifest, shader caches and settings,
plus each independent profile's actual save directory, including external roots).
Verify the snapshot's file hashes and available disk space. Keep it local. A
payload rollback cannot restore generated outputs, nor undo a later game save
format migration or player progress. Do not replace a later save without the
player's authorization and a verified compatible copy.

Before Finish upgrade, payload rollback should restore the old PAYLOAD-VERSION,
app/.payload, SOURCE.txt and SHA256SUMS while the local generated program,
build manifest/cache and both save profiles remain byte-identical. The old
Setup gate should already see a consistent installation if it was healthy before.

After Finish upgrade, payload rollback restores those four old packaged markers
but leaves the **new** local generated program, root DLLs, build manifest and
shader cache in place. They may not boot the old payload safely. Do **not** start
Play until the old version's Setup reports complete; choose Finish upgrade when
requested, now using the restored old payload. Its real fingerprint checks
determine stale lift/link/shader phases. If old Setup cannot produce a healthy
installation, stop and recover the consistent pre-update snapshot instead of
manually copying an old DLL into a new executable or overwriting save data.
The rollback transaction itself does not perform that rebuild.

#### Acceptance checklist (real successor ZIP / physical machine still pending)

Run these checks first in a separate disposable installation or verified local
snapshot, never by experimenting on the only copy of a real save. Record
SHA-256 locally; never attach ROMs, keys, generated files, actual saves or raw logs.

- [ ] Start from an accepted old stable package with Setup complete. Record old
  PAYLOAD-VERSION, app/.payload, SOURCE.txt and SHA256SUMS, hash generated executable,
  root runtime DLLs, build/install-manifest.json, representative cache files and
  both independent profile saves; verify each profile selects its own save root.
- [ ] Verify the official successor stable ZIP's published SHA-256. Open Updates,
  select ZIP, review dry-run report, check all baseline hashes unchanged.
- [ ] Close game/launcher/Setup and confirm apply. Before doing Finish upgrade,
  verify newer packaged markers and unchanged local generated/cache/profile hashes.
  Confirm stale Setup is shown whenever the successor changes input fingerprints.
- [ ] Roll back **before** Finish upgrade. Verify all four old packaged markers
  and old generated/cache/profile hashes; old Setup reports healthy. On a real
  accepted build, launch each profile from this disposable snapshot and confirm it
  opens only its own expected game state; do not save over the baseline fixture.
- [ ] Archive the accepted rollback journal while retaining the backup; apply the
  official successor again, then run Finish upgrade. Confirm required stages finish
  and Setup is healthy. Verify package markers stay at the successor version and
  the two independent saves/settings remain unchanged by Setup itself.
- [ ] Roll back **after** Finish upgrade. Verify packaged markers return to old
  version while generated outputs, install-manifest and cache remain the newer
  bytes until rebuilt. Confirm the old Setup identifies mismatches and blocks
  Play when stale; the real game must not be launched before old Setup is complete.
- [ ] Re-run required Setup stages from the old payload. Confirm old payload and
  manifest are consistent, Setup ready, both profiles selectable and their saves
  still separate/compatible. For a real game build, test a disposable save copy;
  if incompatible, stop and recover the appropriate local snapshot instead.
- [ ] Keep the previous snapshot/transaction until both independently verified
  profiles and the actual game are accepted. Then archive only with explicit consent.

Automated evidence: tools/tests/test_portable_rollback_setup_boundary.py exercises
the actual updater CLI, real Setup manifest fingerprint gate (no mocked check)
and synthetic generated/cache artifacts with distinct Jacob/Rey-labelled dummy
save roots (one external). Both rollback boundaries, marker transitions and
profile/settings SHA-256 preservation are validated. Compilation and cache
generation are *simulated*, not execution of actual game code or the full real
Setup pipeline. Real successor package, launcher/Play acceptance and real save
format compatibility remain separate physical acceptance requirements.


## Validation and remaining work

The source test suite uses synthetic portable archives and files only. It
checks dry run, exact-digest validation, unchanged file timestamps, staged
replacement, rollback, simulated replacement failure and interruption, low
disk space, unsafe/ambiguous paths, version refusal, concurrent mutation,
untracked collisions and the PowerShell 7 command entry point on Windows.
No real installed game is needed or accessed.

Actual portable package build, authentic stable successor package and
real-device Setup/Play acceptance are pending. A smaller network download
would require independently authenticated delta assets and is not yet
implemented. The Updates page has mocked frontend, Rust policy and external PowerShell confirmation tests. Full authentic successor package and real Windowed UI/Setup/Play acceptance are still pending.

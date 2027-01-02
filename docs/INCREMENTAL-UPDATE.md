# Incremental portable payload update (development milestone)

This is a manual, local Windows x64 portable-package upgrade, not the signed
launcher self-update and not a network delta download. It deliberately leaves
the existing signed-launcher policy unchanged. It does not publish a release,
start the game, fetch credentials or upload files.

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
update. The backup is retained, not deleted:

~~~powershell
pwsh -NoProfile -File .\Update-XC3.ps1 -Install 'F:\XC3' -ArchiveTransaction
~~~

An archived backup needs deliberate manual handling; the standard Rollback
command applies to the current transaction only.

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
implemented. Launcher GUI integration remains a separate task.

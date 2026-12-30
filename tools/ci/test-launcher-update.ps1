# SPDX-License-Identifier: GPL-3.0-or-later
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/../../launcher/src-tauri/src/update.ps1"
$asset = @{ name=$assetName; digest='sha256:' + ('0' * 64); size=12 }
$r = @{ tag_name='v0.0.10'; assets=@($asset) }
if ((Select-LauncherAsset $r '0.0.9').version -ne '0.0.10') {throw 'upgrade'}
if (Select-LauncherAsset $r '0.0.10') { throw 'same' }
if (Select-LauncherAsset $r '0.1.0') { throw 'downgrade' }
$r.prerelease=$true
if (Select-LauncherAsset $r '0.0.9') {throw 'prerelease'}
$r.prerelease=$false
$r.tag_name='v0.1.0-beta'
if (Select-LauncherAsset $r '0.0.9') {throw 'tag'}
$r.tag_name='v0.1.0'
foreach ($bad in @('WrongFile','Digest','Size','Duplicate')) {
    $item = $asset.Clone()
    $r.assets = @($item)
    switch ($bad) {
        WrongFile {$item.name='runtime.zip'}
        Digest {$item.digest='bad'}
        Size {$item.size=0}
        Duplicate {$r.assets += $item}
    }
    try {Select-LauncherAsset $r '0.0.9'; throw 'accepted'} catch {if ($_.Exception.Message -eq 'accepted'){throw}}
}
$dir = New-Item -ItemType Directory ([IO.Path]::Combine([IO.Path]::GetTempPath(),[guid]::NewGuid().ToString()))
try {
    $exe = Join-Path $dir 'current'
    $stage = Join-Path $dir 'new'
    Set-Content $exe 'old'
    Set-Content $stage 'new'
    function Start-Process {throw 'simulated restart failure'}
    try {Install-LauncherFile $exe $stage; throw 'accepted'} catch {if ($_.Exception.Message -ne 'simulated restart failure'){throw}}
    if ((Get-Content $exe) -ne 'old') {throw 'rollback failed'}
} finally {Remove-Item -LiteralPath $dir.FullName -Recurse}
'Update selection and rollback passed'

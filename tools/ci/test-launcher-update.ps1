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
    $pe = Join-Path $dir 'fake.exe'
    $bytes = [byte[]]::new(512)
    $bytes[0]=0x4d; $bytes[1]=0x5a; $bytes[60]=64
    $bytes[64]=0x50; $bytes[65]=0x45
    $bytes[68]=0x64; $bytes[69]=0x86
    $bytes[86]=2; $bytes[88]=0x0b; $bytes[89]=2
    [IO.File]::WriteAllBytes($pe, $bytes)
    Assert-LauncherArchitecture $pe
    foreach ($offset in @(0,60,64,68,86,87,88)) {
        $bad = $bytes.Clone()
        $bad[$offset] = if ($offset -eq 86) {0} else {0xff}
        [IO.File]::WriteAllBytes($pe, $bad)
        try {Assert-LauncherArchitecture $pe; throw 'accepted'} catch {if ($_.Exception.Message -eq 'accepted'){throw}}
    }
    $exe = Join-Path $dir 'current'
    $stage = Join-Path $dir 'new'
    Set-Content $exe 'old'
    Set-Content $stage 'new'
    function Start-Process {throw 'simulated restart failure'}
    try {Install-LauncherFile $exe $stage; throw 'accepted'} catch {if ($_.Exception.Message -ne 'simulated restart failure'){throw}}
    if ((Get-Content $exe) -ne 'old') {throw 'rollback failed'}
    function Start-Process {
        $mock = [pscustomobject]@{ExitCode = $script:exitCode}
        $mock | Add-Member -MemberType ScriptMethod -Name WaitForExit -Value {return $true}
        return $mock
    }
    $script:exitCode = 1
    $stage = Join-Path $dir 'early'
    Set-Content $stage 'crashes'
    try {Install-LauncherFile $exe $stage; throw 'accepted'} catch {
        if ($_.Exception.Message -notlike 'Updated launcher exited during startup*') {throw}
    }
    if ((Get-Content $exe) -ne 'old') {throw 'early exit did not roll back'}
    $script:exitCode = 0
    Set-Content $stage 'normal'
    Install-LauncherFile $exe $stage
    if ((Get-Content $exe) -ne 'normal') {throw 'normal close rolled back'}
} finally {Remove-Item -LiteralPath $dir.FullName -Recurse}
'Update selection and rollback passed'

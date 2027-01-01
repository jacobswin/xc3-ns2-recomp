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
if ((Select-LauncherAsset $r '0.1.0-rc.1').version -cne '0.1.0') {throw 'candidate to matching final'}
if (Select-LauncherAsset $r '0.1.0') {throw 'already stable'}
if (Select-LauncherAsset $r '0.1.1-rc.1') {throw 'candidate downgrade'}
$r.draft=$true
if (Select-LauncherAsset $r '0.1.0-rc.1') {throw 'draft'}
$r.draft=$false
$r.tag_name='v0.1.0-rc.1'
if (Select-LauncherAsset $r '0.0.4') {throw 'stable to candidate'}
$r.tag_name='v0.10.0'
if ((Select-LauncherAsset $r '0.9.0').version -cne '0.10.0') {throw 'numeric minor version'}
$r.tag_name='v0.1.0'
foreach ($current in @('0.1','0.1.0-rc.01','0.1.0-rc.','0.1.0-rc.1-extra','0.01.0')) {
    try {Select-LauncherAsset $r $current; throw 'accepted'} catch {if ($_.Exception.Message -ne 'Invalid installed version.'){throw}}
}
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

# Exercise the same entry point used by Tauri. Never contact GitHub or execute a download in CI.
function Invoke-RestMethod {
    param($Uri,$Headers,$UserAgent,$TimeoutSec,$MaximumRedirection,[switch]$SkipHttpErrorCheck,$StatusCodeVariable)
    if ($Uri -cne 'https://api.github.com/repos/jacobswin/xc3-ns2-recomp/releases/latest' -or
        $Headers.Count -ne 1 -or !$Headers.Accept -or !$SkipHttpErrorCheck -or $MaximumRedirection -ne 0) {
        throw 'unexpected metadata request'
    }
    Set-Variable -Name $StatusCodeVariable -Value $script:response -Scope 1
    return $script:release
}
function Invoke-WebRequest {
    param($Uri,$OutFile,$UserAgent,$TimeoutSec,$MaximumRedirection)
    if ($Uri -cne 'https://github.com/jacobswin/xc3-ns2-recomp/releases/download/v0.0.10/xc3-launcher-x64.exe') {
        throw 'unexpected download location'
    }
    $script:downloadCount++
    Set-Content -LiteralPath $OutFile -Value 'truncated'
}
function Expect-UpdateError($message) {
    try {Invoke-LauncherUpdate; throw 'accepted'} catch {
        if ($_.Exception.Message -ne $message) {throw}
    }
}
$dir = New-Item -ItemType Directory ([IO.Path]::Combine([IO.Path]::GetTempPath(),[guid]::NewGuid().ToString()))
try {
    $env:XC3_UPDATE_TARGET = Join-Path $dir 'launcher.exe'
    $env:XC3_UPDATE_VERSION = '0.0.9'
    $env:XC3_UPDATE_ACTION = 'check'
    $script:downloadCount = 0
    $script:response = 404
    $script:release = @{message='Not Found'}
    if ((Invoke-LauncherUpdate) -cne 'null') {throw 'empty stable channel'}
    foreach ($script:response in @(403,429,500)) {
        Expect-UpdateError "GitHub release check failed (HTTP $script:response)."
    }
    $script:response = 200
    Expect-UpdateError 'Invalid release metadata.'
    $marker = Join-Path $dir 'xc3-isolated.flag'
    Set-Content -LiteralPath $marker -Value 'isolated'
    $env:XC3_UPDATE_VERSION = '0.1.0-rc.1'
    $script:release = @{tag_name='v0.1.0';assets=@(@{name='portable.zip'})}
    if (((Invoke-LauncherUpdate | ConvertFrom-Json).version) -cne '0.1.0') {throw 'isolated stable discovery'}
    if ($script:downloadCount -ne 0) {throw 'automatic download in isolated mode'}
    $env:XC3_UPDATE_ACTION = 'stage'
    Expect-UpdateError 'Release has no unique x64 launcher.'
    $env:XC3_UPDATE_ACTION = 'check'
    $env:XC3_UPDATE_VERSION = '0.0.9'
    Remove-Item -LiteralPath $marker
    $asset.browser_download_url = 'https://example.invalid/untrusted'
    $script:release = @{tag_name='v0.0.10';assets=@($asset)}
    if (((Invoke-LauncherUpdate | ConvertFrom-Json).version) -ne '0.0.10') {throw 'public check'}
    $env:XC3_UPDATE_ACTION = 'stage'
    $env:XC3_UPDATE_SELECTED = '0.0.11'
    Expect-UpdateError 'Release changed. Check again.'
    if ($script:downloadCount) {throw 'download before confirmation'}
    $env:XC3_UPDATE_SELECTED = '0.0.10'
    Expect-UpdateError 'Download verification failed.'
    if ($script:downloadCount -ne 1 -or (Get-ChildItem -LiteralPath $dir)) {throw 'failed download cleanup'}
    $script:response = 404
    Expect-UpdateError 'GitHub release check failed (HTTP 404).'
} finally {Remove-Item -LiteralPath $dir.FullName -Recurse}
'Public update checks and staging passed'

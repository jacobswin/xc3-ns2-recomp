#Requires -Version 7.0
# SPDX-License-Identifier: GPL-3.0-or-later
# Read-only, local diagnostic summary. Does not run the game, open saves or emit raw log lines.
[CmdletBinding()]
param([string]$Run=$PSScriptRoot)
$ErrorActionPreference = 'Stop'
$root = Get-Item -LiteralPath $Run
if (!$root.PSIsContainer -or $root.Name -notmatch '^XC3-Test-[a-f0-9]{7}$') {
    throw 'Run this checker only on the fresh XC3-Test-<commit> folder from the validation package.'
}
foreach ($dir in $root, $root.Parent) {
    if ($dir.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Linked validation root refused.' }
}
function Find-LocalItem([string]$Relative) {
    $item = $root
    foreach ($part in $Relative.Split('/')) {
        $path = Join-Path $item.FullName $part
        if (!(Test-Path -LiteralPath $path)) { return }
        $item = Get-Item -LiteralPath $path -Force
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Linked diagnostic input refused.' }
    }
    return $item
}
function Test-NonemptyFile([string]$Relative) {
    $item = Find-LocalItem $Relative
    return ($null -ne $item -and !$item.PSIsContainer -and $item.Length -gt 0)
}
$marker = Find-LocalItem 'xc3-isolated.flag'
if (!$marker -or $marker.PSIsContainer) { throw 'Missing xc3-isolated.flag. Refusing to inspect this installation.' }
$payload = Find-LocalItem 'app/.payload'
if (!$payload -or $payload.PSIsContainer -or $payload.Length -gt 4096) { throw 'The package marker is missing or invalid.' }
$build = Get-Content -LiteralPath $payload.FullName -Raw -Encoding utf8 | ConvertFrom-Json
if ($build.commit -notmatch '^[a-f0-9]{40}$' -or
    $root.Name -ne ('XC3-Test-' + $build.commit.Substring(0, 7)) -or $build.from -ne 'validation') {
    throw 'This checker belongs to a different Windows validation build.'
}
# Restrict results to known codes. Neither paths nor arbitrary config values leave these helpers.
function Get-DisplayChoice([string]$Value) {
    switch ($Value.Trim().ToLowerInvariant()) {
        'zh' { return 'zh-CN' }
        'zh-cn' { return 'zh-CN' }
        'zh-tw' { return 'zh-TW' }
        'english' { return 'en' }
        { $_ -in 'auto','en','fr','ja','de','sv','pt' } { return $_ }
        default { return 'other' }
    }
}
$launcherLanguage = 'missing'
$menuLanguage = 'missing'
$launcherConfig = Find-LocalItem 'work/launcher/launcher.json'
if ($launcherConfig -and !$launcherConfig.PSIsContainer) {
    try {
        $config = Get-Content -LiteralPath $launcherConfig.FullName -Raw -Encoding utf8 | ConvertFrom-Json
        $launcherLanguage = if (!$config.lang) { 'auto' } else { Get-DisplayChoice $config.lang }
    } catch { $launcherLanguage = 'unreadable' }
}
$controls = Find-LocalItem 'controls.ini'
if ($controls -and !$controls.PSIsContainer) {
    $fpsSection = $false
    $menuLanguage = 'auto (default)'
    foreach ($line in [IO.File]::ReadLines($controls.FullName)) {
        if ($line -match '^\s*\[([^\]]+)\]') { $fpsSection = $Matches[1].Trim() -eq 'fps' }
        if ($fpsSection -and $line -match '^\s*menu_lang\s*=\s*([^#;]*)') {
            $menuLanguage = Get-DisplayChoice $Matches[1]
        }
    }
}
$state = 'missing'
$steps = @()
$statusFile = Find-LocalItem 'setup/status.json'
if ($statusFile) {
    try {
        $status = Get-Content -LiteralPath $statusFile.FullName -Raw | ConvertFrom-Json
        $state = 'unknown'
        foreach ($value in 'idle','running','failed','error','done','cancelled') {
            if ($status.state -eq $value) { $state = $value }
        }
        foreach ($name in 'doctor','ingest','lift','link','shaders','done') {
            $step = $status.steps | Where-Object name -EQ $name | Select-Object -Last 1
            if ($step) {
                $steps += [ordered]@{ Step=$name; Done=($step.state -eq 'done' -and $step.note -ne 'skipped'); Skipped=($step.note -eq 'skipped'); Failed=($step.state -in 'failed','error') }
            }
        }
    } catch { $state = 'unreadable' }
}
$modules = @('main','sdk','subsdk0','subsdk1','subsdk2','subsdk3','rtld' | Where-Object {
    Test-NonemptyFile "build/lift/$_/module_$_.cpp"
})
$spirv = Find-LocalItem 'shader_cache/spirv'
$count = 0
if ($spirv -and $spirv.PSIsContainer) {
    $count = (Get-ChildItem -LiteralPath $spirv.FullName -Filter '*.spv' -File -Attributes !ReparsePoint |
        Where-Object Length -GT 0 | Measure-Object).Count
}
$logDir = Find-LocalItem 'work/logs'
$reports = @()
if ($logDir -and $logDir.PSIsContainer) {
    $logs = Get-ChildItem -LiteralPath $logDir.FullName -File -Attributes !ReparsePoint |
        Where-Object Name -Match '^play-[0-9]+\.log$' | Sort-Object LastWriteTimeUtc -Descending | Select-Object -First 3
    foreach ($log in $logs) {
        $flags = [ordered]@{ Alias='unknown'; HDRDecision=$false; Swapchain=$null; DeviceLost=$false;
            ValidationWarning=$false; AliasFailure=$false; ErrorStream=$false }
        $errFile = Find-LocalItem "work/logs/$($log.BaseName).err.txt"
        foreach ($file in $log, $errFile) {
            if (!$file -or $file.PSIsContainer) { continue }
            if ($file -eq $errFile) { $flags.ErrorStream = $file.Length -gt 0 }
            foreach ($line in [IO.File]::ReadLines($file.FullName)) {
                if ($line -match 'init: alias window [0-9a-f]+ \(\+[0-9a-f]+\) (placeholders|reserved)\b') {
                    $flags.Alias = $Matches[1]
                }
                if ($line -match 'HDR: mode [0-9]+, scene ') { $flags.HDRDecision = $true }
                if ($line -match 'swapchain ([0-9]{1,6}x[0-9]{1,6}), [0-9]+ images, format ([0-9]{1,10}), color space ([0-9]{1,10})') {
                    $flags.Swapchain = [ordered]@{ Size=$Matches[1]; Format=$Matches[2]; ColorSpace=$Matches[3] }
                }
                if ($line -match '\b(VK_ERROR_)?DEVICE_LOST\b') { $flags.DeviceLost = $true }
                if ($line -match 'VUID-') { $flags.ValidationWarning = $true }
                if ($line -match 'could not reserve the alias window|alias window could not be reserved|(?:error|err|gle)\s*[=: ]\s*487\b') {
                    $flags.AliasFailure = $true
                }
            }
        }
        $reports += $flags
    }
}
$hardware = 'unavailable'
if ($IsWindows) {
    try {
        $devices = @(Get-CimInstance -ClassName Win32_VideoController -Property Name,DriverVersion)
        $target = $devices | Where-Object Name -Match '\bRTX 5080\b' | Select-Object -First 1
        $hardware = [ordered]@{ Adapters=$devices.Count; RTX5080=($null -ne $target); WindowsDriver=$null }
        if ($target.DriverVersion -match '^[0-9.]+$') { $hardware.WindowsDriver = $target.DriverVersion }
    } catch { $hardware = 'unavailable' }
}
[ordered]@{
    Build=$build.commit.Substring(0, 7)
    Launcher=(Test-NonemptyFile 'xc3-launcher.exe')
    Python=(Test-NonemptyFile 'app/tools/python/python.exe')
    Zig=(Test-NonemptyFile 'app/tools/build/zig/zig.exe')
    ShaderTranslator=(Test-NonemptyFile 'app/tools/spirv_harness/spirv_harness.exe')
    Validator=(Test-NonemptyFile 'app/tools/spirv-val/spirv-val.exe')
    LauncherPreference=$launcherLanguage; F1Preference=$menuLanguage
    Acceptance='manual verification required'; Hardware=$hardware; Setup=$state; Steps=$steps
    NonemptyModules=$modules.Count; BootExe=(Test-NonemptyFile 'xc3_boot.exe')
    RuntimeDll=(Test-NonemptyFile 'app/runtime/xc3_rt.dll'); Manifest=(Test-NonemptyFile 'build/install-manifest.json')
    NonemptySpirv=$count; PrefillLog=(Test-NonemptyFile 'setup/prefill.log'); RecentLogsNewestFirst=$reports
} | ConvertTo-Json -Depth 6

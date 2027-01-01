#Requires -Version 7.0
# SPDX-License-Identifier: GPL-3.0-or-later
# Read-only, local diagnostic summary. Does not run the game, open saves or emit raw log lines.
[CmdletBinding()]
param([string]$Run=$PSScriptRoot, [switch]$LinkOnly)
$ErrorActionPreference = 'Stop'
$root = Get-Item -LiteralPath $Run
if (!$root.PSIsContainer -or !$root.Parent -or (!$LinkOnly -and $root.Name -notmatch '^XC3-Test-[a-f0-9]{7}$')) {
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
if ($build.commit -isnot [string] -or $build.commit -notmatch '^[a-f0-9]{40}$' -or $build.from -ne 'validation' -or
    (($root.Name -match '^XC3-Test-' -or !$LinkOnly) -and $root.Name -ne ('XC3-Test-' + $build.commit.Substring(0, 7)))) {
    throw 'This checker belongs to a different Windows validation build.'
}
# A failed installer can be in a renamed test directory. Require the original source
# marker as well as the isolation and payload markers in this limited mode.
if ($LinkOnly) {
    $source = Find-LocalItem 'SOURCE.txt'
    if (!$source -or $source.PSIsContainer -or $source.Length -gt 4096 -or
        (Get-Content -LiteralPath $source.FullName -TotalCount 1) -ne
        "Windows x64 test build from https://github.com/jacobswin/xc3-ns2-recomp/tree/$($build.commit)") {
        throw 'Expected a matching Windows validation SOURCE.txt.'
    }
    # Both logs are append-only. A later attempt must not inherit an earlier failure.
    $rules = [ordered]@{
        Memory = 'out of memory|OutOfMemory|bad_alloc|MemoryError|not enough (?:memory|storage)|paging file|commitment limit|cannot allocate memory|页面文件太小'
        Disk = 'NoSpaceLeft|no space left|disk (?:is )?full|磁盘空间不足'
        Access = 'access (?:is )?denied|AccessDenied|PermissionError|permission denied|sharing violation|used by another process|拒绝访问|另一个程序正在使用'
        PathLength = 'NameTooLong|filename or extension is too long|path too long'
        PrecompiledHeader = 'invalid (?:precompiled header|PCH)|PCH file|precompiled header (?:file |was )'
        MissingInput = 'FileNotFound|no such file|file not found|cannot find the (?:path|file)|unable to find library|找不到指定'
        MissingSymbol = 'undefined (?:reference|symbol)|unresolved external|LNK20(?:01|19)'
        DuplicateSymbol = 'duplicate symbol|multiple definition|LNK2005'
        ObjectFormat = 'invalid object|not a valid object|malformed (?:object|file)|unknown file type'
        CompilerCrash = 'compiler crash|segmentation fault|LLVM ERROR|internal compiler error|stack overflow'
    }
    function Read-LinkAttempt([string]$Relative) {
        $file = Find-LocalItem $Relative
        if (!$file -or $file.PSIsContainer) { return }
        $attempt = $null
        $lastFailure = $null
        foreach ($line in [IO.File]::ReadLines($file.FullName)) {
            if ($line -match '^(?:--- setup:|\[\d\d:\d\d:\d\d\]\s+STEP: doctor\s*$)') {
                if ($attempt -and $attempt.Result -eq 'Failed') { $lastFailure = $attempt }
                $attempt = $null
                continue
            }
            if ($line -match '^\[\d\d:\d\d:\d\d\]\s+STEP: link\s*$') {
                $attempt = [ordered]@{Stage='Prepare'; Result='Incomplete'; Jobs=$null; PCH=$null; Cause='Unknown'; WinError=$null; Exit=$null}
                continue
            }
            if (!$attempt) { continue }
            if ($line -match '^\[\d\d:\d\d:\d\d\]\s+STEP: link (done|FAILED)\b') {
                $attempt.Result = if ($Matches[1] -eq 'done') { 'Done' } else { 'Failed' }
                if ($line -match 'compiling .* failed') { $attempt.Stage = 'Compile' }
                if ($line -match 'the exe did not link') { $attempt.Stage = 'Link' }
                continue
            }
            if ($line -match '^error: Setting up\.\.\. failed \(exit code: (-?\d{1,10})\)') {
                if ($attempt.Result -eq 'Incomplete') { $attempt.Result = 'Failed' }
                $attempt.SetupExit = [long]$Matches[1]
                continue
            }
            if ($attempt.Result -ne 'Incomplete') { continue }
            if ($line -match 'compiling \d+ of \d+ file\(s\), (\d{1,6}) at a time(?: \((\d+) module PCH\))?') {
                $attempt.Stage = 'Compile'
                $attempt.Jobs = [int]$Matches[1]
                $attempt.PCH = [int]$Matches[2]
            }
            if ($line -match '\$\s+.*zig(?:\.exe)? c\+\+ .*objects\.rsp') { $attempt.Stage = 'Link'; continue }
            if ($line -match '(?:command exited |exit code: )(-?\d{1,10})\b') { $attempt.Exit = [long]$Matches[1] }
            if ($line -match '\[WinError (\d{1,6})\]') {
                $attempt.WinError = [int]$Matches[1]
                switch ($attempt.WinError) {
                    { $_ -in 8,14,1455 } { $attempt.Cause = 'Memory' }
                    { $_ -in 2,3 } { $attempt.Cause = 'MissingInput' }
                    { $_ -in 5,32 } { $attempt.Cause = 'Access' }
                    112 { $attempt.Cause = 'Disk' }
                    206 { $attempt.Cause = 'PathLength' }
                }
            }
            if ($attempt.Cause -eq 'Unknown') {
                foreach ($key in $rules.Keys) {
                    if ($line -match $rules[$key]) { $attempt.Cause = $key; break }
                }
            }
        }
        return [ordered]@{ Current=$attempt; PreviousFailure=$lastFailure }
    }
    [ordered]@{
        Build=$build.commit.Substring(0,7)
        LauncherLog=(Read-LinkAttempt 'setup.log')
        EngineLog=(Read-LinkAttempt 'setup/setup.log')
        Zig=(Test-NonemptyFile 'app/tools/build/zig/zig.exe')
        ImportLibrary=(Test-NonemptyFile 'app/runtime/xc3_rt.lib')
        BootExe=(Test-NonemptyFile 'xc3_boot.exe')
    } | ConvertTo-Json -Depth 3 -Compress
    return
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

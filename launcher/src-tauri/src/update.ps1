# SPDX-License-Identifier: GPL-3.0-or-later
# Embedded in the launcher. No local file, path or setting is sent to GitHub.
$ErrorActionPreference = 'Stop'
$repo = 'jacobswin/xc3-ns2-recomp'
$assetName = 'xc3-launcher-x64.exe'

function Find-StableVersion($release, [string]$current) {
    # The update feed is stable-only. A candidate may install its matching final release.
    $core = '(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}'
    if ($current -cnotmatch ('^(' + $core + ')(-rc\.[1-9][0-9]*)?\z')) { throw 'Invalid installed version.' }
    $installed = [version]$Matches[1]
    $candidate = [bool]$Matches[2]
    if ($release.draft -or $release.prerelease -or $release.tag_name -cnotmatch ('^v(' + $core + ')\z')) { return }
    $version = $Matches[1]
    if ([version]$version -lt $installed -or ([version]$version -eq $installed -and !$candidate)) { return }
    return $version
}

function Select-LauncherAsset($release, [string]$current) {
    $version = Find-StableVersion $release $current
    if (!$version) { return }
    $found = @($release.assets | Where-Object { $_.name -ceq $assetName })
    if ($found.Count -ne 1) { throw 'Release has no unique x64 launcher.' }
    $asset = $found[0]
    if ($asset.digest -cnotmatch '^sha256:[a-f0-9]{64}$' -or $asset.size -le 0 -or $asset.size -gt 268435456) {
        throw 'Invalid release digest or size.'
    }
    return @{version=$version; digest=$asset.digest.Substring(7); size=$asset.size}
}

function Assert-LauncherArchitecture($path) {
    $reader = [IO.BinaryReader]::new([IO.File]::OpenRead($path))
    try {
        if ($reader.ReadUInt16() -ne 0x5a4d) { throw 'Missing MZ header.' }
        $reader.BaseStream.Position = 60
        $pe = $reader.ReadUInt32()
        if ($pe -lt 64 -or $pe + 26 -gt $reader.BaseStream.Length) { throw 'Invalid PE offset.' }
        $reader.BaseStream.Position = $pe
        if ($reader.ReadUInt32() -ne 0x4550 -or $reader.ReadUInt16() -ne 0x8664) {
            throw 'Expected a Windows x64 executable.'
        }
        $reader.BaseStream.Position = $pe + 22
        if (($reader.ReadUInt16() -band 0x2002) -ne 2 -or $reader.ReadUInt16() -ne 0x20b) {
            throw 'Expected a PE32+ application.'
        }
    } finally { $reader.Dispose() }
}

function Test-LauncherFile($current, $path, $asset) {
    $item = Get-Item -LiteralPath $path
    if ($item.Length -ne $asset.size -or $item.LinkType -or
        (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $asset.digest) {
        throw 'Download verification failed.'
    }
    # Check the executable itself, even when the release asset has the right name.
    Assert-LauncherArchitecture $path
    $before = Get-AuthenticodeSignature -LiteralPath $current
    $after = Get-AuthenticodeSignature -LiteralPath $path
    if ($before.Status -ne 'Valid' -or $after.Status -ne 'Valid' -or
        !$before.SignerCertificate.Thumbprint -or
        $before.SignerCertificate.Thumbprint -ne $after.SignerCertificate.Thumbprint) {
        throw 'A trusted launcher signed by the same publisher is required.'
    }
    if ($item.VersionInfo.ProductName -ne 'Xenoblade Chronicles 3 Recomp' -or
        $item.VersionInfo.ProductVersion -ne $asset.version) { throw 'Wrong launcher product or version.' }
}

function Install-LauncherFile($exe, $path) {
    $backup = "$exe.$([guid]::NewGuid()).bak"
    [IO.File]::Replace($path,$exe,$backup)
    try {
        $child = Start-Process -FilePath $exe -WorkingDirectory (Split-Path $exe) -PassThru
        if ($child.WaitForExit(10000) -and $child.ExitCode -ne 0) {
            throw "Updated launcher exited during startup (code $($child.ExitCode))."
        }
    }
    catch { [IO.File]::Replace($backup,$exe,"$path.failed"); throw }
}

function Invoke-LauncherUpdate {
    $exe = $env:XC3_UPDATE_TARGET
    if ($env:XC3_UPDATE_ACTION -eq 'swap') {
        $asset = $env:XC3_UPDATE_PLAN | ConvertFrom-Json
        $parentProcess = Get-Process -Id $env:XC3_UPDATE_PID -ErrorAction SilentlyContinue
        if ($parentProcess -and !$parentProcess.WaitForExit(60000)) {throw 'Close launcher before updating.'}
        Test-LauncherFile $exe $asset.path $asset
        Install-LauncherFile $exe $asset.path
        return
    }
    # Public metadata only. A repository without a stable release returns 404.
    $result = Invoke-RestMethod -Uri "https://api.github.com/repos/$repo/releases/latest" `
        -Headers @{Accept='application/vnd.github+json'} -UserAgent 'XC3-Launcher' `
        -TimeoutSec 20 -MaximumRedirection 0 -SkipHttpErrorCheck -StatusCodeVariable status
    if ($status -eq 404 -and $env:XC3_UPDATE_ACTION -eq 'check') {return 'null'}
    if ($status -ne 200) {throw "GitHub release check failed (HTTP $status)."}
    if (!$result.tag_name -or $result -is [array]) {throw 'Invalid release metadata.'}
    if ($env:XC3_UPDATE_ACTION -eq 'check' -and
        (Test-Path -LiteralPath (Join-Path (Split-Path $exe) 'xc3-isolated.flag') -PathType Leaf)) {
        # Manual package discovery only. No binary is downloaded or trusted through this path.
        $version = Find-StableVersion $result $env:XC3_UPDATE_VERSION
        if (!$version) {return 'null'}
        return (@{version=$version} | ConvertTo-Json -Compress)
    }
    $asset = Select-LauncherAsset $result $env:XC3_UPDATE_VERSION
    if (!$asset -and $env:XC3_UPDATE_ACTION -eq 'check') {return 'null'}
    if ($env:XC3_UPDATE_ACTION -eq 'stage') {
        if (!$asset -or $asset.version -cne $env:XC3_UPDATE_SELECTED) {throw 'Release changed. Check again.'}
        $asset.path = Join-Path (Split-Path $exe) "xc3-$([guid]::NewGuid()).exe"
        try {
            # Construct the URL from the fixed repository, validated tag and exact filename.
            $url = "https://github.com/$repo/releases/download/v$($asset.version)/$assetName"
            $ProgressPreference = 'SilentlyContinue'
            Invoke-WebRequest -Uri $url -OutFile $asset.path -UserAgent 'XC3-Launcher' `
                -TimeoutSec 180 -MaximumRedirection 3
            Test-LauncherFile $exe $asset.path $asset
        } catch {
            if (Test-Path -LiteralPath $asset.path) {Remove-Item -LiteralPath $asset.path}
            throw
        }
    }
    $asset | ConvertTo-Json -Compress
}

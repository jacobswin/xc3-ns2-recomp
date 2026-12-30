# SPDX-License-Identifier: GPL-3.0-or-later
# Embedded in the launcher. No local file, path or setting is sent to GitHub.
$ErrorActionPreference = 'Stop'
$repo = 'jacobswin/xc3-ns2-recomp'
$assetName = 'xc3-launcher-x64.exe'

function Select-LauncherAsset($release, [version]$current) {
    if ($release.draft -or $release.prerelease -or $release.tag_name -cnotmatch '^v(\d+\.\d+\.\d+)$') { return }
    $version = $Matches[1]
    if ([version]$version -le $current) { return }
    $found = @($release.assets | Where-Object { $_.name -ceq $assetName })
    if ($found.Count -ne 1) { throw 'Release has no unique x64 launcher.' }
    $asset = $found[0]
    if ($asset.digest -cnotmatch '^sha256:[a-f0-9]{64}$' -or $asset.size -le 0 -or $asset.size -gt 268435456) {
        throw 'Invalid release digest or size.'
    }
    return @{version=$version; digest=$asset.digest.Substring(7); size=$asset.size}
}

function Test-LauncherFile($current, $path, $asset) {
    $item = Get-Item -LiteralPath $path
    if ($item.Length -ne $asset.size -or $item.LinkType -or
        (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $asset.digest) {
        throw 'Download verification failed.'
    }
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
    try { Start-Process -FilePath $exe -WorkingDirectory (Split-Path $exe) }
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
    $gh = Join-Path $env:ProgramFiles 'GitHub CLI/gh.exe'
    if (!(Test-Path -LiteralPath $gh)) {throw 'Install GitHub CLI and sign in to github.com to check private releases.'}
    $env:GH_PROMPT_DISABLED = '1'
    $env:GH_HOST = 'github.com'
    $env:GH_NO_UPDATE_NOTIFIER = '1'
    $result = & $gh api --hostname github.com "repos/$repo/releases/latest" 2>$null
    if ($LASTEXITCODE) {throw 'No accessible stable release. Check network and gh auth status.'}
    $asset = Select-LauncherAsset ($result | ConvertFrom-Json) $env:XC3_UPDATE_VERSION
    if (!$asset) {return 'null'}
    if ($env:XC3_UPDATE_ACTION -eq 'stage') {
        if ($asset.version -ne $env:XC3_UPDATE_SELECTED) {throw 'Release changed. Check again.'}
        $asset.path = Join-Path (Split-Path $exe) "xc3-$([guid]::NewGuid()).exe"
        try {
            & $gh release download "v$($asset.version)" --repo "github.com/$repo" --pattern $assetName --output $asset.path 2>$null
            if ($LASTEXITCODE) { throw 'Download failed.' }
            Test-LauncherFile $exe $asset.path $asset
        } catch {
            if (Test-Path -LiteralPath $asset.path) {Remove-Item -LiteralPath $asset.path}
            throw
        }
    }
    $asset | ConvertTo-Json -Compress
}

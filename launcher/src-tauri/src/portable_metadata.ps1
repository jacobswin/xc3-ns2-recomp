# SPDX-License-Identifier: GPL-3.0-or-later
# Fixed public release metadata only. Never send a local path or hash to GitHub.
function Select-PortableAsset($release) {
    $core = '(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}'
    if ($release.draft -or $release.prerelease -or
        $release.tag_name -cnotmatch ('^v(' + $core + ')\z')) {
        throw 'No official stable portable release.'
    }
    $v = $Matches[1]
    $name = "XC3-Recomp-$v-Windows-x64.zip"
    $assets = @($release.assets | Where-Object { $_.name -ceq $name })
    if ($assets.Count -ne 1) { throw 'No unique stable x64 portable ZIP.' }
    $asset = $assets[0]
    if ($asset.digest -cnotmatch '^sha256:[a-f0-9]{64}$' -or
        $asset.size -le 0 -or $asset.size -gt 8589934592) {
        throw 'Invalid release ZIP digest or size.'
    }
    return @{version=$v; sha256=$asset.digest.Substring(7); size=$asset.size; name=$name}
}
function Get-PortableAsset {
    $release = Invoke-RestMethod -Uri 'https://api.github.com/repos/jacobswin/xc3-ns2-recomp/releases/latest' `
        -Headers @{Accept='application/vnd.github+json'} -UserAgent 'XC3-Launcher' `
        -TimeoutSec 20 -MaximumRedirection 0 -SkipHttpErrorCheck -StatusCodeVariable status
    if ($status -ne 200 -or !$release.tag_name -or $release -is [array]) {
        throw "GitHub stable release metadata unavailable (HTTP $status). No ZIP will be used."
    }
    Select-PortableAsset $release | ConvertTo-Json -Compress
}

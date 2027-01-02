[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Install,
    [string]$Bundle, [string]$ExpectedSha256,
    [switch]$Apply, [switch]$Rollback, [switch]$ArchiveTransaction
)
$ErrorActionPreference = 'Stop'
if ($PSVersionTable.PSVersion.Major -lt 7) { throw 'PowerShell 7 required.' }
$root = (Resolve-Path -LiteralPath $Install).Path.TrimEnd('\')
if ($Apply -or $Rollback) {
    $prefix = $root + '\'
    $busy = Get-CimInstance Win32_Process | Where-Object {
        $_.ExecutablePath -and $_.ExecutablePath.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase)
    }
    if ($busy) { throw 'Close all XC3 installation processes before changing files.' }
}
$helper = Join-Path $PSScriptRoot 'app/engine/portable_update.py'
$python = Join-Path $PSScriptRoot 'app/tools/python/python.exe'
if (-not (Test-Path -LiteralPath $helper -PathType Leaf)) {
    # Source-checkout entry point for development/CI.
    $helper = Join-Path $PSScriptRoot '../setup/portable_update.py'
    $python = (Get-Command python -CommandType Application | Select-Object -First 1).Source
}
$arguments = @($helper, '--install', $root)
if ($Bundle) { $arguments += @('--bundle', $Bundle) }
if ($ExpectedSha256) { $arguments += @('--expected-sha256', $ExpectedSha256) }
if ($Apply) { $arguments += '--apply' }
if ($Rollback) { $arguments += '--rollback' }
if ($ArchiveTransaction) { $arguments += '--archive-transaction' }
& $python @arguments
exit $LASTEXITCODE

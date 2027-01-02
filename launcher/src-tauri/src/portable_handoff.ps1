# SPDX-License-Identifier: GPL-3.0-or-later
# Executed in a new, visible PowerShell 7 console; never exits the launcher.
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$install = $env:XC3_HANDOFF_INSTALL
$bundle = $env:XC3_HANDOFF_BUNDLE
$sha = $env:XC3_HANDOFF_SHA256
$action = $env:XC3_HANDOFF_ACTION
$wrapper = Join-Path $PSScriptRoot 'Update-XC3.ps1'
if ($PSVersionTable.PSVersion.Major -lt 7) { throw 'PowerShell 7 required.' }
if ($action -notin @('apply','rollback')) { throw 'Invalid handoff.' }
Write-Host 'XC3 verified portable update / XC3 便携包更新' -ForegroundColor Cyan
Write-Host "Target / 安装目录: $install"
if ($action -eq 'apply') {
    Write-Host "Bundle / 更新包: $bundle"
    Write-Host "Verified release SHA256: $sha"
}
Write-Host 'Close XC3 launcher, game and Setup first. / 请先关闭启动器、游戏和安装进程。'
Write-Host 'No changes until you type YES. / 输入 YES 才执行。'
if ((Read-Host "Confirm $action") -cne 'YES') { Write-Host 'Cancelled. 未执行。'; return }
$argsForUpdater = @('-NoProfile','-File',$wrapper,'-Install',$install)
if ($action -eq 'apply') {
    $argsForUpdater += @('-Bundle',$bundle,'-ExpectedSha256',$sha,'-Apply')
} else { $argsForUpdater += '-Rollback' }
& (Join-Path $PSHOME 'pwsh.exe') @argsForUpdater
$result = $LASTEXITCODE
if ($result -eq 0) {
    Write-Host 'Completed and verified / 完成并已校验。' -ForegroundColor Green
    Write-Host 'Restart the launcher; Setup will identify any stale stages. / 可重新打开启动器，按提示补做必要 Setup。'
} else {
    Write-Warning 'Update refused or failed. Read the result above; do not start a partially updated installation.'
}
Write-Host 'Keep this bridge for recovery. To explicitly roll back, close the launcher/game, then use:'
function Quote-Arg([string]$v) { "'" + $v.Replace("'","''") + "'" }
Write-Host ("pwsh -NoProfile -File " + (Quote-Arg $wrapper) + " -Install " + (Quote-Arg $install) + " -Rollback")
Write-Host 'The current transaction is retained. Archive it only after accepting the result:'
Write-Host ("pwsh -NoProfile -File " + (Quote-Arg $wrapper) + " -Install " + (Quote-Arg $install) + " -ArchiveTransaction")
if ($action -eq 'apply') {
    Write-Host 'To retry a refused update after closing all XC3 processes:'
    Write-Host ("pwsh -NoProfile -File " + (Quote-Arg $wrapper) + " -Install " + (Quote-Arg $install) + " -Bundle " + (Quote-Arg $bundle) + " -ExpectedSha256 " + (Quote-Arg $sha) + " -Apply")
}

#Requires -Version 7.0
# SPDX-License-Identifier: GPL-3.0-or-later
# A disposable hosted test job only. Do not install a software ICD or an SDK on a player's PC.
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
if (!$IsWindows -or $env:GITHUB_ACTIONS -ne 'true' -or $env:RUNNER_ENVIRONMENT -ne 'github-hosted' -or
    [Runtime.InteropServices.RuntimeInformation]::ProcessArchitecture -ne 'X64') {
    throw 'Use only on a fresh GitHub-hosted Windows x64 runner.'
}
$stage = Join-Path $env:RUNNER_TEMP 'xc3-vulkan-ci'
New-Item -ItemType Directory -Path $stage | Out-Null

function Get-VerifiedFile([string]$Uri, [string]$Hash, [string]$Name) {
    $file = Join-Path $stage $Name
    Invoke-WebRequest -Uri $Uri -OutFile $file -MaximumRetryCount 2 -RetryIntervalSec 5 -ConnectionTimeoutSeconds 30
    if ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -ne $Hash) {
        throw "SHA-256 mismatch for $Name"
    }
    return $file
}

# pal1000/mesa-dist-win release 26.3.3, x64 MSVC Lavapipe only. No OpenGL system DLLs or installation scripts.
$mesa = Get-VerifiedFile 'https://github.com/pal1000/mesa-dist-win/releases/download/26.3.3/mesa3d-26.3.3-release-msvc.7z' `
    '13E1EAC06EAE95235D9FC539479E76249AAE620073DB2A9F3724C25A4D92F48C' 'mesa.7z'
& 7z.exe x -y "-o$stage" $mesa 'x64/vulkan_lvp.dll' 'x64/lvp_icd.x86_64.json'
if ($LASTEXITCODE) {throw 'Lavapipe extraction failed.'}
$icd = (Resolve-Path -LiteralPath "$stage/x64/lvp_icd.x86_64.json").Path
if (!(Test-Path -LiteralPath "$stage/x64/vulkan_lvp.dll" -PathType Leaf)) {throw 'Missing Lavapipe driver.'}

# Official LunarG installer versions and SHA-256 values from microsoft/winget-pkgs,
# manifests/k/KhronosGroup/{VulkanSDK,VulkanRT}/1.4.363.0. Match the runtime's Vulkan headers.
$sdk = Join-Path $stage 'sdk'
$base = 'https://sdk.lunarg.com/sdk/download/1.4.363.0/windows'
$installer = Get-VerifiedFile "$base/vulkansdk-windows-X64-1.4.363.0.exe" `
    '94A82D378F7A5E3E54C9DB7D2FB7016AF136E14AC0A18DBF0F2F67A36352D141' 'vulkansdk.exe'
$package = Start-Process -Wait -PassThru -FilePath $installer -ArgumentList @(
    'install', '--root', ('"' + $sdk + '"'), '--accept-licenses', '--default-answer', '--confirm-command')
if ($package.ExitCode) {throw "Vulkan SDK install failed with $($package.ExitCode)"}
if (!(Test-Path "$env:SystemRoot/System32/vulkan-1.dll")) {
    $runtime = Get-VerifiedFile "$base/VulkanRT-X64-1.4.363.0-Installer.exe" `
        '3F03BDA2522D1D10D05461CE8A47364F9AF6F5DC8642B7C45E43943DBA164303' 'vulkanrt.exe'
    $package = Start-Process -Wait -PassThru -FilePath $runtime -ArgumentList '/S'
    if ($package.ExitCode) {throw "Vulkan loader install failed with $($package.ExitCode)"}
}
# The SDK can name this tool vulkaninfoSDK.exe. The runtime separately
# provides vulkaninfo.exe under System32. Do not use an arbitrary PATH entry.
$sdkBin = Join-Path $sdk 'Bin'
$probe = @("$sdkBin/vulkaninfoSDK.exe", "$sdkBin/vulkaninfo.exe", "$env:SystemRoot/System32/vulkaninfo.exe") |
    Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1
if (!$probe -or !(Test-Path -LiteralPath "$sdkBin/VkLayer_khronos_validation.json" -PathType Leaf)) {
    Get-ChildItem -LiteralPath $sdk -Recurse -Include 'vulkaninfo*.exe','VkLayer_khronos_validation.json' |
        Select-Object -ExpandProperty FullName
    throw 'Missing x64 Vulkan tools or validation layer after SDK installation.'
}
$env:VK_DRIVER_FILES = $icd
$env:VK_LAYER_PATH = $sdkBin
# The Windows loader ignores environment-based discovery in elevated
# processes. Register these two manifests in this disposable VM only. The
# pinned SDK may already have registered the layer for us.
function Register-TestManifest([string]$Kind, [string]$Manifest) {
    $root = "HKLM:\SOFTWARE\Khronos\Vulkan\$Kind"
    if (!(Test-Path -LiteralPath $root)) { New-Item -Path $root -Force | Out-Null }
    $path = (Resolve-Path -LiteralPath $Manifest).Path
    New-ItemProperty -LiteralPath $root -Name $path -PropertyType DWord -Value 0 -Force | Out-Null
}
Register-TestManifest 'Drivers' $icd
Register-TestManifest 'ExplicitLayers' "$sdkBin/VkLayer_khronos_validation.json"
$summary = & $probe --summary 2>&1 | Out-String
$summary
if ($LASTEXITCODE -ne 0 -or $summary -notmatch 'llvmpipe' -or $summary -notmatch 'VK_LAYER_KHRONOS_validation') {
    throw 'Vulkan preflight requires Lavapipe and the Khronos validation layer.'
}
"VK_DRIVER_FILES=$icd" >> $env:GITHUB_ENV
"VK_LAYER_PATH=$env:VK_LAYER_PATH" >> $env:GITHUB_ENV

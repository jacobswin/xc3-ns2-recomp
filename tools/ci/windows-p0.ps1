#Requires -Version 7.0
# SPDX-License-Identifier: GPL-3.0-or-later
# Run from a dedicated checkout. Neither stage takes game inputs.
param(
    [Parameter(Mandatory)][ValidateSet('Test', 'Build')][string]$Stage,
    [ValidateRange(1, 64)][int]$Jobs = 4,
    [switch]$Portable
)
$ErrorActionPreference = 'Stop'
if (-not $IsWindows -or [Runtime.InteropServices.RuntimeInformation]::ProcessArchitecture -ne 'X64') {
    throw 'Requires Windows x64 and native x64 PowerShell 7.'
}
$root = (Resolve-Path "$PSScriptRoot/../..").Path
$rt = Join-Path $root 'third_party/fefw-recomp/runtime'

function Assert-Exit([string]$Step) {
    if ($LASTEXITCODE -ne 0) { throw "$Step failed (exit $LASTEXITCODE)" }
}

function Get-PinnedSource($Url, $Tag, $Commit, $Path) {
    if (-not (Test-Path -LiteralPath $Path)) {
        git clone --depth 1 --branch $Tag $Url $Path
        Assert-Exit "clone $Tag"
    }
    $actual = git -C $Path rev-parse HEAD
    Assert-Exit "rev-parse $Tag"
    if ($actual -ne $Commit) { throw "Expected $Commit at $Path, got $actual" }
    git -C $Path diff --exit-code HEAD --quiet
    Assert-Exit "tracked changes at $Path"
}

Push-Location $root
try {
    # Compile the same pinned CPU texture transcoder in tests and the diagnostic DLL.
    Get-PinnedSource 'https://github.com/ARM-software/astc-encoder.git' '5.7.0' 'baff485b0ff36d2f95d28961605106502c653966' "$rt/../tools/textures/third_party/astc-encoder"
    if ($Stage -eq 'Test') {
        & "$rt/scripts/build.ps1" -Jobs $Jobs -CMakeArgs ' -DNXRT_ASTC2BC7=ON'
        Assert-Exit 'NXRT test build'
        # One query per group so a typo or a missing CMake registration fails even if other groups run.
        foreach ($group in 'memory', 'svc_memory', 'hdr_math', 'win_display') {
            ctest --test-dir "$rt/build/release" --no-tests=error -R "^$group$" --timeout 180 --verbose
            Assert-Exit "CTest $group"
        }
        return
    }

    # Use the same VS discovery and Windows SDK as the runtime tests, including on the hosted VS Enterprise image.
    $vars = cmd.exe /d /c "call `"$rt\scripts\env.cmd`" && set"
    Assert-Exit 'MSVC environment'
    foreach ($line in $vars) {
        if ($line -match '^([^=]+)=(.*)$') { [Environment]::SetEnvironmentVariable($Matches[1], $Matches[2], 'Process') }
    }
    if ($env:VSCMD_ARG_TGT_ARCH -ne 'x64') { throw 'vcvars64 did not select x64' }
    clang-cl --version
    Assert-Exit 'clang-cl'
    cmake --version
    Assert-Exit 'CMake'
    ninja --version
    Assert-Exit 'Ninja'

    $env:VCPKG_ROOT = Join-Path $root 'build/vcpkg'
    Get-PinnedSource 'https://github.com/microsoft/vcpkg.git' '2026.10.16' '9eec002df1cd109f8f104cd966a763daf9751489' $env:VCPKG_ROOT
    & "$env:VCPKG_ROOT/bootstrap-vcpkg.bat" -disableMetrics
    Assert-Exit 'vcpkg bootstrap'
    & "$env:VCPKG_ROOT/vcpkg.exe" install libvorbis:x64-windows-static libvpx:x64-windows-static --disable-metrics
    Assert-Exit 'static movie codecs'

    # The split DLL project never links the user's translated modules. Keep this build separate from a local package.
    $prefix = "$env:VCPKG_ROOT/installed/x64-windows-static"
    $out = 'build/p0-dll'
    $features = @()
    if ($Portable) {
        $ffmpeg = (Resolve-Path -LiteralPath "$root/build/portable/ffmpeg").Path.Replace('\', '/')
        $features += "-DNXRT_FFMPEG_DIR=$ffmpeg"
    }
    cmake --fresh -S xc3/release -B $out -G Ninja -DCMAKE_BUILD_TYPE=Release `
        -DCMAKE_C_COMPILER=clang-cl -DCMAKE_CXX_COMPILER=clang-cl -DNXRT_ASTC2BC7=ON `
        -DNXRT_ALLOW_NO_VORBIS=OFF "-DNXRT_VORBIS_ROOT=$prefix" "-DNXRT_LIBVPX_ROOT=$prefix" @features
    Assert-Exit 'configure xc3_rt'
    foreach ($key in 'NXRT_LIBVPX_LIB', 'NXRT_LIBVPX_INCLUDE', 'NXRT_VORBIS_LIB', 'NXRT_VORBIS_INCLUDE', 'NXRT_OGG_LIB') {
        if (-not (Select-String -Path "$out/CMakeCache.txt" -Pattern "^${key}:(FILEPATH|PATH)=[A-Za-z]:/")) {
            throw "Missing $key in CMake cache"
        }
    }
    cmake --build $out --target xc3_rt --parallel $Jobs
    Assert-Exit 'xc3_rt.dll'

    Push-Location launcher
    try {
        npm.cmd ci --no-audit --no-fund
        Assert-Exit 'npm ci'
        npm.cmd run tauri build -- --ci --no-bundle -- --locked
        Assert-Exit 'Tauri release build'
        if (-not (Test-Path dist/index.html -PathType Leaf)) { throw 'Missing Vite frontend' }
        if ((Get-Item src-tauri/target/release/xc3-launcher.exe).LastWriteTimeUtc -lt (Get-Item dist/index.html).LastWriteTimeUtc) {
            throw 'Launcher is older than the frontend'
        }
    } finally { Pop-Location }
} finally { Pop-Location }

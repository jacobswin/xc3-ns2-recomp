# SPDX-License-Identifier: GPL-3.0-or-later
"""Fetch only pinned development inputs. Never run in a player's installation."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "build/portable"
SHADERS = ROOT / "third_party/fefw-recomp/tools/shaders"
LOCK = json.loads(Path(__file__).with_name("windows-portable.lock.json").read_text(encoding="utf-8"))


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def download(key):
    source = LOCK[key]
    dest = OUT / "downloads" / key
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists():
        print("Downloading", key, source["url"], flush=True)
        for attempt in range(3):
            try:
                with urllib.request.urlopen(source["url"], timeout=120) as response, dest.with_suffix(".part").open("wb") as f:
                    shutil.copyfileobj(response, f)
                dest.with_suffix(".part").replace(dest)
                break
            except (TimeoutError, urllib.error.URLError):
                if attempt == 2:
                    raise
                time.sleep(2 ** attempt)
    if digest(dest) != source["sha256"]:
        raise ValueError(f"SHA-256 mismatch for {key}")
    print("Verified", key, source["sha256"], flush=True)
    return dest


def extract_source(key, dest, wanted=lambda _: True):
    """Copy regular files under the single archive root. No links or outside paths."""
    dest.mkdir(parents=True)
    with tarfile.open(download(key), "r:gz") as archive:
        for member in archive:
            if not member.isfile():
                continue
            parts = member.name.split("/", 1)
            if len(parts) != 2 or not wanted(parts[1]):
                continue
            path = (dest / parts[1]).resolve()
            if not path.is_relative_to(dest.resolve()):
                raise ValueError(f"unsafe archive entry {member.name}")
            path.parent.mkdir(parents=True, exist_ok=True)
            with archive.extractfile(member) as body, path.open("xb") as f:
                shutil.copyfileobj(body, f)


def run(*args, cwd=ROOT):
    print("+", *args, flush=True)
    subprocess.run([str(a) for a in args], cwd=cwd, check=True)


def shader_sources():
    ryu = SHADERS / "third_party/ryubing"
    extract_source("ryubing", ryu, lambda p: p in {
        "Directory.Build.props", "Directory.Packages.props", "global.json", "LICENSE.txt"
    } or p.startswith(("src/Ryujinx.Common/", "src/Spv.Generator/", "src/Ryujinx.Graphics.Shader/")))
    src = OUT / "SPIRV-Tools"
    extract_source("spirv-tools", src)
    extract_source("spirv-headers", src / "external/spirv-headers")
    return ryu, src


def shaders():
    ryu, src = shader_sources()
    build = OUT / "validator"
    payload = OUT / "shader-tools"
    harness = payload / "spirv_harness"
    val = payload / "spirv-val"
    val.mkdir(parents=True)
    # Resolve the upstream SDK selection from the staging directory, even on hosts with a newer SDK.
    run("dotnet", "--version", cwd=ryu)
    run("dotnet", "publish", SHADERS / "harness/SpirvHarness.csproj", "-c", "Release",
        "-r", "win-x64", "--self-contained", "true", "-p:PublishSingleFile=false",
        "-p:GeneratePackageOnBuild=false", "-p:DebugType=None", "-p:DebugSymbols=false",
        "--source", "https://api.nuget.org/v3/index.json", "-o", harness, cwd=ryu)
    run("cmake", "-S", src, "-B", build, "-G", "Visual Studio 17 2022", "-A", "x64",
        "-DSPIRV_SKIP_TESTS=ON", "-DSPIRV_WERROR=OFF", "-DCMAKE_MSVC_RUNTIME_LIBRARY=MultiThreaded")
    run("cmake", "--build", build, "--config", "Release", "--target", "spirv-val", "--parallel", "4")
    shutil.copy2(build / "tools/Release/spirv-val.exe", val)
    shutil.copy2(src / "LICENSE", val / "LICENSE.txt")
    shutil.copy2(src / "external/spirv-headers/LICENSE", val / "SPIRV-Headers-LICENSE.txt")
    shutil.copytree(src / "external/spirv-headers/LICENSES", val / "LICENSES")
    shutil.copy2(ryu / "LICENSE.txt", harness / "RYUJINX-LICENSE.txt")
    run(val / "spirv-val.exe", "--version")
    # Synthetic programs only. Neither the inputs nor their translations enter the archive.
    with tempfile.TemporaryDirectory(dir=OUT) as scratch:
        run(harness / "spirv_harness.exe", "--warp-tests", scratch)
        programs = list(Path(scratch).glob("*.spv"))
        if len(programs) != 45:
            raise ValueError(f"Expected 45 synthetic warp programs, got {len(programs)}")
        for program in programs:
            run(val / "spirv-val.exe", "--target-env", "vulkan1.3", program)
    shutil.make_archive(str(OUT / "shader-tools"), "zip", payload)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("step", choices=("shaders", "fetch"))
    args = ap.parse_args()
    if args.step == "shaders":
        shaders()
    else:
        for dep in LOCK:
            download(dep)

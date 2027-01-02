# SPDX-License-Identifier: GPL-3.0-or-later
"""Produce a fresh, isolated Windows validation ZIP. No installed directory is ever an input."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import tomllib
import zipfile

import check_no_game_data as guard
from portable_deps import ROOT, OUT, digest, download, run
from stage_p0 import check_binary, NOTICES, CODECS

FF_DLLS = ("avcodec-63.dll", "avformat-63.dll", "avutil-61.dll", "swresample-7.dll", "swscale-10.dll")
SCRIPT_PATHS = (
    "analysis/nup_extract.py", "mods/exefs_patch.py", "shader/patch_ds_samplers.py",
    "shader/cache/ard_index.py", "shader/cache/build_cache.py", "shader/cache/extract_embedded.py",
    "shader/cache/extract_xc3.py", "shader/cache/pack.py", "run/fill-cache.ps1", "run/prefill.ps1",
)

def release_version(launcher):
    """Keep the sidebar, About, Rust updater and both portable payload markers in sync."""
    tauri = launcher / "src-tauri"
    version = json.loads((tauri / "tauri.conf.json").read_text(encoding="utf-8"))["version"]
    if not re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}(?:-rc\.[1-9][0-9]*)?", version):
        raise ValueError(f"unsupported launcher version {version}")
    npm_lock = json.loads((launcher / "package-lock.json").read_text(encoding="utf-8"))
    rust_lock = tomllib.loads((tauri / "Cargo.lock").read_text(encoding="utf-8"))
    versions = {
        "package.json": json.loads((launcher / "package.json").read_text(encoding="utf-8"))["version"],
        "package-lock.json": npm_lock["version"],
        "package-lock.json root": npm_lock["packages"][""]["version"],
        "Cargo.toml": tomllib.loads((tauri / "Cargo.toml").read_text(encoding="utf-8"))["package"]["version"],
        "Cargo.lock": next(item["version"] for item in rust_lock["package"] if item["name"] == "xc3-launcher"),
    }
    for name, actual in versions.items():
        if actual != version:
            raise ValueError(f"{name} has {actual}, expected {version} from tauri.conf.json")
    return version


VERSION = release_version(ROOT / "launcher")


def check_name(name):
    path = PurePosixPath(name)
    if not name or name != path.as_posix() or path.is_absolute() or ".." in path.parts or ":" in name or "\\" in name:
        raise ValueError(f"invalid archive path: {name}")
    if (path.name.lower() in guard.BAD_NAMES or path.suffix.lower() in guard.BAD_SUFFIXES | {".pdb", ".log", ".dmp", ".pyc"}
            or set(p.lower() for p in path.parts[:-1]) & (guard.BAD_DIRS | {"work", "__pycache__"})):
        raise ValueError(f"unexpected local/generated file: {name}")


def prepare():
    out = OUT / "ffmpeg"
    out.mkdir(parents=True)
    with zipfile.ZipFile(download("ffmpeg")) as z:
        for name in z.namelist():
            if name.endswith("/"):
                continue
            rel = name.split("/", 1)[-1]
            if not (rel.startswith("include/") or rel in ["bin/" + d for d in FF_DLLS]
                    or rel in ("lib/avcodec.lib", "lib/avutil.lib", "LICENSE.txt")):
                continue
            check_name(rel)
            dst = out / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            with z.open(name) as src, dst.open("xb") as f:
                shutil.copyfileobj(src, f)
    run(sys.executable, "tools/lifter/stage-vendored.py")
    # Download the Windows wheels only. The build host never imports them.
    run(sys.executable, "-m", "pip", "download", "--platform", "win_amd64", "--python-version", "3.13",
        "--implementation", "cp", "--only-binary=:all:", "--require-hashes",
        "-r", "tools/build/requirements-embed.txt", "-d", OUT / "wheels")
    for name in ("python", "zig"):
        download(name)


def check_runtime(dll, linkmap):
    check_binary("xc3_rt.dll", dll)
    timestamp = struct.unpack_from("<I", dll, struct.unpack_from("<I", dll, 60)[0] + 8)[0]
    match = re.search(rb"Timestamp is ([0-9a-fA-F]{8})", linkmap[:1024])
    if not match or int(match[1], 16) != timestamp:
        raise ValueError("runtime and link map timestamps do not match")
    if not all(name.encode() in dll.lower() for name in ("avcodec-63.dll", "avutil-61.dll")):
        raise ValueError("runtime was built without the specified FFmpeg libraries")


class Package:
    def __init__(self, z, folder):
        self.z = z
        self.folder = folder
        self.hashes = {}
        self.names = set()

    def add(self, name, data):
        check_name(name)
        if name.casefold() in self.names or any(data.startswith(sig) for sig in guard.BAD_MAGIC):
            raise ValueError(f"duplicate archive path or forbidden content: {name}")
        if name.endswith(".exe") or name.startswith("app/runtime/") and name.endswith((".lib", ".dll")):
            check_binary(PurePosixPath(name).name, data)
        self.names.add(name.casefold())
        self.hashes[name] = hashlib.sha256(data).hexdigest()
        self.z.writestr(f"{self.folder}/{name}", data)

    def copy(self, name, path):
        if path.resolve(strict=True) != path or not path.is_file():
            raise ValueError(f"not a regular file: {path}")
        self.add(name, path.read_bytes())

    def tree(self, prefix, src, pattern):
        files = sorted(p for p in src.rglob(pattern) if p.is_file())
        if not files:
            raise ValueError(f"empty input tree: {src}")
        for f in files:
            self.copy(prefix + "/" + f.relative_to(src).as_posix(), f)

    def embedded(self):
        with zipfile.ZipFile(download("zig")) as z:
            for name in z.namelist():
                if name.startswith("ziglang/lib/") or name in ("ziglang/zig.exe", "ziglang/LICENSE", "ziglang/README.md"):
                    self.add("app/tools/build/zig/" + name.removeprefix("ziglang/"), z.read(name))
        py = "app/tools/python/"
        site = py + "Lib/site-packages/"
        with zipfile.ZipFile(download("python")) as z:
            for name in z.namelist():
                if not name.startswith("tools/"):
                    continue
                rel = name.removeprefix("tools/")
                if rel.startswith(("Lib/site-packages/", "Lib/venv/", "Lib/ensurepip/")):
                    continue
                if rel.startswith(("DLLs/", "Lib/")) or "/" not in rel and rel.endswith((".dll", ".exe", ".txt")):
                    self.add(py + rel, z.read(name))
        self.add(py + "python313._pth", b".\nLib\nDLLs\nLib\\site-packages\n")
        wheels = sorted((OUT / "wheels").glob("*.whl"))
        wanted = set(re.findall(r"sha256:([0-9a-f]{64})", (ROOT / "tools/build/requirements-embed.txt").read_text()))
        if not wanted or {digest(w) for w in wheels} != wanted or len(wheels) != len(wanted):
            raise ValueError("embedded wheel set does not match requirements")
        for wheel in wheels:
            with zipfile.ZipFile(wheel) as z:
                for name in z.namelist():
                    if not name.endswith("/"):
                        self.add(site + name, z.read(name))
        compiler = ROOT / "third_party/nxrecomp/recomp"
        for folder in ("nxrecomp", "games"):
            self.tree(site + folder, compiler / folder, "*.py")
        self.tree("app/third_party/nxrecomp/recomp/include", compiler / "include", "*.h")
        for f in ("LICENSE", "THIRD_PARTY.md"):
            self.copy("licenses/nxrecomp/" + f, compiler / f)
        self.copy("licenses/nxrecomp/SOURCE.txt", compiler.parent / "SOURCE.txt")
        with zipfile.ZipFile(OUT / "shader-tools.zip") as z:
            for name in z.namelist():
                if name.endswith("/"):
                    continue
                if not name.startswith(("spirv_harness/", "spirv-val/")):
                    raise ValueError(f"unexpected shader tool: {name}")
                self.add("app/tools/" + name, z.read(name))

    def stage(self, revision):
        assets = ROOT / "launcher/dist/assets"
        if not any(revision[:7].encode("ascii") in p.read_bytes() for p in assets.glob("*.js")):
            raise ValueError("About must identify the current source revision")
        self.copy("xc3-launcher.exe", ROOT / "launcher/src-tauri/target/release/xc3-launcher.exe")
        self.add("xc3-isolated.flag", b"Local validation installation. Keep this marker.\n")
        self.add("PAYLOAD-VERSION", (VERSION + "\n").encode())
        self.add("app/.payload", json.dumps({"version": VERSION, "from": "validation", "commit": revision}).encode())
        self.add("SOURCE.txt", (
            f"Windows x64 test build from https://github.com/jacobswin/xc3-ns2-recomp/tree/{revision}\n"
            f"XC3 Recomp {VERSION} (v{VERSION})\n"
            "Rebuild instructions in docs/WINDOWS-PORTABLE.md. See licenses/ for upstream notices and pinned inputs.\n"
            "The package contains no game, game executable, game-generated shader cache or keys.\n"
        ).encode())
        self.copy("README.txt", ROOT / "tools/ci/portable-readme.txt")
        self.copy("Get-XC3Evidence.ps1", ROOT / "tools/run/Get-XC3Evidence.ps1")
        self.copy("RELEASE-NOTES.md", ROOT / "docs/RELEASE-NOTES.md")
        self.copy("fonts/SourceHanSansSC-Regular.otf", ROOT / "third_party/fefw-recomp/runtime/assets/fonts/SourceHanSansSC-Regular.otf")
        dll = ROOT / "build/p0-dll"
        check_runtime((dll / "xc3_rt.dll").read_bytes(), (dll / "xc3_rt.map").read_bytes())
        for name in ("xc3_rt.dll", "xc3_rt.lib", "xc3_rt.map"):
            self.copy("app/runtime/" + name, dll / name)
        for name in FF_DLLS:
            self.copy("app/runtime/" + name, OUT / "ffmpeg/bin" / name)
        self.copy("app/engine/xc3_setup.py", ROOT / "tools/setup/xc3_setup.py")
        self.copy("app/engine/portable_update.py", ROOT / "tools/setup/portable_update.py")
        self.copy("app/engine/portable_download.py", ROOT / "tools/setup/portable_download.py")
        self.copy("Update-XC3.ps1", ROOT / "tools/run/Update-XC3.ps1")
        self.copy("INCREMENTAL-UPDATE.md", ROOT / "docs/INCREMENTAL-UPDATE.md")
        self.copy("app/engine/nxrt.ini.in", ROOT / "config/nxrt.ini.in")
        for script in SCRIPT_PATHS:
            self.copy("app/tools/" + script.replace("shader/cache/", "shader-cache/"), ROOT / "tools" / script)
        for f in ("src/xc3_stub.cpp", "src/xc3_modules.h", "sites/sites-main.txt", "sites/sites-sdk.txt", "sites/sites-rtld.txt"):
            self.copy("app/xc3/" + f, ROOT / "xc3" / f)
        for f in NOTICES:
            self.copy("licenses/" + f, ROOT / f)
        for port in CODECS:
            self.copy(f"licenses/{port}/copyright", ROOT / "build/vcpkg/installed/x64-windows-static/share" / port / "copyright")
        self.copy("licenses/FFMPEG-LICENSE.txt", OUT / "ffmpeg/LICENSE.txt")
        for f in ("tools/ci/windows-portable.lock.json", "tools/build/requirements-embed.txt"):
            self.copy("licenses/" + Path(f).name, ROOT / f)
        self.embedded()
        required = ("python/python.exe", "python/python313.dll", "python/Lib/site-packages/nxrecomp/program.py",
                    "python/Lib/site-packages/games/xc3ns2/config.py", "python/LICENSE.txt", "build/zig/zig.exe",
                    "spirv-val/spirv-val.exe", "spirv_harness/spirv_harness.exe", "spirv_harness/coreclr.dll",
                    "spirv_harness/Ryujinx.Graphics.Shader.dll", "spirv_harness/RYUJINX-LICENSE.txt")
        for part in required:
            if "app/tools/" + part not in self.hashes:
                raise ValueError(f"missing package component: {part}")
        self.add("SHA256SUMS", "".join(f"{h}  {name}\n" for name, h in sorted(self.hashes.items())).encode())


def build():
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    run("git", "diff", "--exit-code", "--quiet", "HEAD")
    folder = "XC3-Test-" + revision[:7]
    path = OUT / (folder + "-Windows-x64.zip")
    with zipfile.ZipFile(path, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        package = Package(z, folder)
        package.stage(revision)
    with zipfile.ZipFile(path) as z, tempfile.TemporaryDirectory(dir=OUT) as temp:
        if len(z.namelist()) != len(package.hashes):
            raise ValueError("archive entry count mismatch")
        for name, expected in package.hashes.items():
            member = folder + "/" + name
            with z.open(member) as src:
                if hashlib.file_digest(src, "sha256").hexdigest() != expected:
                    raise ValueError(f"bad archive entry {member}")
            z.extract(member, temp)
        print(f"Reopened, verified and extracted {len(package.hashes)} files", flush=True)
        tree = Path(temp) / folder
        run("pwsh", "-NoProfile", "-File", ROOT / "tools/build/verify-package.ps1", "-Mode", "portable", "-Path", tree)
        run("pwsh", "-NoProfile", "-File", tree / "Get-XC3Evidence.ps1")
        run(sys.executable, "-X", "utf8", "tools/ci/portable_smoke.py", tree)
    print(f"PASS: {path.name} {path.stat().st_size} bytes SHA256 {digest(path)}", flush=True)
    # The cloud verification workspace can ingest only 32 MiB per transfer.
    # Keep a single complete, player-facing ZIP plus short-lived, byte-exact verification parts.
    parts = OUT / "verification"
    parts.mkdir()
    with path.open("rb") as f:
        for index in range(1, 11):
            part = f.read(30 * 1024 * 1024)
            if not part:
                break
            (parts / f"chunk-{index:02}.bin").write_bytes(part)
        if f.read(1):
            raise ValueError("increase the number of verification parts")
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["prepare", "build"])
    if parser.parse_args().action == "prepare":
        prepare()
    else:
        build()

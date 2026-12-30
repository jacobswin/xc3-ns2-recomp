# SPDX-License-Identifier: GPL-3.0-or-later
"""Create one diagnostic archive from the native job's fresh checkout. Never scan an install."""
import argparse
import hashlib
from pathlib import Path
import struct
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[2]
BINARIES = (
    "build/p0-dll/xc3_rt.dll",
    "build/p0-dll/xc3_rt.lib",
    "launcher/src-tauri/target/release/xc3-launcher.exe",
)
NOTICES = (
    "LICENSE", "LICENSE.nxnative.MIT", "THIRD_PARTY_NOTICES.md", "launcher/LICENSE", "xc3/LICENSE",
    "licenses/Apache-2.0.txt", "licenses/OFL-1.1.txt", "third_party/miniz/LICENSE",
    "third_party/fefw-recomp/LICENSE", "third_party/fefw-recomp/MODIFICATIONS.md",
    "third_party/fefw-recomp/UPSTREAM.md", "third_party/fefw-recomp/runtime/LICENSE",
    "third_party/fefw-recomp/runtime/THIRD_PARTY_NOTICES.md",
    "third_party/fefw-recomp/runtime/third_party/dav1d/COPYING",
    "third_party/fefw-recomp/tools/textures/licenses/LICENSE.astc-encoder.Apache-2.0",
    "third_party/fefw-recomp/tools/textures/licenses/LICENSE.bc7enc_rdo",
)
CODECS = ("libogg", "libvorbis", "libvpx")


def check_binary(name, data):
    if name == "xc3_rt.lib":
        if not data.startswith(b"!<arch>\n") or len(data) < 68:
            raise ValueError("bad import library")
        return
    if len(data) < 64 or data[:2] != b"MZ":
        raise ValueError(f"missing DOS header: {name}")
    pe = struct.unpack_from("<I", data, 60)[0]
    if pe < 64 or pe + 26 > len(data) or data[pe:pe + 4] != b"PE\0\0":
        raise ValueError(f"bad PE header: {name}")
    machine, sections = struct.unpack_from("<HH", data, pe + 4)
    size, flags, magic = struct.unpack_from("<HHH", data, pe + 20)
    if machine != 0x8664 or magic != 0x20B or not sections or pe + 24 + size + sections * 40 > len(data):
        raise ValueError(f"expected a Windows x64 PE32+ binary: {name}")
    if not flags & 2 or bool(flags & 0x2000) != name.endswith(".dll"):
        raise ValueError(f"wrong EXE/DLL type: {name}")


def stage(root, output, commit):
    files = {}
    for rel in BINARIES + NOTICES + tuple(
        f"build/vcpkg/installed/x64-windows-static/share/{port}/copyright" for port in CODECS
    ):
        path = root / rel
        if path.resolve(strict=True) != path or not path.is_file() or not path.stat().st_size:
            raise ValueError(f"expected regular nonempty file: {rel}")
        data = path.read_bytes()
        if rel in BINARIES:
            check_binary(path.name, data)
            files[path.name] = data
        else:
            files["notices/" + rel] = data
    files["SOURCE.txt"] = (
        f"jacobswin/xc3-ns2-recomp {commit}\n"
        "P0 Windows x64 diagnostic components only. No setup payload or FFmpeg acceleration.\n"
        "Rebuild with tools/ci/windows-p0.ps1 -Stage Build at this commit.\n"
    ).encode()
    files["SHA256SUMS"] = "".join(f"{hashlib.sha256(data).hexdigest()}  {name}\n"
                                  for name, data in sorted(files.items())).encode()
    with zipfile.ZipFile(output, "x", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    with zipfile.ZipFile(output) as archive:
        if archive.namelist() != list(files) or archive.testzip() is not None:
            raise ValueError("archive verification failed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    subprocess.run(["git", "diff", "--exit-code", "--quiet", "HEAD"], cwd=ROOT, check=True)
    stage(ROOT, args.output, revision)

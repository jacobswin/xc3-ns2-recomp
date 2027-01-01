# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise the Windows package with generated test modules. Never takes a game or a dump as input."""
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile


def fixture(name):
    """A self-contained synthetic module whose only operation is returning a constant."""
    # Keep the test image large enough for the profile's supplementary function entries.
    text_size = {"sdk": 0x60000, "rtld": 0x2000}.get(name, 0x1000)
    code = bytearray(struct.pack("<I", 0xD65F03C0) * (text_size // 4))
    struct.pack_into("<III", code, 4, text_size, 0x52800540, 0xD65F03C0)  # MOD0 offset, mov w0,#42, ret
    ro = bytearray(0x100)
    data = bytearray(0x80)
    struct.pack_into("<4siiii", ro, 0, b"MOD0", len(ro), 0x180, 0x180, -text_size)
    struct.pack_into("<IBBHQQ", ro, 0x40, 1, 0x12, 0, 1, 8, 8)
    ro[0x58:0x60] = b"\0answer\0"
    for i, (tag, value) in enumerate(((6, text_size + 0x40), (5, text_size + 0x58), (10, 8))):
        struct.pack_into("<QQ", data, i * 16, tag, value)
    header = bytearray(256)
    header[:4] = b"NSO0"
    offset = 0
    for i, chunk in enumerate((code, ro, data)):
        struct.pack_into("<III", header, 0x10 + i * 16, offset + 256, offset, len(chunk))
        struct.pack_into("<I", header, 0x60 + i * 4, len(chunk))
        header[0xa0 + i * 32:0xc0 + i * 32] = hashlib.sha256(chunk).digest()
        offset += len(chunk)
    return bytes(header + code + ro + data)


def fixture_archive(path, with_data=True, optional=False, compressed=False):
    """Write a small plaintext test container from synthetic code and dummy bytes only."""
    modules = ["main", "sdk", "rtld", *(f"subsdk{i}" for i in range(4))]
    packages = [(0x040074F013262001, {"exefs": {m: fixture(m) for m in modules}, "romfs": {"dummy.bin": b"fixture"}})]
    if with_data:
        packages.append((0x010074F013263009, {"romfs": {"bf3.arh": b"index", "bf3.ard": b"data"}}))
    if optional:
        packages.append((0x010074F013263002, {"romfs": {"extra": b"test"}}))
    total_dirs = sum(1 + len(parts) for _, parts in packages)
    strings, records, directories, files, children, payload = [bytearray() for _ in range(6)]

    def label(text):
        pos = len(strings)
        strings.extend(text.encode("ascii"))
        return pos, len(text)

    def directory(name, first, count):
        directories.extend(struct.pack("<IIIIQ", *label(name), len(children) // 4, count, 0))
        for item in range(first, first + count):
            children.extend(struct.pack("<I", item))

    identity = hashlib.sha256()
    for tid, parts in packages:
        root = len(directories) // 24
        exefs = root + 1 if "exefs" in parts else 0xffffffff
        kind = 0 if "exefs" in parts else 2
        records.extend(struct.pack("<QIIIIB39x", tid, root, exefs, root + len(parts), 0, kind))
        identity.update(struct.pack("<QIB", tid, 0, kind))
        directory("root", root + 1, len(parts))
        for part, entries in parts.items():
            directory(part, total_dirs + len(files) // 80, len(entries))
            for name, data in sorted(entries.items()):
                stored = data
                if compressed:
                    import zstandard
                    stored = zstandard.ZstdCompressor().compress(data)
                payload.extend(bytes(-len(payload) % 16))
                files.extend(struct.pack("<IIQQQ32sB15x", *label(name), len(data), len(payload),
                                         len(stored), hashlib.sha256(data).digest(), int(compressed)))
                payload.extend(stored)
    pool = 48 + sum(map(len, (records, directories, files, children)))
    blob = (128 + pool + len(strings) + 15) & ~15
    for offset in range(16, len(files), 80):
        relative = struct.unpack_from("<Q", files, offset)[0]
        struct.pack_into("<Q", files, offset, blob + relative)
    toc = struct.pack("<4sIQQQQ8x", b"TOC\x01", len(packages), total_dirs, len(files) // 80, pool, len(strings))
    toc += records + directories + files + children + strings
    header = struct.pack("<4sHHQQ32sQQII16s32x", b"NUP\x01", 128, 1, 128, len(toc), hashlib.sha256(toc).digest(),
                         blob, blob + len(payload), len(packages), 0, identity.digest()[:16])
    path.write_bytes((header + toc).ljust(blob, b"\0") + payload)


def isolated_windows_env(source):
    # os.environ is case-insensitive on Windows but its plain dict copy is not.
    env = {key.upper(): value for key, value in source.items()
           if not key.upper().startswith(("PYTHON", "ZIG_", "DOTNET_", "XC3_", "NXRT_", "VULKAN_"))
           and key.upper() not in {"INCLUDE", "LIB", "LIBPATH", "VSINSTALLDIR", "VCINSTALLDIR", "WINDOWSSDKDIR"}}
    windir = Path(env.get("SYSTEMROOT") or env["WINDIR"])
    env["PATH"] = os.pathsep.join(map(str, (windir / "System32", windir)))
    return env


def smoke(root):
    root = root.resolve()
    app = root / "app"
    py = app / "tools/python/python.exe"
    setup = app / "engine/xc3_setup.py"
    zig = app / "tools/build/zig/zig.exe"
    env = isolated_windows_env(os.environ)
    with tempfile.TemporaryDirectory(prefix="portable test ") as temp:
        test = Path(temp)
        dump = test / "input&测试"
        run = test / "run"
        run.mkdir()
        nup = test / "synthetic input.nup"
        fixture_archive(nup)
        initial = hashlib.sha256(nup.read_bytes()).digest()
        modules = ["main", "sdk", "rtld", *(f"subsdk{i}" for i in range(4))]

        def check(*cmd):
            print("+", *cmd, flush=True)
            subprocess.run([str(arg) for arg in cmd], env=env, cwd=test, check=True)

        check(py, "-I", "-B", "-c", "import sys; assert sys.version_info[:3]==(3,13,17); "
              "import capstone,lz4.block,zstandard; from nxrecomp.config import load_game; "
              "assert len(load_game('xc3ns2').modules)==7")
        check(zig, "version")
        for script in ["analysis/nup_extract.py", "shader-cache/extract_xc3.py", "shader-cache/build_cache.py"]:
            check(py, "-X", "utf8", "-B", app / "tools" / script, "--help")
        extract = app / "tools/analysis/nup_extract.py"
        check(py, "-X", "utf8", "-B", extract, "--nup", nup, "--xc3-plan")
        for tid, part, dest in [
            ("040074F013262001", "exefs", "exefs"),
            ("040074F013262001", "romfs", "romfs"),
            ("010074F013263009", "romfs", "dlc/010074f013263009/romfs"),
        ]:
            check(py, "-X", "utf8", "-B", extract, "--nup", nup, "--tid", tid, "--part", part, "--out", dump / dest)
        if hashlib.sha256(nup.read_bytes()).digest() != initial:
            raise ValueError("installer modified read-only fixture")
        # The scratch tree deliberately contains neither a shader corpus nor a game to launch.
        check(py, "-X", "utf8", "-B", setup, "--package", "--repo", app, "--install", run,
              "--dump", dump, "--jobs", "2", "--skip", "shaders,done")
        status = json.loads((run / "setup/status.json").read_text(encoding="utf-8"))
        if not all(any(s["name"] == k and s["state"] == "done" and s["note"] != "skipped"
                       for s in status["steps"]) for k in ("doctor", "ingest", "lift", "link")):
            raise RuntimeError("missing successful setup stages")
        for m in modules:
            if not (run / f"build/lift/{m}/module_{m}.cpp").is_file() or (dump / "exefs" / m).read_bytes() != fixture(m):
                raise RuntimeError(f"missing module or modified source {m}")
        if b"xc3_rt.dll" not in (run / "xc3_boot.exe").read_bytes().lower():
            raise RuntimeError("linked program is missing the runtime import")
        check(py, "-B", "-c", "import ctypes,sys; dll=ctypes.WinDLL(sys.argv[1]); "
              "dll.xc3_rt_build_stamp.restype=ctypes.c_char_p; stamp=dll.xc3_rt_build_stamp(); "
              "print('Loaded xc3_rt.dll',stamp); assert stamp and stamp != b'unknown'", run / "xc3_rt.dll")
        check(app / "tools/spirv_harness/spirv_harness.exe", "--warp-tests", test / "synthetic")
        programs = list((test / "synthetic").glob("*.spv"))
        if len(programs) != 45:
            raise RuntimeError("missing test translations")
        check(app / "tools/spirv-val/spirv-val.exe", "--target-env", "vulkan1.3", programs[0])
        print("PASS: isolated toolchain, seven generated modules, Windows link and runtime load, synthetic shaders")


if __name__ == "__main__":
    smoke(Path(sys.argv[1]))

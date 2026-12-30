# SPDX-License-Identifier: GPL-3.0-or-later
"""Explicit P0 alternative to the unavailable nxrecomp release archive. Only uses tracked sources."""
import io
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[2]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def stage(dest):
    if dest.exists() or dest.is_symlink():
        raise FileExistsError(f"Refusing to replace {dest}. Use a fresh checkout.")
    rev = git("rev-parse", "HEAD").decode().strip()
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as temp:
        tree = Path(temp) / "source"
        tree.mkdir()
        payload = git("archive", rev + ":third_party/fefw-recomp", "recomp/nxrecomp", "recomp/include",
                      "recomp/LICENSE", "recomp/THIRD_PARTY.md")
        with tarfile.open(fileobj=io.BytesIO(payload)) as archive:
            archive.extractall(tree, filter="data")
        # Force git apply to work in this scratch tree even when it is inside the parent checkout.
        env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(tree.parent))
        for patch, options in (
            ("0001-ns2-instructions.patch", ["--exclude=recomp/nxrecomp/lift/tier2/misc.py"]),
            ("0004-code-entries-for-pointer-only-functions.patch", []),
        ):
            # The vendored tier-2 extensions already provide the misc emitters. Retain its decoder
            # and call handling (0003/0005). Use the same current profile as build.ps1 instead of 0002.
            data = git("show", f"{rev}:tools/lifter/patches/{patch}")
            subprocess.run(["git", "apply", "--no-index", *options, "-"], cwd=tree, input=data, env=env, check=True)
        profile = tree / "recomp/games/xc3ns2/config.py"
        profile.parent.mkdir(parents=True)
        profile.write_bytes(git("show", rev + ":xc3/recomp/xc3/config.py"))
        subprocess.run([sys.executable, "-I", "-B", "-c", """
import sys
sys.path.insert(0, sys.argv[1])
from nxrecomp.config import GameConfig, load_game
from nxrecomp.program import lift_module
from nxrecomp.funcs import is_adr_x30_call
cfg = load_game('xc3ns2')
assert hasattr(GameConfig, 'code_entries') and len(cfg.modules) == 7
assert {m.name for m in cfg.modules} == set(cfg.build_ids)
""", str(tree / "recomp")], cwd=tree, check=True)
        (tree / "SOURCE.txt").write_text(
            f"jacobswin/xc3-ns2-recomp {rev}\nthird_party/fefw-recomp/recomp + 0001 (CFI and NEON), "
            "0004 and xc3/recomp/xc3/config.py. P0 validation only.\n", encoding="utf-8")
        tree.rename(dest)
    print(f"Staged vendored compiler sources from {rev} at {dest}")


if __name__ == "__main__":
    stage(ROOT / "third_party/nxrecomp")

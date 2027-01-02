# SPDX-License-Identifier: GPL-3.0-or-later
"""Download one digest-pinned public Windows release. Never extract or run it."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import sys
import tempfile
import urllib.parse
import urllib.request

BASE = "https://github.com/jacobswin/xc3-ns2-recomp/releases/download"
HOSTS = {"github.com", "release-assets.githubusercontent.com", "objects.githubusercontent.com"}
LIMIT = 8 * 1024**3


class DownloadError(ValueError):
    """A fixed error safe to display in the launcher."""


def check(condition, message):
    if not condition:
        raise DownloadError(message)


class ReleaseRedirect(urllib.request.HTTPRedirectHandler):
    max_redirections = 3

    def redirect_request(self, request, fp, code, msg, headers, newurl):
        dest = urllib.parse.urlsplit(newurl)
        check(dest.scheme == "https" and dest.netloc in HOSTS and not dest.fragment,
              "Unexpected release redirect.")
        return super().redirect_request(request, fp, code, msg, headers, newurl)


def regular(path, *, directory):
    st = path.lstat()
    check(not (getattr(st, "st_file_attributes", 0) & 0x400) and
          (stat.S_ISDIR(st.st_mode) if directory else stat.S_ISREG(st.st_mode)),
          "Unsafe download location.")


def fetch(root, version, expected, size, progress, opener=None):
    check(re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}", version) and
          re.fullmatch("[0-9a-f]{64}", expected) and 0 < size <= LIMIT,
          "Invalid release metadata.")
    root = Path(os.path.abspath(root))
    for folder in (root, *root.parents):
        regular(folder, directory=True)
    check(root.parent != root, "Install in a separate folder.")
    cache = root.parent / ".xc3-downloads"
    for folder in (cache, cache / expected):
        folder.mkdir(exist_ok=True)
        regular(folder, directory=True)
        check(not os.path.samefile(root, folder), "Keep downloads outside installation.")
    name = f"XC3-Recomp-{version}-Windows-x64.zip"
    destination = cache / expected / name
    if os.path.lexists(destination):
        regular(destination, directory=False)
        with destination.open("rb") as existing:
            check(os.fstat(existing.fileno()).st_size == size and
                  hashlib.file_digest(existing, "sha256").hexdigest() == expected,
                  "Cached ZIP changed. Move it aside and retry or select the official ZIP.")
        progress(size, size)
        return True
    check(shutil.disk_usage(destination.parent).free >= size + 16 * 1024**2,
          "Insufficient free space for the ZIP.")
    progress(0, size)
    request = urllib.request.Request(f"{BASE}/v{version}/{name}",
                                     headers={"User-Agent": "XC3-Launcher", "Accept-Encoding": "identity"})
    if opener is None:
        opener = urllib.request.build_opener(ReleaseRedirect())
    temporary = None
    try:
        with opener.open(request, timeout=30) as response:
            length = response.headers.get("Content-Length")
            check(response.status == 200 and (length is None or length == str(size)) and
                  response.headers.get("Content-Encoding", "identity") == "identity",
                  "Unexpected HTTP status, ZIP size or encoding.")
            with tempfile.NamedTemporaryFile(dir=destination.parent, suffix=".part", delete=False) as out:
                temporary = Path(out.name)
                count, sha = 0, hashlib.sha256()
                while block := response.read(1024 * 1024):
                    count += len(block)
                    check(count <= size, "Release ZIP exceeds expected size.")
                    sha.update(block)
                    out.write(block)
                    progress(count, size)
                check(count == size and sha.hexdigest() == expected, "Release ZIP failed SHA-256 or size verification.")
                out.flush()
                os.fsync(out.fileno())
        # Refuse to overwrite a file that appeared during the transfer.
        if os.name == "nt":
            temporary.rename(destination)
        else:
            os.link(temporary, destination)
        return False
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def progress(done, size):
    print(json.dumps({"received": done, "total": size}), flush=True)
    # One ACK per MiB lets a cancelled or closed launcher cleanly stop the transfer.
    check(sys.stdin.readline().strip() == "continue", "Download cancelled.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install", type=Path, required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--size", type=int, required=True)
    args = parser.parse_args()
    try:
        cached = fetch(args.install, args.version, args.sha256, args.size, progress)
        print(json.dumps({"cached": cached}), flush=True)
    except Exception as exc:
        # Do not surface signed redirect queries, local paths or proxy diagnostics.
        print(json.dumps({"error": str(exc) if isinstance(exc, DownloadError) else
                          "Could not download the official ZIP. Check the network and folder permissions."}), flush=True)
        raise SystemExit(1)

# SPDX-License-Identifier: GPL-3.0-or-later
"""Offline, verified, incremental update of XC3 portable payloads."""
import argparse
from contextlib import contextmanager, nullcontext
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import sys
import zipfile

FILES = {"xc3-launcher.exe", "xc3-isolated.flag", "PAYLOAD-VERSION",
         "SOURCE.txt", "README.txt", "Get-XC3Evidence.ps1", "RELEASE-NOTES.md",
         "Update-XC3.ps1", "INCREMENTAL-UPDATE.md", "app/.payload", "SHA256SUMS"}
DIRS = ("app/runtime/", "app/tools/", "app/engine/", "app/xc3/",
        "app/third_party/", "licenses/", "fonts/")
REQUIRED = {"xc3-launcher.exe", "xc3-isolated.flag", "PAYLOAD-VERSION", "SOURCE.txt", "app/.payload"}
SHA = re.compile(r"[0-9a-f]{64}")
VER = re.compile(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-rc\.(0|[1-9]\d*))?")
DEVICE = re.compile(r"(con|prn|aux|nul|com[1-9¹²³]|lpt[1-9¹²³])(?:\..*)?", re.I)


def check(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def managed(name):
    p = PurePosixPath(name)
    check(name == p.as_posix() and not p.is_absolute() and name != "." and
          all(part not in (".", "..") and part[-1] not in " ." and
              not any(ord(c) < 32 or c in '<>:"\\|?*' for c in part) and
              not DEVICE.fullmatch(part) for part in p.parts), "Unsafe path")
    check(name in FILES or name.startswith(DIRS), "Path outside portable payload")


def safe(p):
    if p.exists() or p.is_symlink():
        st = p.lstat()
        check(not stat.S_ISLNK(st.st_mode) and not getattr(st, "st_file_attributes", 0) & 0x400,
              "Symbolic link/reparse point refused")
    return p


def at(root, name):
    managed(name)
    p = root
    for part in PurePosixPath(name).parts:
        p = safe(p / part)
    return p


def current(root, name):
    p = at(root, name)
    if p.exists():
        check(p.is_file(), "Managed path is not a file")
        return digest(p)


def manifest(data):
    items, seen = {}, set()
    for line in data.decode("utf-8").splitlines():
        h, sep, name = line.partition("  ")
        managed(name)
        check(sep and SHA.fullmatch(h) and name.casefold() not in seen and name != "SHA256SUMS",
              "Invalid/ambiguous SHA256SUMS")
        items[name] = h
        seen.add(name.casefold())
    check(REQUIRED <= items.keys(), "Incomplete portable payload")
    items["SHA256SUMS"] = hashlib.sha256(data).hexdigest()
    return items


def version(value):
    m = VER.fullmatch(value)
    check(m, "Unsupported version")
    a, b, c, rc = m.groups()
    return int(a), int(b), int(c), rc is None, int(rc or 0)


def identity(read):
    label = read("PAYLOAD-VERSION").decode().strip()
    metadata = json.loads(read("app/.payload"))
    commit = metadata.get("commit", "")
    check(metadata.get("version") == label and re.fullmatch(r"[0-9a-f]{40}", commit),
          "Inconsistent source identity")
    check(f"https://github.com/jacobswin/xc3-ns2-recomp/tree/{commit}" in
          read("SOURCE.txt").decode(), "Unexpected source repository/revision")
    return label, commit


def plan(root, z):
    entries, seen, prefix, total = {}, set(), None, 0
    for info in z.infolist():
        top, sep, name = info.filename.partition("/")
        check(sep and re.fullmatch(r"XC3-Test-[0-9a-f]{7}", top) and
              (prefix is None or top == prefix), "Unexpected archive root")
        prefix = top
        managed(name)
        check(not info.is_dir() and name.casefold() not in seen and
              not stat.S_ISLNK(info.external_attr >> 16), "Invalid/duplicate ZIP entry")
        seen.add(name.casefold())
        entries[name] = info
        total += info.file_size
        check(total <= 8 * 1024**3 and len(entries) <= 100000, "Archive exceeds limits")
    check("SHA256SUMS" in entries and entries["SHA256SUMS"].file_size <= 32 * 1024**2,
          "Missing/oversized archive manifest")
    read = lambda name: z.read(entries[name])
    incoming = manifest(read("SHA256SUMS"))
    check(incoming.keys() == entries.keys(), "Archive/manifest mismatch")
    for name, h in incoming.items():
        with z.open(entries[name]) as stream:
            check(hashlib.file_digest(stream, "sha256").hexdigest() == h, "Archive member hash mismatch")
    label, commit = identity(read)
    check(prefix == "XC3-Test-" + commit[:7] and version(label)[3], "Not a stable candidate bundle")
    old = manifest(at(root, "SHA256SUMS").read_bytes())
    for key in REQUIRED:
        check(current(root, key) == old[key], "Installed identity changed")
    old_label, old_commit = identity(lambda name: at(root, name).read_bytes())
    check(version(label) > version(old_label) or (label, commit) == (old_label, old_commit),
          "Downgrade or conflicting same-version revision refused")
    check(len({n.casefold() for n in old.keys() | incoming.keys()}) ==
          len(old.keys() | incoming.keys()), "Case-only rename refused")
    changes = []
    for name in sorted(old.keys() | incoming.keys(), key=lambda n: (n == "SHA256SUMS", n)):
        before, after = old.get(name), incoming.get(name)
        check(current(root, name) == before,
              "Modified/missing managed file or untracked collision: " + name)
        if before != after:
            changes.append({"name": name, "old": before, "new": after})
    return changes, entries, old_label, label


def transaction(root):
    return root.parent / ("." + root.name + ".xc3-update")



@contextmanager
def mutation_lock(root):
    # OS-held byte/file lock releases on process death; no stale-lock deletion needed.
    p = safe(transaction(root).with_suffix(".xc3-update.lock"))
    with p.open("a+b") as handle:
        handle.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            try:
                yield
            finally:
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            try:
                yield
            finally:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def durable_copy(src, dest, expected):
    dest.parent.mkdir(parents=True, exist_ok=True)
    with src, dest.open("xb") as out:
        shutil.copyfileobj(src, out)
        out.flush()
        os.fsync(out.fileno())
    check(digest(dest) == expected, "Staged/backup hash mismatch")


def journal_write(tx, journal):
    tmp = safe(tx / "journal.tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(journal, f, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, tx / "journal.json")



def describe(changes, old, new, *, state=None):
    names = [i["name"] for i in changes]
    potential = set()
    if any(n.startswith(("app/runtime/", "app/xc3/", "app/tools/", "app/engine/", "app/third_party/")) for n in names):
        potential.update(("link", "shaders", "prefill"))
    if any(n.startswith(("app/xc3/sites/", "app/tools/build/", "app/tools/python/",
                         "app/third_party/", "app/engine/")) for n in names):
        potential.add("lift")
    return {"old": old, "new": new, "state": state, "changes": changes,
            "potential_rebuild": sorted(potential),
            "added": sum(i["old"] is None for i in changes),
            "removed": sum(i["new"] is None for i in changes),
            "replaced": sum(i["new"] is not None and i["old"] is not None for i in changes)}


def rollback_info(root):
    tx = safe(transaction(root))
    safe(tx / "backup")
    j = json.loads(safe(tx / "journal.json").read_text(encoding="utf-8"))
    check(j["state"] in ("prepared", "committed", "rolled-back"), "Invalid transaction state")
    seen = set()
    changes = []
    for item in j["changes"]:
        name, old, new = item["name"], item["old"], item["new"]
        managed(name)
        check(name.casefold() not in seen and old != new and
              all(v is None or SHA.fullmatch(v) for v in (old, new)), "Invalid transaction journal")
        seen.add(name.casefold())
        actual = current(root, name)
        check(actual in (old, new), "Target changed since update: " + name)
        if old:
            check(current(tx / "backup", name) == old, "Backup missing/corrupt: " + name)
        if actual != old:
            changes.append({"name": name, "old": actual, "new": old})
    return describe(changes, None, None, state=j["state"])


def create_bridge(root):
    """Stage only the verified, current generic Python runtime outside the target.
    No candidate program or user data is executed or copied.
    """
    import tempfile
    hashes = manifest(at(root, "SHA256SUMS").read_bytes())
    essentials = {"Update-XC3.ps1", "app/engine/portable_update.py", "app/tools/python/python.exe"}
    check(essentials <= hashes.keys(), "This package lacks the portable handoff tools")
    names = [n for n in hashes if n in essentials or
             (n.startswith("app/tools/python/") and
              not n.startswith("app/tools/python/Lib/site-packages/"))]
    needed = sum(at(root, n).stat().st_size for n in names)
    check(shutil.disk_usage(root.parent).free >= needed + 16 * 1024**2,
          "Insufficient space for external updater")
    for n in names:
        check(current(root, n) == hashes[n], "Updater component modified: " + n)
    bridge = Path(tempfile.mkdtemp(prefix=".xc3-handoff-", dir=root.parent))
    for n in names:
        with at(root, n).open("rb") as source:
            durable_copy(source, at(bridge, n), hashes[n])
    return bridge


def rollback(root):
    tx = safe(transaction(root))
    safe(tx / "backup")
    safe(tx / "stage")
    j = json.loads(safe(tx / "journal.json").read_text(encoding="utf-8"))
    check(j["state"] in ("prepared", "committed", "rolled-back"), "Invalid transaction state")
    seen = set()
    for item in j["changes"]:
        name, old, new = item["name"], item["old"], item["new"]
        managed(name)
        check(name.casefold() not in seen and old != new and
              all(v is None or SHA.fullmatch(v) for v in (old, new)), "Invalid transaction journal")
        seen.add(name.casefold())
        check(current(root, name) in (old, new), "Target changed since update: " + name)
        if old:
            check(current(tx / "backup", name) == old, "Backup missing/corrupt: " + name)
    for item in reversed(j["changes"]):
        name, old = item["name"], item["old"]
        p = at(root, name)
        if current(root, name) == old:
            continue
        if old is None:
            p.unlink()
        else:
            staged = at(tx / "stage", name)
            if staged.exists():
                staged.unlink()
            with at(tx / "backup", name).open("rb") as source:
                durable_copy(source, staged, old)
            p.parent.mkdir(parents=True, exist_ok=True)
            os.replace(staged, p)
        check(current(root, name) == old, "Rollback verification failed")
    j["state"] = "rolled-back"
    journal_write(tx, j)


def apply(root, z, changes, entries):
    tx = transaction(root)
    check(not tx.exists() and not tx.is_symlink(), "Existing transaction; recover or archive first")
    needed = sum((at(root, i["name"]).stat().st_size if i["old"] else 0) +
                 (entries[i["name"]].file_size if i["new"] else 0) for i in changes)
    check(shutil.disk_usage(root.parent).free >= needed + max(needed // 10, 16 * 1024**2),
          "Insufficient staging/backup disk space")
    tx.mkdir()
    with (tx / "staging.json").open("x", encoding="utf-8") as marker:
        json.dump({"state": "staging", "old_manifest_sha256": current(root, "SHA256SUMS"), "changes": changes}, marker)
        marker.flush()
        os.fsync(marker.fileno())
    (tx / "stage").mkdir()
    (tx / "backup").mkdir()
    j = {"state": "prepared", "changes": changes}
    # No installed file changes until all new bytes and backups are verified.
    for item in changes:
        name, old, new = item["name"], item["old"], item["new"]
        if old:
            with at(root, name).open("rb") as source:
                durable_copy(source, at(tx / "backup", name), old)
        if new:
            with z.open(entries[name]) as source:
                durable_copy(source, at(tx / "stage", name), new)
    journal_write(tx, j)
    try:
        for item in changes:
            name, old, new = item["name"], item["old"], item["new"]
            check(current(root, name) == old, "Target changed during update: " + name)
            target = at(root, name)
            if new is None:
                target.unlink()
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                os.replace(at(tx / "stage", name), target)
            check(current(root, name) == new, "Updated target failed verification")
        j["state"] = "committed"
        journal_write(tx, j)
    except (OSError, ValueError):
        rollback(root)
        raise


def archive_info(root):
    """Read-only disposition of the current transaction. Never infer missing journal safety."""
    tx = safe(transaction(root))
    if not tx.exists():
        return {"state": "none", "can_archive": False, "next_update_ready": True}
    check(tx.is_dir(), "Invalid transaction directory")
    journal = safe(tx / "journal.json")
    if journal.exists():
        raw = journal.read_bytes()
        j = json.loads(raw)
        state = j["state"]
        check(state in ("prepared", "committed", "rolled-back"), "Unknown transaction state")
        info = {"state": state, "can_archive": False, "next_update_ready": False,
                "identity": hashlib.sha256(raw).hexdigest(), "entries": len(j["changes"])}
        if state == "prepared":
            return info
        # Reuse rollback's strict validation of every managed path and backup.
        rollback_info(root)
        key = "new" if state == "committed" else "old"
        check(all(current(root, i["name"]) == i[key] for i in j["changes"]),
              "Installed files do not match the completed transaction state")
        info["can_archive"] = True
        return info
    # No journal can mean a crash while staging, OR a missing/corrupt journal.
    # Archive only when a durable pre-mutation marker proves the complete old manifest.
    marker = safe(tx / "staging.json")
    if not marker.is_file():
        return {"state": "unverified", "can_archive": False, "next_update_ready": False}
    raw = marker.read_bytes()
    m = json.loads(raw)
    check(m.get("state") == "staging" and SHA.fullmatch(m.get("old_manifest_sha256", "")),
          "Invalid staging marker")
    data = at(root, "SHA256SUMS").read_bytes()
    check(hashlib.sha256(data).hexdigest() == m["old_manifest_sha256"],
          "Installed manifest changed since staging")
    hashes = manifest(data)
    check(all(current(root, n) == h for n, h in hashes.items()),
          "Installed managed files changed since staging")
    seen = set()
    for item in m["changes"]:
        name, before, after = item["name"], item["old"], item["new"]
        managed(name)
        check(name.casefold() not in seen and before == hashes.get(name) and before != after and
              (after is None or SHA.fullmatch(after)), "Invalid staging plan")
        seen.add(name.casefold())
        check(current(root, name) == before, "Planned file changed since staging: " + name)
    return {"state": "staging", "can_archive": True, "next_update_ready": False,
            "identity": hashlib.sha256(raw).hexdigest(), "entries": 0}


def archive(root, expected_identity=None):
    import uuid
    info = archive_info(root)
    check(info["can_archive"], "Recover incomplete/unverified transaction first")
    if expected_identity is not None:
        check(info["identity"] == expected_identity, "Transaction changed; preview again")
    tx = safe(transaction(root))
    dest = tx.with_name(tx.name + "-" + uuid.uuid4().hex[:12])
    tx.rename(dest)
    check(not tx.exists() and dest.is_dir(), "Archive verification failed")
    return {"state": info["state"], "archived": str(dest), "next_update_ready": True}


def inside(path, root):
    """Canonical paths plus file identity cover Windows short-name aliases."""
    target = path.resolve(strict=True)
    return target.is_relative_to(root) or any(p.is_dir() and os.path.samefile(root, p) for p in target.parents)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install", type=Path, required=True)
    parser.add_argument("--bundle", type=Path)
    parser.add_argument("--expected-sha256")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--apply", action="store_true")
    action.add_argument("--rollback", action="store_true")
    action.add_argument("--archive-transaction", action="store_true")
    parser.add_argument("--expected-version")
    parser.add_argument("--json-preview", action="store_true")
    parser.add_argument("--rollback-preview", action="store_true")
    parser.add_argument("--create-bridge", action="store_true")
    parser.add_argument("--archive-preview", action="store_true")
    parser.add_argument("--expected-transaction")
    args = parser.parse_args()
    try:
        root = Path(os.path.abspath(args.install))
        for p in (root, *root.parents):
            safe(p)
            check(p.is_dir(), "Target must be an existing ordinary directory")
        # Validate the user-visible path before canonicalizing (never hide a reparse point).
        root = root.resolve(strict=True)
        for p in (root, *root.parents):
            safe(p)
        check(not (args.apply or args.rollback) or not inside(Path(__file__), root), "Run updater outside target")
        with mutation_lock(root) if args.apply or args.rollback or args.archive_transaction else nullcontext():
            if args.archive_preview:
                print(json.dumps(archive_info(root)))
            elif args.rollback_preview:
                report = rollback_info(root)
                if args.create_bridge and report["changes"]:
                    report["bridge"] = str(create_bridge(root))
                print(json.dumps(report))
            elif args.rollback:
                rollback(root)
                print("Rollback verified.")
            elif args.archive_transaction:
                result = archive(root, args.expected_transaction)
                print(json.dumps(result) if args.json_preview else "Transaction archived; backup retained at " + result["archived"])
            else:
                check(args.bundle and args.expected_sha256 and SHA.fullmatch(args.expected_sha256.lower()),
                      "Bundle and independently obtained SHA256 required")
                check(not inside(args.bundle, root), "Keep bundle outside target")
                with args.bundle.open("rb") as stream:
                    check(hashlib.file_digest(stream, "sha256").hexdigest() == args.expected_sha256.lower(),
                          "ZIP SHA256 does not match expected digest")
                    stream.seek(0)
                    with zipfile.ZipFile(stream) as z:
                        changes, entries, old, new = plan(root, z)
                        check(not args.expected_version or new == args.expected_version, "Candidate version does not match release metadata")
                        if args.json_preview or args.create_bridge:
                            report = describe(changes, old, new)
                            report["transaction_pending"] = transaction(root).exists() or transaction(root).is_symlink()
                            check(not args.create_bridge or not report["transaction_pending"], "Previous transaction must be recovered or archived")
                            if args.create_bridge and changes:
                                report["bridge"] = str(create_bridge(root))
                            print(json.dumps(report))
                            return 0
                        print(f"{old} -> {new}: {len(changes)} managed changes.")
                        for item in changes:
                            print(("ADD" if item["old"] is None else "REMOVE" if item["new"] is None else "REPLACE"),
                                  item["name"])
                        if args.apply and changes:
                            apply(root, z, changes, entries)
                            print("Update verified. Rollback retained; use launcher Setup for required rebuild.")
                        else:
                            print("No installed files changed.")
        return 0
    except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile) as error:
        print("Update refused/failed: " + str(error), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

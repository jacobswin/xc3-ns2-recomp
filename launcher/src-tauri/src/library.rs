// SPDX-License-Identifier: GPL-3.0-or-later
//! Local-only library operations. Only publish a tree after all files verify.
use crate::{ini::Ini, settings};
use std::{
    fs,
    io::{self, Read},
    path::{Path, PathBuf},
    time::{SystemTime, UNIX_EPOCH},
};

fn error(msg: &str) -> io::Error {
    io::Error::new(io::ErrorKind::InvalidInput, msg)
}
fn plain(path: &Path) -> io::Result<fs::Metadata> {
    let m = fs::symlink_metadata(path)?;
    #[cfg(windows)]
    {
        use std::os::windows::fs::MetadataExt;
        if m.file_attributes() & 0x400 != 0 {
            return Err(error("Junctions are not supported"));
        }
    }
    if m.is_symlink() || !(m.is_file() || m.is_dir()) {
        return Err(error("Only regular files and directories are supported"));
    }
    Ok(m)
}
fn folder(path: &Path) -> io::Result<()> {
    if !plain(path)?.is_dir() {
        return Err(error("Expected a folder"));
    }
    Ok(())
}
fn child(dir: &Path, key: &str) -> io::Result<PathBuf> {
    let p = dir.join(key);
    if !p.try_exists()? {
        fs::create_dir(&p)?
    }
    folder(&p)?;
    Ok(p)
}
fn copy_tree(src: &Path, dst: &Path, depth: u8) -> io::Result<usize> {
    if depth > 48 {
        return Err(error("Folder nesting limit reached"));
    }
    folder(src)?;
    fs::create_dir(dst)?;
    let mut count = 0;
    for entry in fs::read_dir(src)? {
        let entry = entry?;
        let from = entry.path();
        let to = dst.join(entry.file_name());
        if plain(&from)?.is_dir() {
            count += copy_tree(&from, &to, depth + 1)?;
            continue;
        }
        let size = fs::copy(&from, &to)?;
        let mut a = fs::File::open(&from)?;
        let mut b = fs::File::open(&to)?;
        let (mut x, mut y) = ([0u8; 8192], [0u8; 8192]);
        if size != a.metadata()?.len() || size != b.metadata()?.len() {
            return Err(error("Copy length changed"));
        }
        loop {
            let n = a.read(&mut x)?;
            if n == 0 {
                break;
            }
            b.read_exact(&mut y[..n])?;
            if x[..n] != y[..n] {
                return Err(error("Copy verification failed"));
            }
        }
        count += 1;
    }
    Ok(count)
}
fn stamp() -> u128 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap_or_default()
        .as_nanos()
}
fn stage(src: &Path, parent: &Path) -> io::Result<PathBuf> {
    folder(src)?;
    if parent.canonicalize()?.starts_with(src.canonicalize()?) {
        return Err(error("Choose a separate source folder"));
    }
    let tmp = parent.join(format!(".partial-{}", stamp()));
    match copy_tree(src, &tmp, 0) {
        Ok(n) if n > 0 => Ok(tmp),
        result => {
            let _ = fs::remove_dir_all(&tmp);
            Err(result.err().unwrap_or_else(|| error("Source has no files")))
        }
    }
}
fn ini(dir: &Path) -> io::Result<Ini> {
    let p = dir.join("nxrt.ini");
    if !p.try_exists()? {
        return Ok(Ini::empty());
    }
    plain(&p)?;
    Ok(Ini::parse(&fs::read_to_string(p)?))
}
fn saves(dir: &Path) -> io::Result<PathBuf> {
    let name = ini(dir)?.get("fs", "save_dir").unwrap_or_default();
    if !name.is_empty() && Path::new(&name) != Path::new("save") {
        return Err(error("Custom save directory in use. Manage it manually."));
    }
    Ok(dir.join("save"))
}
fn dirs(p: &Path) -> io::Result<Vec<String>> {
    if !p.try_exists()? {
        return Ok(vec![]);
    }
    folder(p)?;
    let mut names = vec![];
    for entry in fs::read_dir(p)? {
        let e = entry?;
        if e.file_type()?.is_dir() && plain(&e.path())?.is_dir() {
            if let Ok(n) = e.file_name().into_string() {
                if !n.starts_with('.') {
                    names.push(n)
                }
            }
        }
    }
    names.sort_by_key(|n| n.to_lowercase());
    Ok(names)
}
pub fn backups(dir: &Path) -> io::Result<Vec<String>> {
    saves(dir)?;
    let mut names = dirs(&dir.join("save-backups"))?;
    names.retain(|n| {
        n.split_once('-').is_some_and(|(k, id)| {
            matches!(k, "auto" | "manual" | "before" | "import")
                && id.len() == 19
                && id.bytes().all(|b| b.is_ascii_digit())
        })
    });
    names.sort_by(|a, b| {
        b.split_once('-')
            .unwrap()
            .1
            .cmp(a.split_once('-').unwrap().1)
    });
    Ok(names)
}
pub fn backup(dir: &Path, import: Option<&Path>, auto: bool) -> io::Result<()> {
    let live = saves(dir)?;
    let source = import.unwrap_or(&live);
    if auto && (!live.try_exists()? || fs::read_dir(&live)?.next().is_none()) {
        return Ok(());
    }
    let root = child(dir, "save-backups")?;
    let kind = if import.is_some() {
        "import"
    } else if auto {
        "auto"
    } else {
        "manual"
    };
    let tmp = stage(source, &root)?;
    let id = format!("{kind}-{}", stamp());
    fs::rename(tmp, root.join(&id))?;
    // Never prune on a failed/empty backup or remove the fresh copy if the clock went backwards.
    if kind == "auto" {
        for old in backups(dir)?
            .into_iter()
            .filter(|n| n.starts_with("auto-") && *n != id)
            .skip(4)
        {
            let path = root.join(old);
            folder(&path)?;
            fs::remove_dir_all(path)?;
        }
    }
    Ok(())
}
pub fn restore(dir: &Path, id: &str) -> io::Result<()> {
    if !backups(dir)?.iter().any(|n| n == id) {
        return Err(error("Unknown backup"));
    }
    let root = dir.join("save-backups");
    let live = saves(dir)?;
    let exists = live.try_exists()?;
    if exists {
        folder(&live)?
    }
    let tmp = stage(&root.join(id), dir)?;
    let before = root.join(format!("before-{}", stamp()));
    if exists {
        fs::rename(&live, &before)?
    }
    if let Err(e) = fs::rename(&tmp, &live) {
        if exists {
            fs::rename(&before, &live)
                .map_err(|_| error("Restore failed. Recover original from save-backups/before-*"))?
        }
        return Err(e);
    }
    Ok(())
}
fn valid(n: &str) -> bool {
    !n.is_empty()
        && !n.starts_with('.')
        && n.trim() == n
        && !n.contains([',', ';', '#', '"', '/', '\\', ':'])
        && !n.chars().any(char::is_control)
}
pub fn import_mod(dir: &Path, src: &Path) -> io::Result<()> {
    let name = src
        .file_name()
        .and_then(|n| n.to_str())
        .filter(|n| valid(n))
        .ok_or_else(|| error("Invalid mod name"))?;
    folder(&src.join("romfs"))?;
    let target = child(dir, "mods")?.join(name);
    if target.try_exists()? {
        return Err(error("Mod already exists"));
    }
    // Stage outside mods so even a failed import cannot be mounted.
    let tmp = stage(src, dir)?;
    fs::rename(tmp, target)
}
fn list(ini: &Ini, k: &str) -> Vec<String> {
    ini.get("mods", k)
        .unwrap_or_default()
        .split(',')
        .map(str::trim)
        .filter(|n| !n.is_empty())
        .map(String::from)
        .collect()
}
pub fn mods(dir: &Path) -> io::Result<Vec<(String, bool)>> {
    let i = ini(dir)?;
    let order = list(&i, "order");
    let disabled = list(&i, "disabled");
    let mut names = dirs(&dir.join("mods"))?;
    names.retain(|n| valid(n));
    names.sort_by_key(|n| {
        order
            .iter()
            .position(|v| v.eq_ignore_ascii_case(n))
            .unwrap_or(usize::MAX)
    });
    Ok(names
        .into_iter()
        .map(|n| {
            let on = !disabled.iter().any(|v| v.eq_ignore_ascii_case(&n));
            (n, on)
        })
        .collect())
}
// Match the runtime's RomFS search order. Validate every intermediate folder
// before traversing it so a junction cannot redirect a scan outside the mod.
fn romfs_root(base: &Path) -> io::Result<Option<PathBuf>> {
    let direct = base.join("romfs");
    if direct.try_exists()? {
        folder(&direct)?;
        return Ok(Some(direct));
    }
    let mut fallback = None;
    'layout: for suffix in ["atmosphere/contents", "contents", ""] {
        let mut root = base.to_owned();
        for part in Path::new(suffix).iter() {
            root.push(part);
            if !root.try_exists()? {
                continue 'layout;
            }
            folder(&root)?;
        }
        let mut candidates = Vec::new();
        for id in dirs(&root)? {
            if id.len() == 16 && id.bytes().all(|b| b.is_ascii_hexdigit()) {
                let path = root.join(&id).join("romfs");
                if path.try_exists()? {
                    folder(&path)?;
                    if id.eq_ignore_ascii_case("010074F013262000") {
                        return Ok(Some(path));
                    }
                    candidates.push((id.to_ascii_lowercase(), path));
                }
            }
        }
        if suffix.is_empty() || fallback.is_some() {
            continue;
        }
        if let Some((_, p)) = candidates
            .iter()
            .find(|(id, _)| id.starts_with("0100ff500e34"))
        {
            fallback = Some(p.clone());
        } else if candidates.len() == 1 {
            fallback = Some(candidates.remove(0).1);
        }
    }
    Ok(fallback)
}

#[derive(serde::Serialize, Debug, Default)]
pub struct Overlap {
    pub count: usize,
    pub examples: Vec<(String, String, String)>,
}

// Report identical logical paths, never host paths. An archive can merge
// internally, so an overlap is a warning, not proof of an incompatible mod.
pub fn overlaps(dir: &Path) -> io::Result<Overlap> {
    let pending = list(&ini(dir)?, "pending_rebuild");
    let mut seen = std::collections::HashMap::new();
    let mut report = Overlap::default();
    for (name, on) in mods(dir)? {
        if !on || pending.iter().any(|v| v.eq_ignore_ascii_case(&name)) {
            continue;
        }
        let base = dir.join("mods").join(&name);
        let Some(root) = romfs_root(&base)? else {
            continue;
        };
        let mut stack = vec![PathBuf::new()];
        while let Some(rel) = stack.pop() {
            if rel.components().count() > 48 {
                return Err(error("Folder nesting limit reached"));
            }
            for e in fs::read_dir(root.join(&rel))? {
                let e = e?;
                let path = rel.join(e.file_name());
                if plain(&e.path())?.is_dir() {
                    stack.push(path);
                } else if let Some(winner) = seen.get(&path) {
                    report.count += 1;
                    if report.examples.len() < 20 {
                        report.examples.push((
                            path.to_string_lossy().replace('\\', "/"),
                            String::clone(winner),
                            name.clone(),
                        ));
                    }
                } else {
                    seen.insert(path, name.clone());
                }
            }
        }
    }
    report.examples.sort();
    Ok(report)
}

pub fn change(dir: &Path, name: &str, action: &str) -> io::Result<()> {
    let names = mods(dir)?;
    let pos = names
        .iter()
        .position(|(n, _)| n == name)
        .ok_or_else(|| error("Unknown mod"))?;
    let i = ini(dir)?;
    let (key, values) = match action {
        "enable" | "disable" => {
            let mut d = list(&i, "disabled");
            d.retain(|v| !v.eq_ignore_ascii_case(name));
            if action == "disable" {
                d.push(name.into())
            }
            ("disabled", d)
        }
        "up" | "down" => {
            let mut order: Vec<_> = names.into_iter().map(|e| e.0).collect();
            let next = if action == "up" {
                pos.saturating_sub(1)
            } else {
                (pos + 1).min(order.len() - 1)
            };
            order.swap(pos, next);
            for n in list(&i, "order") {
                if !order.iter().any(|v| v.eq_ignore_ascii_case(&n)) {
                    order.push(n)
                }
            }
            ("order", order)
        }
        _ => return Err(error("Invalid action")),
    };
    settings::apply(
        dir,
        &[settings::Edit {
            file: "game".into(),
            section: "mods".into(),
            key: key.into(),
            value: values.join(","),
        }],
    )
    .map_err(io::Error::other)
}

pub fn read_ini(dir: &Path, name: &str) -> io::Result<String> {
    if !matches!(name, "nxrt.ini" | "controls.ini") {
        return Err(error("Unknown configuration file"));
    }
    let p = dir.join(name);
    plain(&p)?;
    fs::read_to_string(p)
}
pub fn snapshot_ini(dir: &Path, name: &str) -> io::Result<()> {
    if !dir.join(name).try_exists()? {
        return Ok(());
    }
    let text = read_ini(dir, name)?;
    let root = child(dir, "config-backups")?;
    settings::write_atomic(&root.join(format!("{}-{name}", stamp())), &text)
        .map_err(io::Error::other)
}
pub fn edit(dir: &Path, name: &str, original: &str, new: &str) -> io::Result<()> {
    if original != read_ini(dir, name)? {
        return Err(error("File changed on disk. Reload before saving."));
    }
    if new.contains('\0')
        || !new
            .lines()
            .any(|l| l.trim().starts_with('[') && l.contains(']'))
    {
        return Err(error("Expected an INI document with a section"));
    }
    snapshot_ini(dir, name)?;
    let text = if original.contains("\r\n") {
        new.replace("\r\n", "\n").replace('\n', "\r\n")
    } else {
        new.to_owned()
    };
    settings::write_atomic(&dir.join(name), &text).map_err(io::Error::other)
}

#[cfg(test)]
mod tests {
    use super::*;
    fn temp() -> PathBuf {
        let p = std::env::temp_dir().join(format!("xc3-lib-{}-{}", std::process::id(), stamp()));
        fs::create_dir(&p).unwrap();
        p
    }
    #[test]
    fn prune_only_automatic_after_successful_backup() {
        let d = temp();
        let root = child(&d, "save-backups").unwrap();
        for kind in ["manual", "import", "before", "auto"] {
            for n in 0..6 {
                child(&root, &format!("{kind}-{n:019}")).unwrap();
            }
        }
        child(&root, "auto-other").unwrap();
        let live = child(&d, "save").unwrap();
        backup(&d, None, true).unwrap();
        assert_eq!(backups(&d).unwrap().len(), 24);
        fs::write(live.join("slot"), "test").unwrap();
        backup(&d, None, true).unwrap();
        let names = backups(&d).unwrap();
        assert_eq!(names.len(), 23);
        assert_eq!(names.iter().filter(|n| n.starts_with("auto-")).count(), 5);
        assert!(root.join("auto-other").is_dir());
        assert!(!root.join("auto-0000000000000000001").exists());
        assert!(root.join("auto-0000000000000000002").exists());
        assert_eq!(
            fs::read(root.join(&names[0]).join("slot")).unwrap(),
            b"test"
        );
        fs::remove_dir_all(d).unwrap();
    }

    #[test]
    fn conflict_priority_respects_disabled_and_pending_mods() {
        let d = temp();
        for (name, prefix) in [
            ("a", ""),
            ("b", "contents/010074F013262000"),
            ("c", "atmosphere/contents/0100FF500E34B001"),
            ("d", ""),
        ] {
            let root = d.join("mods").join(name).join(prefix).join("romfs/data");
            fs::create_dir_all(&root).unwrap();
            fs::write(root.join("shared.bin"), name).unwrap();
        }
        fs::write(
            d.join("nxrt.ini"),
            "[mods]\norder=b,a\ndisabled=c\npending_rebuild=d\n",
        )
        .unwrap();
        let report = overlaps(&d).unwrap();
        assert_eq!(report.count, 1);
        assert_eq!(
            report.examples[0],
            ("data/shared.bin".into(), "b".into(), "a".into())
        );
        change(&d, "a", "up").unwrap();
        assert_eq!(overlaps(&d).unwrap().examples[0].1, "a");
        change(&d, "b", "disable").unwrap();
        assert_eq!(overlaps(&d).unwrap().count, 0);
        change(&d, "c", "enable").unwrap();
        assert_eq!(overlaps(&d).unwrap().count, 1);
        fs::remove_dir_all(d).unwrap();
    }

    #[cfg(unix)]
    #[test]
    fn scan_rejects_linked_romfs() {
        let d = temp();
        let root = d.join("mods/linked");
        fs::create_dir_all(&root).unwrap();
        std::os::unix::fs::symlink(&d, root.join("romfs")).unwrap();
        assert!(overlaps(&d).is_err());
        fs::remove_dir_all(d).unwrap();
    }

    #[test]
    fn restore_keeps_original_and_rejects_traversal() {
        let d = temp();
        let s = child(&d, "save").unwrap().join("slot");
        fs::write(&s, b"one").unwrap();
        backup(&d, None, false).unwrap();
        fs::write(&s, b"two").unwrap();
        assert!(restore(&d, "../save").is_err());
        restore(&d, &backups(&d).unwrap()[0]).unwrap();
        assert_eq!(fs::read(&s).unwrap(), b"one");
        let latest = &backups(&d).unwrap()[0];
        assert!(latest.starts_with("before-"));
        assert_eq!(
            fs::read(d.join("save-backups").join(latest).join("slot")).unwrap(),
            b"two"
        );
        fs::remove_dir_all(d).unwrap();
    }
    #[test]
    fn reject_custom_save_and_empty_import() {
        let d = temp();
        let empty = child(&d, "empty").unwrap();
        assert!(backup(&d, Some(&empty), false).is_err());
        assert!(backups(&d).unwrap().is_empty());
        fs::write(d.join("nxrt.ini"), "[fs]\nsave_dir=../other").unwrap();
        assert!(backup(&d, None, true).is_err());
        fs::remove_dir_all(d).unwrap();
    }
    #[test]
    fn mod_priority_preserves_uninstalled_and_unknown_keys() {
        let d = temp();
        let root = child(&d, "mods").unwrap();
        for n in ["a", "b"] {
            child(&root, n).unwrap();
        }
        let p = d.join("nxrt.ini");
        fs::write(
            &p,
            "[mods]\norder = b,absent\ndisabled = absent\nother = abc\n",
        )
        .unwrap();
        change(&d, "a", "up").unwrap();
        change(&d, "b", "disable").unwrap();
        assert_eq!(
            mods(&d).unwrap(),
            vec![("a".to_string(), true), ("b".to_string(), false)]
        );
        let i = ini(&d).unwrap();
        assert_eq!(list(&i, "order"), ["a", "b", "absent"]);
        assert_eq!(list(&i, "disabled"), ["absent", "b"]);
        assert_eq!(list(&i, "other"), ["abc"]);
        assert!(change(&d, "../", "up").is_err());
        fs::remove_dir_all(d).unwrap();
    }
    #[test]
    fn import_requires_romfs_and_never_overwrites() {
        let d = temp();
        let src = child(&d, "extra").unwrap();
        assert!(import_mod(&d, &src).is_err());
        fs::write(child(&src, "romfs").unwrap().join("a"), "sample").unwrap();
        import_mod(&d, &src).unwrap();
        assert!(import_mod(&d, &src).is_err());
        assert!(import_mod(&d, &d).is_err());
        fs::remove_dir_all(d).unwrap();
    }
    #[test]
    fn editor_keeps_backup_and_rejects_stale_edits() {
        let d = temp();
        let name = "controls.ini";
        let old = "[pad]\r\nrumble=0\r\n";
        fs::write(d.join(name), old).unwrap();
        edit(&d, name, old, "[pad]\nrumble=1").unwrap();
        assert!(edit(&d, name, old, "[pad]").is_err());
        assert!(read_ini(&d, "../nxrt.ini").is_err());
        let p = fs::read_dir(d.join("config-backups"))
            .unwrap()
            .next()
            .unwrap()
            .unwrap()
            .path();
        assert_eq!(fs::read_to_string(p).unwrap(), old);
        assert!(read_ini(&d, name).unwrap().contains("\r\n"));
        fs::remove_dir_all(d).unwrap();
    }
    #[cfg(unix)]
    #[test]
    fn refuses_symlinks() {
        let d = temp();
        let src = child(&d, "save").unwrap();
        std::os::unix::fs::symlink(&d, src.join("loop")).unwrap();
        assert!(backup(&d, None, false).is_err());
        assert!(backups(&d).unwrap().is_empty());
        fs::remove_dir_all(d).unwrap();
    }
}

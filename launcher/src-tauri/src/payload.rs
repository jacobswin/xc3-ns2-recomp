// SPDX-License-Identifier: GPL-3.0-or-later
//! Payload folders for the startup layout check. This module handles local package files.
//! Launcher-only release checks and installation are handled separately by the updater.

use std::fs;
use std::path::Path;

/// The payload folders a package ships: the ones that live in <install>/app. Everything else a package carries (fonts/,
/// licenses/, locales/, the launcher, README.txt) stays at the root, next to xc3_boot.exe and the player's own files.
pub const PAYLOAD_DIRS: [&str; 5] = ["runtime", "tools", "engine", "xc3", "third_party"];

/// Deletes the flat payload folders a package unpacked at the root still has, once the app/ layout is complete and in place.
/// Only the 5 known names, never a walk of the root, and never a junction. Best effort, one folder at a time: one that
/// cannot be removed (a file held open, a permission) is logged and the rest still go.
pub(crate) fn drop_flat_payload(install: &Path) {
    let app = install.join("app");
    if crate::payload_root(install) != app || !app.join("runtime").join("xc3_rt.dll").is_file() {
        return; // app/ is not a complete payload: the flat copy may be the only one that works
    }
    for name in PAYLOAD_DIRS {
        let dir = install.join(name);
        let Ok(md) = fs::symlink_metadata(&dir) else { continue };
        if md.file_type().is_symlink() || !dir.is_dir() {
            continue; // exefs/ and romfs/ are junctions, and a file that shares a payload's name is not ours
        }
        if let Err(e) = fs::remove_dir_all(&dir) {
            eprintln!("[layout] could not remove the old {} ({e}); it is only disk space now", dir.display());
        }
    }
}

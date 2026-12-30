// SPDX-License-Identifier: GPL-3.0-or-later
// Exercise the actual launcher modules without linking a desktop webview.
#![allow(dead_code)]
#[path = "../../../launcher/src-tauri/src/cpu.rs"]
mod cpu;
#[path = "../../../launcher/src-tauri/src/dump.rs"]
mod dump;
#[path = "../../../launcher/src-tauri/src/ini.rs"]
mod ini;
#[path = "../../../launcher/src-tauri/src/settings.rs"]
mod settings;
#[path = "../../../launcher/src-tauri/src/setup.rs"]
mod setup;
use setup::exe_dir;
#[path = "../../../launcher/src-tauri/src/library.rs"]
mod library;

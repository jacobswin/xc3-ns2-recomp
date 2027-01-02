// SPDX-License-Identifier: GPL-3.0-or-later
//! Portable package verification and explicit external handoff. Does not update a running launcher.
use serde_json::{json, Value};
use std::{fs, path::{Path, PathBuf}, process::{Command, Stdio}, sync::Mutex};
use std::io::{BufRead, BufReader, Write};
use std::sync::atomic::{AtomicU8, Ordering};
use tauri::{AppHandle, Emitter};
use tauri_plugin_dialog::DialogExt;

#[derive(Clone, PartialEq, Eq)]
struct Asset {
    version: String,
    sha256: String,
    size: u64,
}
#[derive(Clone)]
struct Pending {
    bundle: Option<PathBuf>,
    asset: Option<Asset>,
    report: Value,
}
static PENDING: Mutex<Option<Pending>> = Mutex::new(None);

fn root() -> Result<PathBuf, String> {
    let exe = std::env::current_exe().map_err(|e| e.to_string())?;
    let root = exe.parent().ok_or("No installation directory")?.to_owned();
    if !root.join("xc3-isolated.flag").is_file() ||
        !root.join("app/engine/portable_update.py").is_file() ||
        !root.join("Update-XC3.ps1").is_file() {
        return Err("Incremental updates require a portable installation with the updater tools.".into());
    }
    Ok(root)
}

fn pwsh() -> Result<PathBuf, String> {
    if !cfg!(windows) { return Err("Windows x64 required.".into()); }
    Ok(PathBuf::from(std::env::var_os("ProgramFiles").ok_or("Program Files unavailable")?)
        .join("PowerShell/7/pwsh.exe"))
}

fn hidden(cmd: &mut Command) {
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        cmd.creation_flags(0x08000000);
    }
    cmd.stdin(Stdio::null());
}

fn output(cmd: &mut Command) -> Result<Value, String> {
    hidden(cmd);
    let out = cmd.output().map_err(|e| e.to_string())?;
    if !out.status.success() {
        return Err(String::from_utf8_lossy(&out.stderr).trim().to_owned());
    }
    serde_json::from_slice(&out.stdout).map_err(|e| e.to_string())
}

fn parse_asset(v: Value) -> Result<Asset, String> {
    let version = v["version"].as_str().ok_or("Invalid release version")?.to_owned();
    version_parts(&version)?;
    let sha256 = v["sha256"].as_str().ok_or("Invalid SHA256")?.to_owned();
    let size = v["size"].as_u64().ok_or("Invalid release ZIP size")?;
    if sha256.len() != 64 || !sha256.bytes().all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b)) ||
        size == 0 || size > 8 * 1024 * 1024 * 1024 {
        return Err("Invalid official release metadata.".into());
    }
    Ok(Asset { version, sha256, size })
}

fn release_asset() -> Result<Asset, String> {
    let mut cmd = Command::new(pwsh()?);
    cmd.args(["-NoProfile", "-NonInteractive", "-Command", concat!(
        "$ErrorActionPreference='Stop';\n", include_str!("portable_metadata.ps1"),
        "\ntry { Get-PortableAsset } catch { [Console]::Error.WriteLine($_.Exception.Message); exit 1 }")]);
    parse_asset(output(&mut cmd)?)
}

fn version_parts(label: &str) -> Result<[u32; 3], String> {
    let mut parts = label.split('.');
    let mut digits = [0; 3];
    for part in &mut digits {
        let s = parts.next().ok_or("Invalid stable version")?;
        if s.is_empty() || (s.len() > 1 && s.starts_with('0')) || !s.bytes().all(|b| b.is_ascii_digit()) {
            return Err("Invalid stable version".into());
        }
        *part = s.parse().map_err(|_| "Invalid stable version")?;
    }
    if parts.next().is_some() { return Err("Invalid stable version".into()); }
    Ok(digits)
}

fn newer_release(selected: &str, available: &str, installed: &str) -> Result<(), String> {
    if selected != available { return Err("Release changed. Check again.".into()); }
    let (core, candidate) = match installed.split_once("-rc.") {
        Some((core, rc)) if !rc.starts_with('0') && rc.parse::<u32>().is_ok() => (core, true),
        _ => (installed, false),
    };
    let current = version_parts(core)?;
    let next = version_parts(available)?;
    if next < current || (next == current && !candidate) {
        return Err("No newer stable release.".into());
    }
    Ok(())
}

// Downloading only writes a verified ZIP beside the install. It cannot authorize an install.
static DOWNLOAD: AtomicU8 = AtomicU8::new(0);
struct DownloadGuard;
impl Drop for DownloadGuard {
    fn drop(&mut self) { DOWNLOAD.store(0, Ordering::SeqCst); }
}

#[tauri::command]
pub fn portable_cancel_download() {
    let _ = DOWNLOAD.compare_exchange(1, 2, Ordering::SeqCst, Ordering::SeqCst);
}

fn fetch_zip(app: &AppHandle, root: &Path, asset: &Asset) -> Result<(PathBuf, bool), String> {
    let mut cmd = Command::new(root.join("app/tools/python/python.exe"));
    hidden(&mut cmd);
    let mut child = cmd.args(["-I", "-B", "-X", "utf8"]).arg(root.join("app/engine/portable_download.py"))
        .arg("--install").arg(root).arg("--version").arg(&asset.version)
        .arg("--sha256").arg(&asset.sha256).arg("--size").arg(asset.size.to_string())
        .stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::null())
        .spawn().map_err(|e| e.to_string())?;
    let mut input = child.stdin.take().ok_or("Download unavailable")?;
    let mut cached = None;
    let mut failure = None;
    let stdout = child.stdout.take().ok_or("Download unavailable")?;
    for line in BufReader::new(stdout).lines() {
        let Some(value) = line.ok().and_then(|s| serde_json::from_str::<Value>(&s).ok()) else { break; };
        if let Some(error) = value["error"].as_str() {
            failure = Some(error.to_owned());
            break;
        }
        if let Some(value) = value["cached"].as_bool() {
            cached = Some(value);
            break;
        }
        let Some(received) = value["received"].as_u64() else { break; };
        if received > asset.size || value["total"].as_u64() != Some(asset.size) { break; }
        let _ = app.emit("portable-download-progress", json!({"received":received,"total":asset.size}));
        let reply = if DOWNLOAD.load(Ordering::SeqCst) == 2 { "stop\n" } else { "continue\n" };
        if input.write_all(reply.as_bytes()).is_err() { break; }
    }
    drop(input);
    let status = child.wait().map_err(|e| e.to_string())?;
    if DOWNLOAD.load(Ordering::SeqCst) == 2 { return Err("Download cancelled.".into()); }
    if !status.success() || cached.is_none() {
        return Err(failure.unwrap_or_else(|| "Release download failed.".into()));
    }
    let path = root.parent().ok_or("Missing download directory")?
        .join(".xc3-downloads").join(&asset.sha256)
        .join(format!("XC3-Recomp-{}-Windows-x64.zip", asset.version));
    Ok((path, cached.unwrap_or(false)))
}

#[tauri::command]
pub async fn portable_download(app: AppHandle, selected: String) -> Result<Value, String> {
    tauri::async_runtime::spawn_blocking(move || {
        DOWNLOAD.compare_exchange(0, 1, Ordering::SeqCst, Ordering::SeqCst)
            .map_err(|_| "Another download is in progress.")?;
        let _download = DownloadGuard;
        let root = root()?;
        {
            let _guard = crate::idle(&app)?;
            *PENDING.lock().map_err(|_| "Update state unavailable")? = None;
            *ARCHIVE_PENDING.lock().map_err(|_| "Archive state unavailable")? = None;
        }
        let asset = release_asset()?;
        newer_release(&selected, &asset.version, env!("CARGO_PKG_VERSION"))?;
        let (bundle, cached) = fetch_zip(&app, &root, &asset)?;
        // Do not block Play or Setup for the duration of a slow transfer.
        let _guard = crate::idle(&app)?;
        let _ = app.emit("portable-download-progress", json!({"verifying":true}));
        let report = report(&root, Some(&bundle), Some(&asset), false)?;
        if DOWNLOAD.load(Ordering::SeqCst) == 2 { return Err("Download cancelled.".into()); }
        let pending = Pending { bundle: Some(bundle), asset: Some(asset), report };
        let mut response = preview_result(&pending);
        response["cached"] = json!(cached);
        *PENDING.lock().map_err(|_| "Update state unavailable")? = Some(pending);
        Ok(response)
    }).await.map_err(|e| e.to_string())?
}

fn report(root: &Path, bundle: Option<&Path>, asset: Option<&Asset>, bridge: bool) -> Result<Value, String> {
    let mut cmd = Command::new(root.join("app/tools/python/python.exe"));
    cmd.arg("-B").arg(root.join("app/engine/portable_update.py")).arg("--install").arg(root);
    if let (Some(bundle), Some(asset)) = (bundle, asset) {
        if fs::metadata(bundle).map_err(|e| e.to_string())?.len() != asset.size {
            return Err("Selected ZIP size does not match official release.".into());
        }
        cmd.arg("--bundle").arg(bundle).arg("--expected-sha256").arg(&asset.sha256)
            .arg("--expected-version").arg(&asset.version).arg("--json-preview");
    } else if bundle.is_none() && asset.is_none() {
        cmd.arg("--rollback-preview");
    } else {
        return Err("Invalid portable update selection.".into());
    }
    if bridge { cmd.arg("--create-bridge"); }
    output(&mut cmd)
}

fn preview_result(p: &Pending) -> Value {
    json!({
        "report": p.report,
        "bundle": p.bundle.as_ref().and_then(|p| p.file_name()).map(|p| p.to_string_lossy()),
        "sha256": p.asset.as_ref().map(|a| &a.sha256),
        "rollback": p.bundle.is_none()
    })
}

#[tauri::command]
pub async fn portable_preview(app: AppHandle, rollback: bool) -> Result<Option<Value>, String> {
    tauri::async_runtime::spawn_blocking(move || {
        let _guard = crate::idle(&app)?;
        *PENDING.lock().map_err(|_| "Update state unavailable")? = None;
        *ARCHIVE_PENDING.lock().map_err(|_| "Archive state unavailable")? = None;
        let root = root()?;
        let (bundle, asset) = if rollback {
            (None, None)
        } else {
            let Some(file) = app.dialog().file().set_title("Choose official stable XC3 ZIP")
                .add_filter("Portable ZIP", &["zip"]).blocking_pick_file() else { return Ok(None); };
            let bundle = file.into_path().map_err(|e| e.to_string())?;
            (Some(bundle), Some(release_asset()?))
        };
        let report = report(&root, bundle.as_deref(), asset.as_ref(), false)?;
        let pending = Pending { bundle, asset, report };
        let response = preview_result(&pending);
        *PENDING.lock().map_err(|_| "Update state unavailable")? = Some(pending);
        Ok(Some(response))
    }).await.map_err(|e| e.to_string())?
}

fn take_bridge(report: &mut Value) -> Result<PathBuf, String> {
    let path = report.as_object_mut().ok_or("Invalid updater report")?
        .remove("bridge").and_then(|v| v.as_str().map(PathBuf::from))
        .ok_or("No verified external updater was prepared")?;
    Ok(path)
}

#[tauri::command]
pub async fn portable_handoff(app: AppHandle, rollback: bool) -> Result<String, String> {
    tauri::async_runtime::spawn_blocking(move || {
        let _guard = crate::idle(&app)?;
        let pending = PENDING.lock().map_err(|_| "Update state unavailable")?.take()
            .ok_or("Verify and preview the package first.")?;
        if pending.bundle.is_none() != rollback {
            return Err("Update/rollback selection changed. Preview again.".into());
        }
        if let Some(asset) = &pending.asset {
            if &release_asset()? != asset {
                return Err("Stable release changed. Preview again.".into());
            }
        }
        let root = root()?;
        // Recheck before creating a bridge. The updater rechecks on actual apply too.
        if report(&root, pending.bundle.as_deref(), pending.asset.as_ref(), false)? != pending.report {
            return Err("Installation or update changed. Preview again.".into());
        }
        if pending.report["changes"].as_array().map_or(true, |a| a.is_empty()) {
            return Err("No files need changing.".into());
        }
        if !rollback && pending.report["transaction_pending"].as_bool() == Some(true) {
            return Err("Previous transaction must be recovered or archived.".into());
        }
        let mut fresh = report(&root, pending.bundle.as_deref(), pending.asset.as_ref(), true)?;
        let bridge = take_bridge(&mut fresh)?;
        if fresh != pending.report {
            return Err("Installation or update changed while preparing. No files were updated.".into());
        }
        // Strictly constrain returned location to the newly created sibling directory.
        let bridge_parent = bridge.parent().and_then(|p| fs::canonicalize(p).ok());
        let root_parent = root.parent().and_then(|p| fs::canonicalize(p).ok());
        if bridge_parent.is_none() || bridge_parent != root_parent ||
            !bridge.file_name().and_then(|n| n.to_str()).is_some_and(|n| n.starts_with(".xc3-handoff-")) {
            return Err("Invalid handoff location.".into());
        }
        let script = bridge.join("portable_handoff.ps1");
        fs::OpenOptions::new().create_new(true).write(true).open(&script).map_err(|e| e.to_string())?
            .write_all(include_bytes!("portable_handoff.ps1")).map_err(|e| e.to_string())?;
        let mut cmd = Command::new(pwsh()?);
        // A visible independent console is required so the user sees the result and can cancel.
        #[cfg(windows)]
        {
            use std::os::windows::process::CommandExt;
            cmd.creation_flags(0x00000010);
        }
        cmd.args(["-NoProfile", "-NoExit", "-File"]).arg(script)
            .current_dir(&bridge)
            .env("XC3_HANDOFF_INSTALL", &root)
            .env("XC3_HANDOFF_ACTION", if rollback { "rollback" } else { "apply" })
            .env("XC3_HANDOFF_BUNDLE", pending.bundle.as_deref().unwrap_or(Path::new("")))
            .env("XC3_HANDOFF_SHA256", pending.asset.as_ref().map_or("", |a| &a.sha256))
            .spawn().map_err(|e| e.to_string())?;
        // Never exit/kill the current launcher or apply unverified binaries in-process.
        Ok(bridge.to_string_lossy().into_owned())
    }).await.map_err(|e| e.to_string())?
}


static ARCHIVE_PENDING: Mutex<Option<String>> = Mutex::new(None);

fn archive_command(root: &Path, expected: Option<&str>) -> Result<Value, String> {
    let mut cmd = Command::new(root.join("app/tools/python/python.exe"));
    cmd.arg("-B").arg(root.join("app/engine/portable_update.py")).arg("--install").arg(root);
    if let Some(identity) = expected {
        cmd.arg("--archive-transaction").arg("--expected-transaction").arg(identity).arg("--json-preview");
    } else {
        cmd.arg("--archive-preview");
    }
    output(&mut cmd)
}

#[tauri::command]
pub async fn portable_archive_preview(app: AppHandle) -> Result<Value, String> {
    tauri::async_runtime::spawn_blocking(move || {
        let _guard = crate::idle(&app)?;
        *ARCHIVE_PENDING.lock().map_err(|_| "Archive state unavailable")? = None;
        *PENDING.lock().map_err(|_| "Update state unavailable")? = None;
        let view = archive_command(&root()?, None)?;
        if view["can_archive"].as_bool() == Some(true) {
            let identity = view["identity"].as_str().ok_or("Missing transaction identity")?;
            *ARCHIVE_PENDING.lock().map_err(|_| "Archive state unavailable")? = Some(identity.to_owned());
        }
        Ok(view)
    }).await.map_err(|e| e.to_string())?
}

#[tauri::command]
pub async fn portable_archive_confirm(app: AppHandle) -> Result<Value, String> {
    tauri::async_runtime::spawn_blocking(move || {
        let _guard = crate::idle(&app)?;
        let identity = ARCHIVE_PENDING.lock().map_err(|_| "Archive state unavailable")?.take()
            .ok_or("Preview an eligible transaction first.")?;
        // Python takes the mutation lock and validates the exact transaction identity,
        // current payload hashes and backup before renaming the sibling directory.
        let result = archive_command(&root()?, Some(&identity))?;
        if result["next_update_ready"].as_bool() != Some(true) || !result["archived"].is_string() {
            return Err("Could not verify archive result.".into());
        }
        Ok(result)
    }).await.map_err(|e| e.to_string())?
}


#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn rejects_invalid_metadata_digest_and_size() {
        assert!(parse_asset(json!({"version":"0.2.0","sha256":"no","size":1})).is_err());
        let digest = "a".repeat(64);
        assert!(parse_asset(json!({"version":"0.2.0","sha256":digest,"size":0})).is_err());
        assert!(parse_asset(json!({"version":"0.2.0","sha256":"a".repeat(64),"size":1})).is_ok());
    }
    #[test]
    fn only_use_the_selected_newer_stable_including_the_matching_final() {
        for v in ["0.2.0-rc.1", "../2.3", "0.02.0", "1.2.3.4", "1.2.+3", "0.2.0/"] {
            assert!(version_parts(v).is_err(), "{v}");
        }
        assert!(newer_release("0.1.0", "0.1.0", "0.1.0-rc.1").is_ok());
        assert!(newer_release("0.10.0", "0.10.0", "0.9.0").is_ok());
        assert!(newer_release("0.2.0", "0.2.1", "0.1.0").is_err());
        assert!(newer_release("0.1.0", "0.1.0", "0.1.0").is_err());
        assert!(newer_release("0.1.0", "0.1.0", "0.2.0-rc.1").is_err());
    }
    #[test]
    fn extracts_bridge_without_changing_preview_comparison() {
        let before = json!({"changes":[{"name":"app/runtime/xc3_rt.dll"}]});
        let mut after = before.clone();
        after["bridge"] = json!("temporary");
        assert_eq!(take_bridge(&mut after).unwrap(), PathBuf::from("temporary"));
        assert_eq!(after, before);
        assert!(take_bridge(&mut after).is_err());
    }
}

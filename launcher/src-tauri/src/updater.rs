// SPDX-License-Identifier: GPL-3.0-or-later
use serde_json::Value;
use std::process::{Command, Stdio};
use tauri::AppHandle;

fn helper(action: &str) -> Result<Command, String> {
    if !cfg!(windows) {
        return Err("Launcher updates require Windows x64.".into());
    }
    let path = std::path::PathBuf::from(
        std::env::var_os("ProgramFiles").ok_or("Program Files unavailable")?,
    )
    .join("PowerShell/7/pwsh.exe");
    let mut cmd = Command::new(path);
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        cmd.creation_flags(0x08000000);
    }
    cmd.args(["-NoProfile","-NonInteractive","-Command",concat!(include_str!("update.ps1"),"\ntry { Invoke-LauncherUpdate } catch { [Console]::Error.WriteLine($_.Exception.Message); exit 1 }")])
        .stdin(Stdio::null())
        .env("XC3_UPDATE_TARGET",std::env::current_exe().map_err(|e|e.to_string())?)
        .env("XC3_UPDATE_ACTION",action)
        .env("XC3_UPDATE_VERSION",env!("CARGO_PKG_VERSION"));
    Ok(cmd)
}

#[tauri::command]
pub async fn launcher_update(
    app: AppHandle,
    selected: Option<String>,
) -> Result<Option<String>, String> {
    tauri::async_runtime::spawn_blocking(move || -> Result<Option<String>, String> {
        let _guard = if selected.is_some() {
            Some(crate::idle(&app)?)
        } else {
            None
        };
        let mut cmd = helper(if selected.is_some() { "stage" } else { "check" })?;
        if let Some(v) = &selected {
            cmd.env("XC3_UPDATE_SELECTED", v);
        }
        let out = cmd
            .output()
            .map_err(|e| format!("PowerShell 7 required: {e}"))?;
        if !out.status.success() {
            return Err(String::from_utf8_lossy(&out.stderr).trim().to_owned());
        }
        let plan: Value = serde_json::from_slice(&out.stdout).map_err(|e| e.to_string())?;
        if plan.is_null() {
            return Ok(None);
        }
        let version = plan["version"]
            .as_str()
            .ok_or("Invalid release")?
            .to_owned();
        if selected.is_some() {
            helper("swap")?
                .env("XC3_UPDATE_PID", std::process::id().to_string())
                .env("XC3_UPDATE_PLAN", plan.to_string())
                .stdout(Stdio::null())
                .stderr(Stdio::null())
                .spawn()
                .map_err(|e| e.to_string())?;
            app.exit(0);
        }
        Ok(Some(version))
    })
    .await
    .map_err(|e| e.to_string())?
}

/// Isolated bundles update as a whole. Only open this repository's fixed, stable release page.
#[tauri::command]
pub fn open_stable_release() -> Result<(), String> {
    const URL: &str = "https://github.com/jacobswin/xc3-ns2-recomp/releases/latest";
    let windows = std::env::var_os("SystemRoot").ok_or("Windows required")?;
    Command::new(std::path::PathBuf::from(windows).join("explorer.exe"))
        .arg(URL)
        .spawn()
        .map(|_| ())
        .map_err(|e| format!("{e}. {URL}"))
}

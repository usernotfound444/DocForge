#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]
use std::{
    fs,
    io::{Read, Write},
    os::windows::process::CommandExt,
    path::PathBuf,
    process::{Command, Stdio},
    time::Duration,
};
use tauri::Manager;
use wait_timeout::ChildExt;
fn input(path: &str) -> Result<PathBuf, String> {
    let p = PathBuf::from(path);
    if !p.is_absolute()
        || path.starts_with("\\\\")
        || path.get(2..).is_some_and(|v| v.contains(':'))
    {
        return Err("Choose a local drive file".into());
    }
    let meta = fs::metadata(&p).map_err(|e| e.to_string())?;
    if !meta.is_file() || meta.len() > 512 * 1024 * 1024 {
        return Err("Select a file up to 512 MiB".into());
    }
    Ok(p)
}
#[tauri::command]
async fn read(path: String) -> Result<tauri::ipc::Response, String> {
    let p = input(&path)?;
    if !matches!(
        p.extension()
            .and_then(|s| s.to_str())
            .unwrap_or_default()
            .to_lowercase()
            .as_str(),
        "pdf" | "jpg" | "jpeg" | "png" | "webp" | "json" | "txt"
    ) {
        return Err("Preview unavailable".into());
    }
    fs::read(p)
        .map(tauri::ipc::Response::new)
        .map_err(|e| e.to_string())
}
fn run(exe: PathBuf, job: serde_json::Value) -> Result<serde_json::Value, String> {
    let files = job["paths"].as_array().ok_or("No input")?;
    if (files.is_empty() && job["op"] != "Scan page") || files.len() > 500 {
        return Err("Choose 1 to 500 files".into());
    }
    for file in files {
        input(file.as_str().ok_or("Invalid input")?)?;
    }
    let data = serde_json::to_vec(&job).map_err(|e| e.to_string())?;
    if data.len() > 15_000_000 {
        return Err("Edit list too large".into());
    }
    let mut child = Command::new(exe)
        .creation_flags(0x08000000)
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::null())
        .spawn()
        .map_err(|e| format!("Document engine: {e}"))?;
    let mut stdin = child.stdin.take().ok_or("No input pipe")?;
    let mut stdout = child.stdout.take().ok_or("No output pipe")?;
    let pipe = std::thread::spawn(move || {
        stdin.write_all(&data)?;
        drop(stdin);
        let mut output = Vec::new();
        stdout.read_to_end(&mut output)?;
        Ok::<_, std::io::Error>(output)
    });
    if child
        .wait_timeout(Duration::from_secs(900))
        .map_err(|e| e.to_string())?
        .is_none()
    {
        let _ = child.kill();
        let _ = child.wait();
        return Err("Worker time limit reached".into());
    }
    let bytes = pipe
        .join()
        .map_err(|_| "Engine disconnected")?
        .map_err(|e| e.to_string())?;
    serde_json::from_slice(&bytes).map_err(|_| "Document engine stopped unexpectedly".into())
}
#[tauri::command]
async fn process(
    app: tauri::AppHandle,
    job: serde_json::Value,
) -> Result<serde_json::Value, String> {
    let exe = app
        .path()
        .resource_dir()
        .map_err(|e| e.to_string())?
        .join("engine/forge/forge.exe");
    tauri::async_runtime::spawn_blocking(move || run(exe, job))
        .await
        .map_err(|e| e.to_string())?
}
#[tauri::command]
fn startup() -> Vec<String> {
    std::env::args()
        .skip(1)
        .filter(|s| s.to_lowercase().ends_with(".pdf") && input(s).is_ok())
        .take(20)
        .collect()
}
#[tauri::command]
fn engines() -> [bool; 2] {
    let has = |key: &str, sub: &str| {
        std::env::var_os(key).is_some_and(|p| PathBuf::from(p).join(sub).is_file())
    };
    [
        has("ProgramFiles", "LibreOffice/program/soffice.com"),
        has("LOCALAPPDATA", "DocForgeExtras/Scripts/python.exe"),
    ]
}
fn main() {
    tauri::Builder::default()
        .plugin(tauri_plugin_dialog::init())
        .invoke_handler(tauri::generate_handler![process, read, startup, engines])
        .run(tauri::generate_context!())
        .expect("DocForge failed to start");
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn rejects_devices() {
        for path in ["relative.pdf", r"\\.\PIPE\bad", r"C:\a.pdf:hidden"] {
            assert!(input(path).is_err())
        }
    }
    #[test]
    fn reads_local() {
        assert!(input(std::env::current_exe().unwrap().to_str().unwrap()).is_ok())
    }
}

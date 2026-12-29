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
use tauri_plugin_dialog::{DialogExt, MessageDialogButtons};
use tauri_plugin_fs::FsExt;

fn drive_path(path: &str) -> bool {
    let b = path.as_bytes();
    b.len() >= 3
        && b[0].is_ascii_alphabetic()
        && b[1] == b':'
        && matches!(b[2], b'\\' | b'/')
        && !path[2..].contains([':', '*', '?', '\0'])
        && !path.split(['\\', '/']).any(|part| part == "..")
}
fn ask(app: &tauri::AppHandle, message: String) -> bool {
    app.dialog()
        .message(message)
        .title("DocForge · File access")
        .buttons(MessageDialogButtons::OkCancel)
        .blocking_show()
}
fn authorize(app: &tauri::AppHandle, path: &str) -> Result<PathBuf, String> {
    if !drive_path(path) {
        return Err("Choose a local drive file".into());
    }
    let scope = app.fs_scope();
    if !scope.is_allowed(path) {
        if !ask(
            app,
            format!("Allow DocForge to open this file for this session?\n{path}"),
        ) {
            return Err("Access declined".into());
        }
        scope.allow_file(path).map_err(|e| e.to_string())?;
    }
    input(path)
}
fn validate_job(app: &tauri::AppHandle, job: &serde_json::Value) -> Result<(), String> {
    let paths = job["paths"].as_array().ok_or("Choose a document")?;
    if paths.len() > 500 {
        return Err("Too many files".into());
    }
    for v in paths {
        let file = v.as_str().ok_or("Invalid path")?;
        let ext = std::path::Path::new(file)
            .extension()
            .and_then(|s| s.to_str())
            .unwrap_or_default()
            .to_ascii_lowercase();
        if !matches!(
            ext.as_str(),
            "pdf"
                | "bmp"
                | "webp"
                | "tiff"
                | "tif"
                | "png"
                | "jpeg"
                | "jpg"
                | "html"
                | "htm"
                | "txt"
                | "xlsx"
                | "docx"
                | "pptx"
        ) {
            return Err("Unsupported document type".into());
        }
        authorize(app, file)?;
    }
    for m in job["marks"]
        .as_array()
        .into_iter()
        .flatten()
        .chain(std::iter::once(&job["style"]))
    {
        if let Some(image) = m["image"].as_str().filter(|s| !s.is_empty()) {
            authorize(app, image)?;
        }
    }
    if job["op"] == "Sign with certificate" {
        let cert = job["cert"].as_str().ok_or("Certificate missing")?;
        authorize(app, cert)?;
        if !ask(
            app,
            format!(
                "Authorize a signature for {} using {cert}?",
                paths
                    .first()
                    .and_then(|v| v.as_str())
                    .ok_or("Missing document")?
            ),
        ) {
            return Err("Signing cancelled".into());
        }
    }
    if let Some(folder) = job["folder"].as_str().filter(|s| !s.is_empty()) {
        if !drive_path(folder) {
            return Err("Choose a local export folder".into());
        }
        let scope = app.fs_scope();
        if !scope.is_allowed(PathBuf::from(folder).join("DocForge.pdf")) {
            if !ask(
                app,
                format!("Allow DocForge to export to this folder?\n{folder}"),
            ) {
                return Err("Export cancelled".into());
            }
            scope
                .allow_directory(folder, false)
                .map_err(|e| e.to_string())?;
        }
    }
    Ok(())
}

use wait_timeout::ChildExt;
fn input(path: &str) -> Result<PathBuf, String> {
    let p = PathBuf::from(path);
    if !drive_path(path) {
        return Err("Choose a local drive file".into());
    }
    let meta = fs::metadata(&p).map_err(|e| e.to_string())?;
    if !meta.is_file() || meta.len() > 512 * 1024 * 1024 {
        return Err("Select a file up to 512 MiB".into());
    }
    Ok(p)
}
#[tauri::command]
async fn read(app: tauri::AppHandle, path: String) -> Result<tauri::ipc::Response, String> {
    let p = authorize(&app, &path)?;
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
    let max = if path.to_ascii_lowercase().ends_with(".json") {
        1024 * 1024
    } else {
        512 * 1024 * 1024
    };
    let mut data = Vec::new();
    fs::File::open(p)
        .and_then(|f| f.take(max + 1).read_to_end(&mut data))
        .map_err(|e| e.to_string())?;
    if data.len() as u64 > max {
        return Err("Preview too large".into());
    }
    Ok(tauri::ipc::Response::new(data))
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
    let stdout = child.stdout.take().ok_or("No output pipe")?;
    let pipe = std::thread::spawn(move || {
        stdin.write_all(&data)?;
        drop(stdin);
        let mut output = Vec::new();
        stdout.take(8 * 1024 * 1024).read_to_end(&mut output)?;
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
    tauri::async_runtime::spawn_blocking(move || {
        validate_job(&app, &job)?;
        let result = run(exe, job)?;
        for v in result["paths"].as_array().into_iter().flatten() {
            if let Some(path) = v.as_str().filter(|v| drive_path(v)) {
                app.fs_scope().allow_file(path).map_err(|e| e.to_string())?;
            }
        }
        Ok(result)
    })
    .await
    .map_err(|e| e.to_string())?
}
#[tauri::command]
fn startup(app: tauri::AppHandle) -> Vec<String> {
    std::env::args()
        .skip(1)
        .filter(|s| s.to_lowercase().ends_with(".pdf") && input(s).is_ok())
        .filter(|s| app.fs_scope().allow_file(s).is_ok())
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
        .plugin(tauri_plugin_fs::init())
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
    fn path_rules() {
        for p in [
            "//server/share/x.pdf",
            r"\\?\C:\x.pdf",
            r"D:\x\..\secret.pdf",
            r"C:\a.pdf:ads",
            "X:x.pdf",
        ] {
            assert!(!drive_path(p));
        }
        assert!(drive_path(r"D:\folder\文.pdf"));
    }
    #[test]
    fn reads_local() {
        assert!(input(std::env::current_exe().unwrap().to_str().unwrap()).is_ok())
    }
}

# DocForge

**Windows 11 x64 · [1.2.0 candidate](CANDIDATE.md) · [1.1.0 public prerelease](https://github.com/usernotfound444/DocForge/releases/tag/v1.1.0)**

B D Chandan Behera · Chandan Labs

Open PDFs, organize pages, annotate, extract text, convert images, run local OCR and export new files. No accounts, remote processing, subscriptions, telemetry or paid services. Upgrade from 1.0.0 before opening documents. See the [security review](SECURITY.md). Use trusted test copies and check every output.

![DocForge on Windows](docs/screenshots/overview.png)

[Output preview](docs/screenshots/preview.png) · [Editor screenshot](docs/screenshots/editor.png) · [Dark mode](docs/screenshots/dark.png)

[Download and release notes](https://github.com/usernotfound444/DocForge/releases/tag/v1.1.0) · [Engine setup](ENGINE_SETUP.md) · [User guide](USER_GUIDE.md) · [Supported formats](SUPPORTED_FORMATS.md) · [Verification](BUILD_STATUS.md)

Install the Microsoft x64 Visual C++ v14 Redistributable and Edge WebView2 Runtime before running setup. Check the installer hash against SHA256SUMS.txt. Windows may warn because the installer is unsigned.

## Build locally

Use Windows x64, Python 3.11.18 x64, stable Rust with MSVC and C++ Build Tools or a matching Rust GNU host with x64 MinGW, Node 24, npm and PowerShell 7. Set up the [Tauri prerequisites](https://v2.tauri.app/start/prerequisites/). From the project root run

```powershell
npm ci
python -m venv .venv
. .venv/Scripts/Activate.ps1
python -m pip install --only-binary=:all: --require-hashes -r windows-wheels.lock
python prepare.py --models
npm run lint
npm test
npm run build
cargo fmt --manifest-path src-tauri/Cargo.toml --check
cargo test --release --manifest-path src-tauri/Cargo.toml --locked
cargo clippy --release --manifest-path src-tauri/Cargo.toml --locked -- -D warnings
python -m unittest test_worker test_advanced
./package-worker.ps1
npm run tauri -- build --bundles nsis
```

The NSIS installer is produced under the Cargo release bundle folder. Test the installed application. The installer resolves local runtime dependencies that the raw build directory lacks. Build downloads require network access. End-user document work is local.

[Architecture](ARCHITECTURE.md) · [Privacy](PRIVACY.md) · [Security](SECURITY.md) · [Dependency notices](THIRD_PARTY.md) · [Changes](CHANGELOG.md)


## Local verification

The [build status](BUILD_STATUS.md) describes coverage and limitations. The release build remaps local Rust source paths, strips GNU symbols and uses the Tauri bundle command to package the stripped executable. The hosted workflow builds independently with MSVC. A byte-identical build is not expected across toolchains.

Run these optional checks only in a development workspace. They generate synthetic files in .local. Use an installed build for testing the packaging boundary.

~~~powershell
. .venv/Scripts/Activate.ps1
python benchmark.py "$env:LOCALAPPDATA\DocForge\engine\forge\forge.exe"
python test_installed.py
~~~

### Additional candidate checks

Use a private build directory on a Windows 11 test machine. After installing, run benchmark.py with the installed worker as described above. Then run test_installed.py, test_candidate.py with Poppler pdftotext on PATH, and ./test_ocr.ps1. The OCR measurement needs Nirmala UI. It uses synthetic local images and leaves results in .local. Run test_signatures.py and test_trust.py with the optional pyHanko environment. The latter creates a temporary root for its own check and leaves system trust settings unchanged.

From PowerShell run ./verify_candidate.ps1 -Installer $installer -ExpectedSignerThumbprint $thumbprint, where the values identify the candidate installer and the authorized publisher. Use -Manifest to point to a separately verified DEPENDENCIES.json from that build. The test checks installation files and signing prerequisites. See [candidate status](CANDIDATE.md) for separate device and release checks.

$ErrorActionPreference='Stop'
$libs=python -c "import sysconfig;from pathlib import Path;print(Path(sysconfig.get_path('purelib'))/'tesserocr.libs')"
if($LASTEXITCODE -or !(Test-Path $libs)){throw "Missing tesserocr wheel libraries"}
python -m PyInstaller --clean --noconfirm --onedir --name forge --distpath src-tauri/engine --collect-all pypdfium2_raw --collect-all tesserocr --collect-all reportlab --exclude-module openpyxl --exclude-module PIL.ImageMath --exclude-module PIL._imagingmath --add-binary "$libs;tesserocr.libs" worker.py
if($LASTEXITCODE){throw "Freezing failed"}

python prepare.py
if($LASTEXITCODE){throw "Preparation failed"}
python inventory.py
if($LASTEXITCODE){throw "Inventory failed"}

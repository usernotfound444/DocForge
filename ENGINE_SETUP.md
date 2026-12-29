# Local engines and prerequisites

Install the [Microsoft Visual C++ v14 x64 Redistributable](https://aka.ms/vs/17/release/vc_redist.x64.exe) and the [Evergreen WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/) from Microsoft. Setup is per user. It checks for msvcp140.dll and uses local runtime files for the two wheel-specific names. Repair or rerun setup after updating that runtime. WebView2 installation may require internet access if absent.

The installer includes pikepdf/QPDF, PDFium, PDF.js, Tesseract and English (eng), Hindi (hin), Odia (ori) and orientation (osd) data. OCR can run offline. For extra languages, obtain the matching .traineddata from the official [tessdata_fast repository](https://github.com/tesseract-ocr/tessdata_fast), verify its provenance and put it in engine/tessdata under the installation directory. Enter its basename, for example fra, or join language codes with +. Additional packs are user-managed. OCR uses local Windows Arial or Nirmala UI for the invisible layer. Coverage, shaping and extraction for complex scripts need manual verification.

## Optional local engines

Settings checks for the executables described here. The optional controls are disabled when their runtime is missing. Availability of the executable does not establish that the packages, certificate or hardware are usable.

For DOCX, XLSX and PPTX, install [LibreOffice x64](https://www.libreoffice.org/download/download-libreoffice/) at the default location so that %ProgramFiles%\LibreOffice\program\soffice.com exists. Use only trusted, macro-free documents. Office conversion is explicitly confirmed, uses a private temporary profile and rejects detected embedded components and external relationships. The screening cannot establish that a file is safe. The external engine has the permissions of your account. Printer-specific binary settings are omitted before import. Check page sizes, fonts and print ranges after conversion.

For pyHanko certificates or WIA, install trusted 64-bit Python 3.11 and use a dedicated environment. From PowerShell run

~~~powershell
$extras = Join-Path $env:LOCALAPPDATA 'DocForgeExtras'
py -3.11 -m venv $extras
& "$extras\Scripts\python.exe" -m pip install "pyHanko==0.38.2" "pywin32==312"
~~~

These setup steps need internet access or a local wheel mirror. Reopen Settings after installation. Keep this environment under your own account's control. The app requests confirmation before invoking it. DocForge runs the installed addons.py helper using isolated mode. Uninstalling DocForge does not remove the separately managed environment. The optional packages are not redistributed with this installer.

Use a manufacturer-provided WIA-compatible driver. Connect the scanner, choose OCR Scanner → Scan page, choose a local export directory, then use Acquire scan. The Windows WIA dialog returns one image. Open the saved PNG for OCR. No scanner was available for verification.

Use Forms & signatures → Sign with certificate with an authorized password-protected PFX or P12. Select an empty signature field by simple name or leave it blank for a new field. Only unsigned and unencrypted input is accepted. The PDF signature can be invisible. Never share the certificate file or password. Validate signatures checks mathematical integrity and reports local trust and revision coverage separately. No live revocation checks, trusted timestamp service, hardware token or legal assessment are provided. The synthetic test generates and discards a temporary untrusted key. To reproduce it from the project root after preparing both environments, run

~~~powershell
.venv\Scripts\python.exe benchmark.py
& "$extras\Scripts\python.exe" test_signatures.py
~~~

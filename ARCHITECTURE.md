# Architecture

The Windows host is Tauri 2 with Rust commands for startup arguments, limited local preview reads and dispatching one-shot workers. The packaged webview runs React and TypeScript. PDF.js renders visible sheets, thumbnails and text layers in a local worker. There is no general shell execution bridge. Rust also detects optional executables in fixed locations. Only explicitly initiated jobs invoke LibreOffice or the Python environment for pyHanko and WIA. History and reader position use the WebView2 profile. This version does not need a database service.

Document jobs pass JSON through anonymous standard I/O pipes to a fixed PyInstaller executable. This avoids credentials in command arguments. Each worker operates under the current Windows account with a 2 GiB commit limit and a 15-minute host timeout. This provides process separation, not a restricted security token. File and page counts, DPI and bitmap dimensions have additional bounds. Large jobs can still exhaust available RAM or storage. Preview loads the whole selected file into memory and creates a placeholder for each page. There is no guarantee on GPU use or total memory for the WebView.

pikepdf and QPDF handle structure and encryption. PDFium supplies independent rendering and text extraction. ReportLab produces added graphics, fields and text layers. Pillow prepares images. The OCR engine uses tesserocr and tessdata_fast. Word and slide exports use python-docx and python-pptx. XLSX writes literal strings through XlsxWriter to avoid treating extracted text as formulas.

Exports use same-directory staging with random names. Windows rename fails on existing destinations. Collisions retry with numbered names. PDF validation reopens without repair and checks syntax. Redaction instead starts with an empty document and one masked RGB image per page. It checks image hashes, catalog entries, absence of incremental history, annotations and extracted text. A correct mask still depends on the user's review and alignment between renderers. Non-redaction operations may retain old data, actions and attachments.

See [security limitations](SECURITY.md).

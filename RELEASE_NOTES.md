# DocForge 1.0.0 · Windows x64 prerelease

Published by Chandan Labs. Developer B D Chandan Behera.

This unsigned build introduces a local PDF viewer, editing and page tools, OCR, image and document conversion, AcroForm tools, encryption, raster-only redaction, comparison and batch export.

Install the [Visual C++ v14 x64 runtime](https://aka.ms/vs/17/release/vc_redist.x64.exe) and [Edge WebView2](https://developer.microsoft.com/microsoft-edge/webview2/) first. Check the SHA-256 checksum against SHA256SUMS.txt. The installer contains OCR models for English, Hindi and Odia. The separate GNU libiconv source archive is provided for licensing and is unnecessary for installation.

**Use trusted test copies only.** Check every export. Redaction creates a new raster-only PDF and depends on correct mask placement. Signature appearances do not certify authenticity. HTML conversion is text only. Office import requires LibreOffice. WIA and certificate operations require an optional Python environment. No scanner or LibreOffice integration tests were possible here. OCR for complex scripts, uncommon PDF structures and crash handling need more testing. The installer has no code signature or clean-machine certification.

[Current verification record](https://github.com/usernotfound444/DocForge/blob/main/BUILD_STATUS.md) · [User guide](https://github.com/usernotfound444/DocForge/blob/main/USER_GUIDE.md) · [Conversion matrix](https://github.com/usernotfound444/DocForge/blob/main/SUPPORTED_FORMATS.md)

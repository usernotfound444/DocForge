# DocForge 1.2.0 Windows x64 candidate

**Hold for verification.** This is a local unsigned build for trusted test files. The public release remains [1.1.0 prerelease](https://github.com/usernotfound444/DocForge/releases/tag/v1.1.0). Keep original documents and review every export. The app requires WebView2 and Visual C++ v14 x64. See [setup](ENGINE_SETUP.md).

## Changes since 1.1

* Replace printable ASCII within supported standard and WinAnsi text runs. Preserve spacing operands and skip text spanning a numeric adjustment.
* Share duplicate simple font and graphics dictionaries and page streams in compression modes that retain text.
* Subset supported embedded TrueType fonts. Check permissions first and compare extracted text and 144 DPI rendering page by page. Failed checks prevent publication of the output.
* Correct perspective from four supplied page corners before OCR. Report text changes, spacing differences and visual-only changes separately.
* Pin 23 Windows wheel downloads with SHA-256 and check each packaged native extension and DLL against its distribution or interpreter.

## Evidence

Application source [f3b37af](https://github.com/usernotfound444/DocForge/commit/f3b37af15fa654aeb426b0c17053a3bd8d9179ff) and [Windows workflow correction](https://github.com/usernotfound444/DocForge/commit/c58674c0a30aee6828cc2a07fe39672d0e59cc6b). Both jobs passed in [Windows CI](https://github.com/usernotfound444/DocForge/actions/runs/52508723557). The local installer was built with the Rust GNU toolchain and CPython 3.11.18. The hosted MSVC build passed install, packaged tests and uninstall. LibreOffice converted all three synthetic Office formats and refused the embedded binary cases. These hosted builds are separate artifacts.

| Local check | Result |
|---|---|
| Python worker and advanced operations | 33 passed |
| Rust | Three tests, formatting and Clippy with warnings denied passed |
| Frontend | 11 passed, TypeScript, lint and Vite passed |
| Manifest | 379 matching installed files, 68 native files traced to immediate suppliers, 250 package entries |
| Windows UI | Opened sample PDF, paged through preview, toggled fullscreen, navigated, ran OCR and opened comparison |
| Windows installer | Install and uninstall exited successfully. Application directory and per-user registration removed |
| Integrity | Interrupted OCR staging and retried successfully. Verified original hash, rejected stale masks, checked redacted pixels and text absence with pypdf and Poppler |
| Advanced tools | Generated font fixture reduced from 6,793 to 1,408 bytes. Tested restricted font refusal, inside-run edits, change labels, perspective correction and bad-corner rejection |
| Offline signatures | Temporary test root rejected outside isolated trust context, accepted inside it. Edited content failed integrity. No system trust store changes |
| Synthetic OCR | English 19/19, Hindi 21/21 and Odia 13/14 matching tokens by position. One four-line Nirmala UI sample per language. Recognition accuracy on other inputs may differ |
| Scanner | No WIA scanner detected. Only the missing-device path was exercised |

Single measurements on Windows 11 with synthetic inputs include 1,071 ms to first window handle, 25.44 ms for the PDFium first-page render, 1.313 s for English OCR, 0.914 s for a three-page lossless rewrite and 1.475 s for raster redaction. The lossless sample went from 17,546 to 5,752 bytes.

Installer size is 53,015,108 bytes. SHA-256 is fc89fe340891c008335995d6d12a9f3aa25c96b85fe130ff8405cdf1b37d579a. This digest identifies the tested unsigned build. Signing changes the digest and requires new verification.

## Open items before stable publication

1. No authorized production signing identity was available. Windows reported the installer and both application executables as unsigned. Test a signed build with the expected signer. The isolated PDF trust test does not establish production document trust.
2. Verify acquisition with a physical WIA scanner, then inspect the acquired image and run OCR. Review representative multilingual documents, printing, display scaling, accessibility and installation on a clean Windows 11 system.
3. Review the [native component and security findings](SECURITY.md) and [license inventory](THIRD_PARTY.md), including the statically linked QPDF dependencies. Source-level scans do not cover all native code.
4. Full paragraph reflow, complex font encodings, arbitrary watermark removal, XFA, real-time certificate revocation and general-purpose hostile-document isolation remain outside the verified capabilities.

Run verify_candidate.ps1 after installation with the installer path and the expected public certificate thumbprint. This checks local prerequisites and reports unsigned files and missing hardware. It does not sign, publish or change trust settings. A successful script alone cannot certify a release.

# Security and verification boundaries

This prerelease is for trusted input. A child process is not a sandbox. Avoid untrusted files and network paths. Use local folders accessible only to you. Do not use the app as the sole control for confidential releases. Report vulnerabilities privately via GitHub private vulnerability reporting if enabled. Do not post private documents, credentials or certificates.

* Redaction rebuilds the entire file from visible raster pages, burning in black pixels. No original PDF objects are copied. Review the exported pixels independently, including margins, repeated items and differently rendered fonts. Matching runs may be wider than a phrase or miss text split across runs. Verification cannot decide whether all sensitive information has been selected. Scanned text and images outside the masks are recoverable visually or by OCR.
* Crop, white text, replacement, deletion, drawing, flattening, compression and metadata cleanup are unsuitable for confidential removal. Strip metadata targets the Info dictionary and root XMP only. Regular exports can preserve potentially dangerous content. Embedded JavaScript is not executed by DocForge. Treat extracted .bin attachments as untrusted.
* Protect uses QPDF AES-256 revision 6. Set separate strong open and owner passwords. Reader permissions are advisory. Exports from encrypted PDFs require the owner credential and are unencrypted unless Protect is selected. Password recovery and restriction bypass are unsupported.
* Editing a signed file can invalidate its signatures. Signature presence and visual appearances provide no proof of authenticity. Use a trusted signature validator.
* Failed jobs can leave earlier files from the same batch. If the app is terminated during a write, inspect private temporary files before clearing them. Unsaved edits cannot be recovered automatically.


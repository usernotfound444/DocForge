# Verification record

[Current 1.2.0 candidate and release blockers](CANDIDATE.md)

## Published 1.1.0 prerelease

This implementation is incomplete against the full product brief. It is intended for evaluation with trusted inputs. See the [conversion matrix](SUPPORTED_FORMATS.md), [manual](USER_GUIDE.md) and [security notes](SECURITY.md).

## Feature checklist

| Area | Implemented | Limits and unverified behavior |
|---|---|---|
| Desktop | Eleven destinations, search, drop zone, keyboard shortcuts, dark and light themes, tabs, custom icon | Accessibility and DPI testing are partial. |
| Reading | PDF.js on-demand pages, thumbnails, basic contents and links, bookmarks, position, navigation, source print, page pairs, continuous scroll, text selection and matching-run highlights | External URLs are copied. Layout, complex scripts, printing and large-file memory need broader tests. Fullscreen reading was tested. |
| Editing | Added text, images, boxes, lines, arrows, ink, notes, stamps, visual markup, move, resize, undo, redo, copy export. Exact simple Type 1 ASCII Tj and TJ run replacement and supported image resource replacement | Original content is not generally editable. Overlay geometry has restrictions. Most overlays become fixed page content. |
| Pages and compression | Merge, range split, extract, reorder, duplicate, reverse, rotate, delete, insert, replace, blank detection, crop, resize, two-up and booklet. Lossless stream rewrite and JPEG page presets | Repeated thumbnail moves and paginated output previews are supported. Advanced structure preservation and blank detection are limited. Simple images can be deduplicated and recompressed. No dedicated font subsetting or general resource deduplication. |
| Design | Image or text overlay, opacity, position, rotation, numbering and date tokens, DocForge note removal | Supports backgrounds and removal of tagged 1.1 design layers. Flattened watermarks remain. |
| OCR | Offline image and multipage PDF recognition, confidence, searchable PDF, orientation, trim, contrast, threshold, noise filtering, deskew, review and TXT corrections | Searchable pages are rendered copies. No perspective correction. Indic accuracy and shaping not validated. WIA optional and hardware untested. |
| Forms | Flat field inspection, creation, filling, JSON import/export and flattening | Includes simple radio groups, date validation, renaming and field flags. No XFA, dynamic scripts or general field redesign. |
| Security | Owner-authorized unlock, AES-256, permissions, selected metadata, active-entry inspection, attachment export to BIN, raster redaction and structural checks | Sanitize rebuilds raster pages. Ordinary edits can preserve active content. Check redaction alignment and completeness manually. No independent security audit. |
| Signatures | Typed, drawn or imported appearances. Empty fields. Optional pyHanko PKCS#12 signing and offline checks | No live revocation checks, hardware keys, time-stamping or assurance of legal validity. |
| Comparison | Linked scrolling, page differences, extracted text diff and visual bounds, text report | A red pixel overlay is available as a visual report. No semantic explanation or automatic classification of reflow. |
| Queue and storage | Per-file concurrency, pause/cancel pending work, retry, history, template names, collision protection, bookmarks, favorites and collection label | Progress by completed job. Active workers continue. Recovery restores pending inputs and omits edits and credentials. Browser profile storage instead of SQLite. No broad filesystem indexing. |

## Automated verification

[Windows CI](https://github.com/usernotfound444/DocForge/actions/runs/52504726678) checks [ce376c5](https://github.com/usernotfound444/DocForge/commit/ce376c55555cd3158eca29506796e4058f002b2e). The local GNU release and the hosted MSVC build are independent. The release worker uses CPython 3.11.18 from python-build-standalone. To reproduce the runtime selection, create .venv with uv venv --python 3.11.18 --seed .venv before following the build instructions. The release build used a separate environment directory and pointed PyInstaller at that environment's tesserocr.libs.

Local checks passed TypeScript, ESLint, Vitest (11), Vite, Rust formatting, Clippy with warnings denied, Rust tests (3) and worker tests (27). The worker tests cover synthetic content, Unicode names, a 1,000-page document, unsupported edits, malformed input, failed staging, permissions, redaction, stale masks, sanitization, OCR, field round trips, output previews, image optimization and page geometry. Queue tests cover concurrency, pause, cancellation and recovery checkpoints.

The hosted LibreOffice test converted one-page DOCX, XLSX and PPTX inputs, checked page counts and extracted text using pypdf, and rejected an embedded binary for each input. An initial PowerPoint failure exposed a printer-settings compatibility issue. The fix removes the printer settings before conversion.

For dependency checks, scope and exceptions, read [security](SECURITY.md) and [third-party notices](THIRD_PARTY.md). For real Windows screenshots see [output preview](docs/screenshots/preview.png), [editor](docs/screenshots/editor.png), [dark mode](docs/screenshots/dark.png) and [Home](docs/screenshots/overview.png). The gallery includes earlier captures of the same workspace.

## Remaining verification

Tests used a Windows 11 x64 laptop with an i5-13420H, about 16 GB of memory and existing WebView2 and Visual C++ runtimes, plus hosted Windows runners. No physical scanner, trusted production certificate, clean consumer Windows VM without prerequisites or representative multilingual corpus was available. Synthetic signing does not establish real-world trust. Hindi and Odia model loading and glyph round trips do not establish recognition accuracy. Larger hostile-input, memory pressure, power loss, link race, long path, printer, DPI and accessibility tests remain open. The application is unsigned.

## Installed release checks

Both hosted Windows jobs passed, including installation, packaged tests and uninstallation. On Windows 11 the exact installer below exited with code zero. All 377 inventoried files matched. The two runtime copies matched the machine's system DLL. UI Automation opened the synthetic Annual review file, paged through the output preview, toggled fullscreen, navigated pages, ran OCR and opened the comparison view. Poppler extracted all three expected headings. The installed test verified staging interruption and retry, simultaneous rotations, pixel equality after lossless rewriting and split/merge, image conversions, JSON round trips, drawing, comparison and OCR model loading. pypdf confirmed one image per redacted page, no extracted text or annotations and black pixels in the selected area. Synthetic certificate checks reported intact signed content without a trusted chain. WIA reported no scanner. Uninstall removed the application directory and per-user registration.

## Benchmarks

These single runs used generated documents from benchmark.py. Worker times include process startup. The window measurement ends when the native handle appears. PDFium is measured separately from the viewer.

| Observation | Result |
|---|---|
| Launch with PDF to first window handle | 768 ms |
| Open and render first page at 144 DPI with PDFium | 17.06 ms |
| English OCR on a 1200 × 1540 PNG | 0.989 s, 92% engine confidence |
| Lossless three-page rewrite | 0.740 s, 17,546 to 5,752 bytes |
| Raster redaction on three pages | 0.712 s, 251,881 bytes |

The unsigned installer is 51,273,494 bytes. Its SHA-256 is f9382df049b6d361f1bc6afc0db44950cdf8fc0bab6d6a580baf250df7d44471.

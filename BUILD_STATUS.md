# Verification record · 1.0.0 prerelease

This implementation is incomplete against the full product brief. It is intended for evaluation with trusted inputs. See the [conversion matrix](SUPPORTED_FORMATS.md), [manual](USER_GUIDE.md) and [security notes](SECURITY.md).

## Feature checklist

| Area | Implemented | Limits and unverified behavior |
|---|---|---|
| Desktop | Eleven destinations, search, drop zone, keyboard shortcuts, dark and light themes, tabs, custom icon | Accessibility and DPI testing are partial. |
| Reading | PDF.js on-demand pages, thumbnails, basic contents and links, bookmarks, position, navigation, source print, page pairs, continuous scroll, text selection and matching-run highlights | External URLs are copied. Layout, complex scripts, printing and large-file memory need broader tests. Presenter-style fullscreen is unavailable. |
| Editing | Added text, images, boxes, lines, arrows, ink, notes, stamps, visual markup, move, resize, undo, redo, copy export. Exact Type 1 ASCII run replacement and supported image resource replacement | Original content is not generally editable. Overlay geometry has restrictions. Most overlays become fixed page content. |
| Pages and compression | Merge, range split, extract, reorder, duplicate, reverse, rotate, delete, insert, replace, blank detection, crop, resize, two-up and booklet. Lossless stream rewrite and JPEG page presets | Thumbnail drag uses the original sequence for each gesture. Advanced structure preservation and blank detection are limited. No dedicated font subsetting, full resource deduplication or image-only recompression. Result preview follows export. |
| Design | Image or text overlay, opacity, position, rotation, numbering and date tokens, DocForge note removal | No dedicated background designer or removal of flattened watermarks. |
| OCR | Offline image and multipage PDF recognition, confidence, searchable PDF, orientation, trim, contrast, threshold, noise filtering, deskew, review and TXT corrections | Searchable pages are rendered copies. No perspective correction. Indic accuracy and shaping not validated. WIA optional and hardware untested. |
| Forms | Flat field inspection, creation, filling, JSON import/export and flattening | Basic text, choice and button states. Limited radio support. No XFA, dynamic scripts, general field redesign or date semantics. |
| Security | Owner-authorized unlock, AES-256, permissions, selected metadata, active-entry inspection, attachment export to BIN, raster redaction and structural checks | No general sanitizer for ordinary edits. Check redaction alignment and completeness manually. No independent security audit. |
| Signatures | Typed, drawn or imported appearances. Empty fields. Optional pyHanko PKCS#12 signing and offline checks | No live revocation checks, hardware keys, time-stamping or assurance of legal validity. |
| Comparison | Linked scrolling, page differences, extracted text diff and visual bounds, text report | No pixel overlay, semantic explanation or automatic classification of reflow. |
| Queue and storage | Per-file concurrency, pause/cancel pending work, retry, history, template names, collision protection, bookmarks, favorites and collection label | Progress by completed job. Active workers continue. Recovery restores pending inputs and omits edits and credentials. Browser profile storage instead of SQLite. No broad filesystem indexing. |

## Automated verification

The source revision [f9e97f8](https://github.com/usernotfound444/DocForge/commit/f9e97f8a7ac36fe9008770e712fed14cc940571c) passed local TypeScript, ESLint, production Vite build, Rust formatting, Clippy with warnings denied, two Rust unit tests, nine Vitest tests and fifteen Python unittest groups. Tests use generated documents and randomly generated credentials. The separate optional signature smoke test passed using a short-lived self-signed key. It verified integrity and correctly returned no trusted path. This does not test a real CA chain.

The Python tests cover organization, rendering, text and image edits, notes, field creation and filling, flattening, OCR, conversion, encryption and unlock, compression, Unicode names, collision handling, a 1,000-page extraction, malformed input, rejected staging and raster masking. pypdf, PDFium and Poppler provide independent checks on selected outputs. The synthetic redaction test checks masked pixels, text absence and metadata. A separate Poppler render was reviewed visually.

The [Windows workflow](https://github.com/usernotfound444/DocForge/actions/runs/52454342728) records hosted checks. The [earlier build](https://github.com/usernotfound444/DocForge/actions/runs/52452455574) passed the complete pipeline.

## Environment and limits

Local Windows 11 Home Single Language, 13th Gen Core i5-13420H, approximately 16 GB RAM, x64 GNU Rust and Tauri NSIS. The host already had WebView2 and Visual C++ runtime files. No clean Windows VM, real scanner, installed LibreOffice, production certificate or real-world document corpus was available. Full crash, power-loss, resource exhaustion, long-path, hostile-input, lock and filesystem race testing remain outstanding. License inventory and source audits cannot guarantee all transitive obligations or eliminate every defect.

Screenshots from a real local installation with synthetic content are available in [light mode](docs/screenshots/editor.png), [dark mode](docs/screenshots/dark.png) and [Home](docs/screenshots/overview.png).


## Installed Windows checks

The final unsigned per-user NSIS installer was installed successfully on this machine. Automated Windows UI Automation checks launched the application, opened the generated Annual review PDF, navigated pages, changed fit and theme, ran a three-page OCR export and opened the comparison preview. Poppler extracted the expected title from that copy. Silent uninstall removed the installation directory and registration. The installer remains available separately.

The installed worker passed JPEG, PNG, BMP, TIFF and WebP image input, a combined image PDF, all four page-image exports, image resizing, JSON field round trip, ink rendering, a comparison report and pixel equality on the lossless rewrite and split/merge round trip. Two concurrent rotations produced separate outputs with the expected rotation. Hindi and Odia models loaded and produced PDFs. Separate Indic text round-trip tests verified glyph embedding with a Windows font collection. These checks are not language accuracy tests. WIA returned no connected scanner. The optional engine also correctly detected an unsigned PDF.

## Single-run observations

Results below are samples from this Windows laptop. Timings vary with load and caches. They are not speed guarantees. The benchmark uses synthetic input from benchmark.py. Worker wall time includes starting the packaged process. Window creation and the working set were sampled from PowerShell. PDFium rendering was measured in-process, separately from PDF.js.

| Observation | Result |
|---|---|
| Launch to first main window handle | 682 ms |
| Main process working set about two seconds later | 33,730,560 bytes |
| Sum of app and descendant working sets after worker checks | 448,872,448 bytes, shared pages may be counted repeatedly |
| PDFium open and render first 600 × 770 pt page at 144 DPI | 20.92 ms |
| English OCR of one 1,200 × 1,540 PNG | 0.896 s wall time, 0.531 s inside job, 92% engine confidence |
| Lossless three-page PDF rewrite | 0.623 s wall time, 17,546 to 5,751 bytes, 67.2% smaller |
| One-region raster redaction on three pages | 0.948 s wall time, 251,881 bytes |

Installer size is 49,968,809 bytes. SHA-256 is 5b75081e14a9e0dc7ce2eecdb0e0b940b267d5533b0450fea005da6aa7455cc3. The published documentation and installed test script follow the app source commit. See [the successful preceding Windows run](https://github.com/usernotfound444/DocForge/actions/runs/52453679117) and the linked source workflow for the final font change.

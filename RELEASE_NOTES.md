# DocForge 1.1.0 · Windows x64 prerelease

**Upgrade from 1.0.0 before opening PDFs.** The previous viewer used an affected PDF.js version. See [the advisory](https://github.com/advisories/GHSA-hq66-cqwq-w95j). The updated viewer uses 6.5.438.

## What's new

* Review output pages and file size before export. Read fullscreen and reorder thumbnails across multiple moves.
* Add backgrounds and remove tagged DocForge designs. Edit simple text runs, place overlays on rotated or cropped pages, and compress supported images without rasterizing surrounding text.
* Create radio groups and validated dates, edit field names and flags, compare rendered changes in red and rebuild visible pages with Sanitize.
* Review file access in native dialogs. Redaction checks that the source matches the version loaded by the viewer.
* Updated Python runtime, packaged license notices and file inventory. Windows CI now tests LibreOffice, packaged workflows, interruption, retry and uninstall.

## Installing

Use Windows 11 x64 with the [runtime prerequisites](https://github.com/usernotfound444/DocForge/blob/v1.1.0/ENGINE_SETUP.md). Compare the SHA-256 of DocForge_1.1.0_x64-setup.exe to SHA256SUMS.txt. The installer is unsigned. Keep originals and review each exported copy. No account or remote document service is required.

## Verification limits

Use trusted documents. The worker runs with your permissions. OSV still flags the source Pillow package for [an ImageMath issue](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9). The build checks that both affected modules are absent from the packaged worker. Native dependency provenance, hostile-input coverage and real-device testing remain incomplete. A physical scanner and trusted production certificate were unavailable. Text edits and Office conversion are limited. OCR accuracy varies. Sanitize and redaction create image-only copies. Inspect all redacted pages before sharing.

[Windows CI](https://github.com/usernotfound444/DocForge/actions/runs/52504726678) · [Verification record](https://github.com/usernotfound444/DocForge/blob/v1.1.0/BUILD_STATUS.md) · [Conversion matrix](https://github.com/usernotfound444/DocForge/blob/v1.1.0/SUPPORTED_FORMATS.md) · [License review](https://github.com/usernotfound444/DocForge/blob/v1.1.0/THIRD_PARTY.md)

NOTICES.txt, DEPENDENCIES.json and the GNU libiconv source archive are provided for review. They are separate from the setup program and do not need to be installed.

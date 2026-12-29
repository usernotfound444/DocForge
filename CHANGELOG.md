# Changelog

## 1.2.0 candidate

See [the verification record](CANDIDATE.md) for open checks. This candidate expands original text editing, adds verified TrueType subsetting, shares repeated resources, corrects perspective before OCR and classifies comparison differences. It also pins Windows wheels by hash and records native binary origins.

## 1.1.0

* Updated PDF.js and Vitest, added local CMaps and a build check for excluded Pillow modules.
* Added native path authorization, a source fingerprint for redaction, raster sanitization, output previews and a visual comparison PDF.
* Expanded editing to rotated and cropped pages, simple TJ replacements, background and watermark removal, repeated thumbnail reordering and fullscreen reading.
* Added image deduplication, selective recompression, radio and date fields, field editing and safer Office handling.
* Added a dependency inventory and Windows CI for LibreOffice conversion, installation, interrupted staging, retry and uninstallation.

## 1.0.0 prerelease

First Windows x64 build of DocForge. Introduces the local PDF workspace, page tools, content overlays, limited original text and image changes, file conversion, offline OCR, form tools, encryption, raster masking, document comparison, batch queue and history.

Review [build status](BUILD_STATUS.md) before use. Certificate operations need optional pyHanko. WIA acquisition and optional LibreOffice conversion still need device testing. Advanced editing and several requested capabilities remain incomplete.

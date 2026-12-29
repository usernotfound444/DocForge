# Third-party software

The installer contains engine/NOTICES.txt with license texts collected from installed distributions, Cargo sources, npm packages, Python and tessdata_fast. Builds may include notices for unused components. See Cargo.lock, package-lock.json and requirements.txt for exact versions.

* Tauri, Rust standard library and plugins use MIT or Apache-2.0 terms, subject to individual dependency notices. React is MIT. Lucide is ISC with MIT-derived icons. PDF.js and Tesseract language data use Apache-2.0.
* The worker uses CPython, PyInstaller with its bootloader exception, ReportLab, Pillow, python-docx, python-pptx, XlsxWriter, lxml, tesserocr, Tesseract, Leptonica and pypdfium2 with PDFium. Consult the packaged notices for native dependency terms.
* Unmodified pikepdf is MPL-2.0. Source is available at https://pypi.org/project/pikepdf/10.20.0/#files and https://github.com/pikepdf/pikepdf . QPDF uses Apache-2.0. The wheel includes additional notices.
* GNU libiconv 1.18 and libcharset are dynamically loaded by the tesserocr wheel under LGPL-2.1 terms. Corresponding upstream source is distributed with the release as libiconv-1.18.tar.gz. Users may replace these shared libraries with compatible builds and debug modifications. No restriction on reverse engineering for that purpose applies. See https://www.gnu.org/software/libiconv/ and https://github.com/simonflueckiger/tesserocr-windows_build .
* Requires installed Microsoft Visual C++ v14 x64 runtime. Copies of the local system C++ library are placed under the wheel-specific filenames by the installer. Microsoft Edge WebView2 and its loader are subject to Microsoft's terms at https://www.nuget.org/packages/Microsoft.Web.WebView2 . NSIS uses the zlib/libpng license with component-specific terms. No Microsoft Office or LibreOffice distribution is included.

Optional user-installed dependencies include [LibreOffice](https://www.libreoffice.org/about-us/licenses/), [pyHanko](https://github.com/MatthiasValvekens/pyHanko) and [pywin32](https://github.com/mhammond/pywin32). These engines are not part of the installer. This inventory is a build aid. Complete transitive redistribution review is pending.

The installer includes engine/DEPENDENCIES.json with target Cargo packages, production web dependencies excluding the Node canvas backend, selected wheel metadata and SHA-256 hashes of packaged engine files. This includes build dependencies. The appended MPL source links cover unmodified Rust components. Adobe CMap terms accompany the PDF.js data. See inventory.py for the reviewed license families and scope. The generated inventory does not assign a single license to all native code in a wheel.

### Distribution review for 1.1.0

The release includes NOTICES.txt and DEPENDENCIES.json separately for inspection. The two locally copied runtime DLLs are intentionally outside the pre-install manifest. The Windows installation test checks their contents against the local system file.

* The [Mozilla guidance](https://www.mozilla.org/en-US/MPL/2.0/FAQ/) applies to the MPL components. In addition to pikepdf, see the source links for cssparser, cssparser-macros, dtoa-short, option-ext and selectors in NOTICES.txt. Their source remains under MPL 2.0.
* See the [PyInstaller exception](https://pyinstaller.org/en/stable/license.html), [PDFium build licensing notes](https://pypdfium2.readthedocs.io/en/stable/readme.html#licensing), [Microsoft WebView2 distribution documentation](https://learn.microsoft.com/en-us/microsoft-edge/webview2/concepts/distribution) and [LGPL 2.1](https://www.gnu.org/licenses/old-licenses/lgpl-2.1.en.html). The libiconv archive SHA-256 is 3b08f5f4f9b4eb82f151a7040bfd6fe6c6fb922efe4b1659c66ea933276965e8.
* The review covers direct package declarations, target Cargo metadata, the shipped model and CMap notices, collected native wheel licenses and library filenames. Matching every statically linked component to its exact upstream source, including downstream build patches, remains open. No legal certification is claimed.
* Release checks confirmed that all five versioned Rust source downloads and the pikepdf source listing were reachable. See the shipped inventory for versions.

### Font compression and package provenance in 1.2

[FontTools](https://github.com/fonttools/fonttools/blob/main/LICENSE) 4.69.1 uses the MIT license. The application includes its license texts. The subset tool checks the [OpenType embedding flags](https://learn.microsoft.com/en-us/typography/opentype/spec/os2#fstype) and accepts only 0 or 8. Users remain responsible for font rights. Generated test glyphs are created locally.

Windows wheel downloads are pinned in windows-wheels.lock. The build records each packaged DLL and Python extension against its wheel RECORD digest or the selected Python runtime. This identifies the immediate supplier of each file. It does not enumerate all statically linked libraries or verify downstream build patches.

### Candidate native component findings

The packaged worker uses CPython 3.11.18, QPDF 12.4.4, PDFium 161.0.8216.0, Tesseract 5.5.4, Leptonica 1.87.0, libxml2 2.11.9 and libxslt 1.1.45 as reported by their runtime bindings. See SECURITY.md for the QPDF static OpenSSL issue. The frozen candidate includes wheel notices for PDFium, Pillow and tesserocr, including libiconv, Leptonica, ICU, libarchive, libcurl, image codecs and compression libraries. The operating system supplies the two Visual C++ runtime copies.

This software is based in part on the work of the Independent JPEG Group. Portions of this software are copyright © 2026 The FreeType Project (https://freetype.org/). All rights reserved. FreeType is used under the FreeType Project License. Other component terms are reproduced in the license notices. Retain these acknowledgements, license texts, MPL source links and the corresponding libiconv source when distributing a reviewed build.

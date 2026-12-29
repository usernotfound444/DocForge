# Third-party software

The installer contains engine/NOTICES.txt with license texts collected from installed distributions, Cargo sources, npm packages, Python and tessdata_fast. Builds may include notices for unused components. See Cargo.lock, package-lock.json and requirements.txt for exact versions.

* Tauri, Rust standard library and plugins use MIT or Apache-2.0 terms, subject to individual dependency notices. React is MIT. Lucide is ISC with MIT-derived icons. PDF.js and Tesseract language data use Apache-2.0.
* The worker uses CPython, PyInstaller with its bootloader exception, ReportLab, Pillow, python-docx, python-pptx, XlsxWriter, lxml, tesserocr, Tesseract, Leptonica and pypdfium2 with PDFium. Consult the packaged notices for native dependency terms.
* Unmodified pikepdf is MPL-2.0. Source is available at https://pypi.org/project/pikepdf/10.20.0/#files and https://github.com/pikepdf/pikepdf . QPDF uses Apache-2.0. The wheel includes additional notices.
* GNU libiconv 1.18 and libcharset are dynamically loaded by the tesserocr wheel under LGPL-2.1 terms. Corresponding upstream source is distributed with the release as libiconv-1.18.tar.gz. Users may replace these shared libraries with compatible builds and debug modifications. No restriction on reverse engineering for that purpose applies. See https://www.gnu.org/software/libiconv/ and https://github.com/simonflueckiger/tesserocr-windows_build .
* Requires installed Microsoft Visual C++ v14 x64 runtime. Copies of the local system C++ library are placed under the wheel-specific filenames by the installer. Microsoft Edge WebView2 and its loader are subject to Microsoft's terms at https://www.nuget.org/packages/Microsoft.Web.WebView2 . NSIS uses the zlib/libpng license with component-specific terms. No Microsoft Office or LibreOffice distribution is included.

Optional user-installed dependencies include [LibreOffice](https://www.libreoffice.org/about-us/licenses/), [pyHanko](https://github.com/MatthiasValvekens/pyHanko) and [pywin32](https://github.com/mhammond/pywin32). These engines are not part of the installer. This inventory is a build aid. Complete transitive redistribution review is pending.

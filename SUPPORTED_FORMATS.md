# Conversion matrix

| Input | Output | Method and limits |
|---|---|---|
| JPEG, PNG, BMP, WebP, TIFF | PDF | One or multiple images, including supported frames. Alpha composites on white. |
| Same image inputs | JPEG, PNG, WebP, TIFF | First frame. Optional maximum edge and lossy quality. |
| UTF-8 TXT | PDF | Simple wrapped lines. Font and layout constraints. |
| PDF | JPEG, PNG, TIFF, WebP | Raster image per selected page. |
| PDF | PNG extracted images | Supported image XObjects. Masks, colors and placement can differ. |
| PDF | TXT | Existing text in PDFium reading order. |
| PDF | DOCX | Extracted paragraphs with page breaks. No layout reconstruction. |
| PDF | XLSX | Text separated on whitespace or tabs. No semantic table, chart or formula recovery. |
| PDF | PPTX | Page image per slide. No editable shapes. |
| Image or PDF | Searchable PDF and reviewed TXT | OCR on raster pages. Text quality and language coverage vary. |
| AcroForm | JSON and back | Simple top-level names and values. No XFA or scripting. |
| UTF-8 HTML | PDF | Text-only import. No CSS, images or script execution. |
| DOCX, XLSX, PPTX | PDF | Optional LibreOffice x64. Restricted to trusted files. Windows CI verified one-page examples with text and rejection of embedded binaries. Printer data is stripped. Complex documents remain unverified. |
| WIA scanner | PNG | Optional Python and pywin32. No hardware verification. |
| PDF and PFX or P12 | Signed PDF | Optional pyHanko. Synthetic self-signed test only. |

Initial previews cover PDFs, JPEG, PNG and WebP. BMP, TIFF and text input may only display a filename. Check complex layouts and extracted content before relying on any conversion.

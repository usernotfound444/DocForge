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
| Office files and HTML | PDF | Direct import unavailable. |
| Physical scanner | Image | Driver acquisition unavailable. Import saved images. |

Initial previews cover PDFs, JPEG, PNG and WebP. BMP, TIFF and text input may only display a filename. Check complex layouts and extracted content before relying on any conversion.

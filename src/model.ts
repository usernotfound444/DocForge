export const groups = [
  ["Home"],
  ["PDF Editor", "Edit", "Replace text", "Replace image", "Clear notes"],
  [
    "PDF Tools",
    "Merge",
    "Split",
    "Extract",
    "Delete",
    "Duplicate",
    "Reverse",
    "Rotate",
    "Blank",
    "Insert",
    "Replace pages",
    "Remove blanks",
    "Crop",
    "Resize",
    "Two up",
    "Booklet",
    "Compress",
    "Watermark",
    "Background",
    "Remove design",
  ],
  [
    "Converter",
    "Images to PDF",
    "Text to PDF",
    "HTML to PDF",
    "Office to PDF",
    "Page images",
    "Image format",
    "Extract text",
    "Extract images",
    "Word",
    "Excel",
    "PowerPoint",
  ],
  ["OCR Scanner", "OCR", "Scan page", "Save text"],
  [
    "Forms & signatures",
    "Fill",
    "Create field",
    "Edit field",
    "Export fields",
    "Sign with certificate",
    "Validate signatures",
    "Flatten",
    "Inspect",
    "Edit",
  ],
  [
    "Security",
    "Redact",
    "Sanitize",
    "Protect",
    "Unlock",
    "Strip metadata",
    "Inspect",
    "Attachment",
  ],
  [
    "Batch processing",
    "Compress",
    "Copy with name",
    "Rotate",
    "Watermark",
    "Extract",
    "Split",
    "OCR",
    "Page images",
    "Protect",
    "Strip metadata",
    "Image format",
    "Word",
    "Excel",
    "PowerPoint",
    "Extract text",
  ],
  ["Compare", "Compare", "Visual report"],
  ["Recent documents"],
  ["Settings"],
];
export const file = (p: string) => p.split(/[\\/]/).pop() || "";
export const pdf = (path: string) => /\.pdf$/i.test(path);
export const size = (b: number) =>
  b >= 1048576
    ? (b / 1048576).toFixed(2) + " MB"
    : (b / 1024).toFixed(1) + " KB";
export const clamp = (v: number, min = 0, max = 1) =>
  Math.max(min, Math.min(max, v));
export const base = {
  text: "",
  replacement: "",
  kind: "Text",
  color: "#4b3acc",
  font: "Helvetica",
  align: "Left",
  angle: 0,
  size: 18,
  alpha: 1,
  x: 0.1,
  y: 0.1,
  w: 0.35,
  h: 0.08,
  image: "",
  points: [] as number[][],
};
export type Mark = typeof base & { page: number };
export const advice: Record<string, string> = {
  "Office to PDF":
    "Requires x64 LibreOffice. Trusted DOCX, XLSX and PPTX only. Active content and external links may be rejected. Check fonts and pagination.",
  "HTML to PDF":
    "UTF-8 text import only. Script, CSS, images and layout are omitted.",
  "Scan page":
    "Requires DocForgeExtras and a WIA scanner. Choose an export folder to save one PNG, then open it for OCR.",
  "Sign with certificate":
    "Optional pyHanko engine. Choose only your authorized PKCS#12 key. Creates an incremental signature in a new copy. Existing signed or encrypted documents are refused.",
  "Validate signatures":
    "Optional pyHanko engine. Checks embedded PDF signatures against the local trust environment without live revocation data. This cannot establish identity by itself.",
  "Visual report":
    "Export a new PDF. Red pixels show any rendered difference at 96 DPI, including spacing and font changes. Use Compare for the text diff.",
  Background:
    "Place a color, image or text behind existing content. Opaque page artwork can hide backgrounds. Coordinates are fractions from the top left.",
  "Remove design":
    "Removes DocForge 1.1 watermarks and backgrounds on selected pages. Existing arbitrary marks cannot be removed.",
  "Edit field":
    "Rename an existing simple field or change its read-only or required flag. Signature fields are excluded.",
  Sanitize:
    "Build a raster-only copy. Discards scripts, links, fields, hidden text, metadata and attachments. All visible information remains.",
  Edit: "Drag across the page to place an object. Select Move to reposition or resize. Text, ink and images are appearances only. Notes are PDF annotations.",
  "Replace text":
    "Printable ASCII in standard Helvetica, Times, Courier variants or supported WinAnsi TrueType runs. Position adjustments split runs. Check for overflow. All matching runs change. Leave replacement empty to delete. No reflow. Never use for redaction.",
  "Create field":
    "Position on the first selected page in fractions measured from top left. Signature fields are unsigned placeholders.",
  "Replace image":
    "Use Inspect to find a direct resource name. Replaces all uses of that resource on the first selected page. The original dimensions are stretched to fit.",
  Rotate: "Clockwise rotation of selected pages.",
  Extract: "Drag thumbnails to reorder or enter page numbers in output order.",
  Split: "Selected pages are grouped into separate PDFs.",
  Redact:
    "Drag over sensitive regions. Check every page. All pages become images. Text, links, attachments, signatures and form data are discarded. Only marked pixels are removed.",
  Protect: "AES-256. Use distinct passwords. Permissions depend on the reader.",
  Unlock: "An authorized owner password is required.",
  Inspect:
    "Shows document info, attachment names, active entries and top-level fields. Signature presence does not establish validity.",
  Attachment:
    "Type an exact attachment name from Inspect. Saved as .bin. Never run an untrusted attachment.",
  Watermark:
    "Use {page}, {pages} or {date}. Position and size are fractions of the page.",
  Compress:
    "Lossless shares duplicate images, content streams and simple resources. Subset fonts reduces supported embedded WinAnsi TrueType fonts after checking embedding flags, text and rendering. Use only where you have font rights. Images only recompresses suitable RGB and grayscale images and retains text. Remaining presets create JPEG pages and discard selectable text, links, forms and annotations. Compare before sharing.",
  OCR: "Creates a searchable image PDF. Review extracted text below and export corrections as TXT. Existing interactive features are lost.",
  Fill: "Use Inspect first. Enter a JSON object mapping flat field names to strings. For buttons use Yes or Off if supported. No XFA or scripts.",
  Flatten:
    "Permanently flattens supported appearances in the copy. Check all values.",
  Word: "Text extraction to DOCX without original styling or layout.",
  Excel:
    "Splits text on tabs or repeated spaces per sheet. No formula or table recognition.",
  PowerPoint: "Each page becomes an image on a slide.",
  Crop: "Hides the outer margin. Content remains recoverable.",
  Compare:
    "Two PDFs in file order. Scroll together and export a text diff with change categories and visual change bounds. Similarity does not prove identity.",
  "Remove blanks":
    "Drops pages that render entirely near white at 72 DPI. Check for lost details.",
  "Replace pages":
    "Selected pages are removed. Other PDFs are inserted at the first removed position.",
  Insert: "Appends the other PDFs before the first selected page.",
  Blank: "Adds a US Letter page before the first selected page.",
};

export function movePage(order: number[], from: number, to: number) {
  const a = order.slice();
  if (!a.includes(from) || !a.includes(to)) return a;
  const target = a.indexOf(to);
  a.splice(a.indexOf(from), 1);
  a.splice(target, 0, from);
  return a;
}
export function orderFor(range: string, count: number) {
  const pages = Array.from({ length: count }, (_, i) => i + 1);
  const ids = range.split(",").map(Number);
  return ids.length === count &&
    new Set(ids).size === count &&
    ids.every((n) => Number.isInteger(n) && n >= 1 && n <= count)
    ? ids
    : pages;
}

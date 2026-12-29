# User guide

## First session

Install the [prerequisites](ENGINE_SETUP.md). Office, WIA and certificate commands require [optional engines](ENGINE_SETUP.md). Open a file with Ctrl O, drop it on the window or pass an absolute PDF path to docforge.exe. Press Ctrl K to look up a tool. The first tab is the active source. Clicking another tab moves it to the front. Close unrelated tabs before combining files or running a batch. Switching tools can discard pending marks, so finish or cancel them first.

Use the toolbar to choose Single, Pair or Continuous view, adjust zoom, switch fit mode, open navigation, bookmark a page, print the source or toggle fullscreen. Printing is limited to 40 pages and depends on WebView2. The editor's Select mode allows text selection and Ctrl C. Enter a search term and press Enter to cycle through matching pages. Matching text runs are highlighted. Internal links navigate to pages. External links copy the target for review. The navigation menu switches between pages, bookmarks and contents.

## Editing and page management

* In PDF Editor select Edit, choose an object, set properties and drag a rectangle. Choose Ink to draw. Select Move to drag the object or pull the corner handle to resize it. Remove individual marks from the list. Undo and redo apply to the current session. The saved overlays become page graphics. Note creates a PDF comment that Clear notes can identify.
* Replace text targets complete ASCII runs in a narrow subset of Type 1 content. It rewrites a matching text-showing operator. There is no paragraph reflow or precise font matching. For image replacement use Inspect to find a direct image resource, choose the first target page and enter its resource name. Back up the original even when the output looks correct.
* PDF Tools accepts expressions like 1-5, 8, 12-20. Leave the range blank for all pages. Extract respects order and duplicates. Use the thumbnail drag gesture to populate the order or type it. Split groups selected pages by the specified count. Merge, Insert and Replace pages use other tabs in order. Resize, Two up and Booklet use dimensions in points per output cell. Check duplex settings on your printer.
* Compress uses a lossless rewrite or a JPEG page rebuild. The latter can enlarge files, blur text and discard features. Compare output puts the new copy beside its source. Reported sizes refer to complete input and output sets. Watermark supports text or images. Use {page}, {pages} and {date} for running headers, footers or numbering. Position is a fraction of the page from the upper left. Overlays require uncropped, unrotated pages with origin zero.
* Use the export settings to pick a destination or name pattern. Every job writes new files, adding a suffix for name collisions. Paths appear after completion. The app does not open exported files automatically.

## Scans, forms and review

* OCR creates a raster PDF with invisible recognized text. Set languages, render resolution and optional processing first. Orientation relies on sufficient text. Deskew and trimming change visible pixels. Contrast, noise and threshold settings affect recognition. Review the recognized text and confidence, then use Save reviewed text for a separate text file. Corrections do not rewrite the searchable PDF.
* Under Forms & signatures use Inspect to list fields, Use fields to populate the JSON editor, Fill to write supported values, Export fields for JSON, and Flatten for a static copy. Create field supports text, checkbox, dropdown and empty signature widgets. Use a simple name, a page and fractions for placement. Dropdown options use a vertical bar between choices. Date values are ordinary text. Use Edit with Ink, Signature or Image for your own appearance. These placements have no cryptographic effect. For authorized certificate signing and offline verification, follow the [optional engine guide](ENGINE_SETUP.md).
* Security includes inspection, Info and XMP removal, safe-named binary attachment export, Protect, Unlock and Redact. Use the authorized owner password for encrypted exports. Drag black masks across everything to remove, or search and mask matching runs. Inspect every page before confirming and inspect the result in another viewer. Only masked pixels are redacted. See [security](SECURITY.md).
* Compare takes the first two PDFs. Use Continuous for linked scrolling. Export a unified text diff and page-level visual change bounds at 96 DPI. A difference may reflect fonts, spacing or rendering. A match does not establish identical files.

## Batch and history

Batch processing uses all tabs and one to three workers. Choose a name template with {file} and {tool}. Copy with name preserves the source. Pause and Cancel apply to pending jobs. Active workers finish, and completed outputs remain. With history enabled, the Home page can recover an interrupted job’s pending file list. Options, mark content and passwords are intentionally omitted. Check for completed outputs before restarting. Inspect the log or retry failed jobs. Recent documents supports favorites and a single collection label per entry. Search is limited to remembered files and collections. Disable history or clear it in Settings.

## Troubleshooting

If setup fails, install the latest Microsoft runtime and retry. For encrypted sources expand Encrypted source and enter the password. If rendering fails or the worker stops, try trusted smaller inputs, fewer pages or lower DPI. Inspect failed job folders before retrying. Never rely on an unreviewed export as your only copy.

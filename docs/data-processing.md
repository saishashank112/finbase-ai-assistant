# Data Processing & Quality Audit

All six official FinBase knowledge-base PDFs (152 pages total) live unmodified in `backend/data/documents/`.

## Parsing Architecture
- **PyMuPDF (`fitz`)** extracts text blocks, lines, bounding boxes, and font metadata (`size`, `bold`) for accurate heading detection and page tracking.
- **`pdfplumber`** extracts bordered tables with bounding boxes (`find_tables()`). Text lines falling inside table bboxes are skipped in PyMuPDF to eliminate duplicated table prose.
- **Multi-Page Table Stitching:** Headerless continuation tables on consecutive pages are merged into a single atomic table unit when column counts match and no heading/prose intervenes.
- **Dual Table Representation:** Every table is stored as both a clean Markdown table **and** row-wise linearized key-value sentences (e.g., `Loan Slab Code: PL-MICRO; Minimum Amount: ₹50,000; ...`) so both semantic embeddings and BM25 excel.

## Real Data Defects Discovered & Logged
1. **Corrupted INR Glyph (`■` / U+25A0):** All six PDFs lack the `₹` font glyph and visually render a solid square before rupee amounts. `clean_text()` normalizes `■(?=\s*\d)` → `₹` while saving raw snapshots under `backend/data/processed/raw/` and logging replacement counts per file.
2. **Unrendered Markdown Syntax:** Raw `[Section N](#section-n)` ToC links, `**bold**` markers, and backticks are stripped cleanly.
3. **Massive Repeated Boilerplate & Duplicate FAQs:**
   - Sections 4/6/7–20 repeat identical operational standards with incremented IDs (94 repeated template sections across 6 PDFs).
   - Section 23 FAQ Directories contain 600 items (`Q001`–`Q100` per PDF) that are **10 unique FAQs cycled 10 times each**.
   - Template-normalized fingerprinting clusters duplicates into `duplicate_group_id` groups, logs every occurrence in `duplicate_report.json`, and marks only the earliest occurrence `is_canonical=True` for vector indexing.
4. **Malformed Values (Retained Verbatim & Flagged):**
   - `sample_4.pdf` pp. 2–8 (`SAV-OPS-x03`, Contactless Tap daily limit): `₹5,00,0` (missing trailing digit).
   - `sample_5.pdf` p. 9 (Section 21, Loan Cancellation / Reversal Fee): `₹1,00,0 + Interest accrued`.
5. **Wrong Internal Cross-References & Conflicts:**
   - `sample_5.pdf` FAQs cite `Section 4.2`/`4.1` for foreclosure/part-prepayment, whereas body rules live in `Section 6.2`/`6.1`.
   - `sample_5.pdf` mandate registration fee: `₹150–₹400` (Sec 4.2) vs `₹150–₹350` (Sec 21).
   - `sample_5.pdf` foreclosure GST: omitted in Sec 6.2 vs `+ 18% GST Extra` in Sec 21/23.
   - `sample_1.pdf` Sec 5 heading mentions "Digital Gold and Silver", body covers Gold only.
   - `sample_2.pdf` Sec 2 generalizes `T+2` while Sec 21 distinguishes Regulatory vs FinBase SLAs by payment rail (`T+1` P2P/IMPS, `T+5` P2M/ATM/POS).
   - `sample_3.pdf` forex markup GST omitted in Sec 1.x vs `+ GST` in Sec 21; waiver period `membership year` vs `calendar year`.
6. **Missing ToC Sections in Body:** `sample_1.pdf` (Sec 21), `sample_2.pdf` (Sec 22), `sample_3.pdf` (Sec 22), `sample_4.pdf` (Sec 22), `sample_6.pdf` (Sec 21 & 22).

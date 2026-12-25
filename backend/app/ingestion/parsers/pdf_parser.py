"""Structure-aware PDF (PyMuPDF + pdfplumber) and DOCX parsers.

Extracts:
- Document header metadata (title, document code, effective date, authority, classification)
- Table of Contents entries vs actual body sections (detecting missing ToC sections)
- Interleaved prose, section/subsection headings, FAQ items, and structured tables in reading order
- Multi-page table continuation stitching
- Clean Markdown + row-wise natural-language linearization for tables
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import fitz  # PyMuPDF
import pdfplumber
from docx import Document as DocxDocument

from app.ingestion.cleaners.text_cleaner import clean_text

_SECTION_RE = re.compile(r"^Section\s+(\d+(?:\.\d+)?|[A-Z]{2,5}-EXT-\d{3}):\s*(.+)$")
_SUBSECTION_RE = re.compile(r"^(\d+\.\d+)\s+([A-Z][^\n]{2,120})$")
_FAQ_START_RE = re.compile(r"^(Q\d{3}):\s*(.+)$")
_TOC_ENTRY_RE = re.compile(r"Section\s+(\d+):\s*([^\]\n]+)")
_DOC_CODE_RE = re.compile(r"Document Code:\s*(.+)", re.IGNORECASE)
_EFF_DATE_RE = re.compile(r"Effective Date:\s*(.+)", re.IGNORECASE)
_AUTHORITY_RE = re.compile(r"Issuing Authority:\s*(.+)", re.IGNORECASE)
_CLASS_RE = re.compile(r"Classification:\s*(.+)", re.IGNORECASE)

_BOILERPLATE_TITLE_HINTS = (
    "wealth portfolio risk & asset management standards",
    "payment gateway mechanics & settlement standards",
    "credit card processing rules & security standards",
    "savings account telemetry & operational standards",
    "operational procedures, underwriting rules & standards",
    "information security architecture & telemetry standards",
)


@dataclass
class ParsedTable:
    headers: list[str]
    rows: list[list[str]]
    page_start: int
    page_end: int
    section_number: str
    section_title: str

    def to_markdown(self) -> str:
        if not self.headers and not self.rows:
            return ""
        headers = [h.replace("\n", " ").strip() or f"Col {i + 1}" for i, h in enumerate(self.headers)]
        lines = [
            "| " + " | ".join(headers) + " |",
            "| " + " | ".join("---" for _ in headers) + " |",
        ]
        for row in self.rows:
            padded = [
                (row[i] if i < len(row) else "").replace("\n", " ").strip()
                for i in range(len(headers))
            ]
            lines.append("| " + " | ".join(padded) + " |")
        return "\n".join(lines)

    def to_linearized_rows(self) -> str:
        headers = [h.replace("\n", " ").strip() or f"Column {i + 1}" for i, h in enumerate(self.headers)]
        out: list[str] = []
        for row in self.rows:
            pairs = []
            for i, col_name in enumerate(headers):
                val = (row[i] if i < len(row) else "").replace("\n", " ").strip()
                if val:
                    pairs.append(f"{col_name}: {val}")
            if pairs:
                out.append("; ".join(pairs) + ".")
        return "\n".join(out)


@dataclass
class ParsedDocument:
    filename: str
    document_title: str
    document_code: str
    effective_date: str
    issuing_authority: str
    classification: str
    document_category: str
    page_count: int
    toc_sections: list[str] = field(default_factory=list)
    missing_toc_sections: list[str] = field(default_factory=list)
    units: list[dict[str, Any]] = field(default_factory=list)
    tables_count: int = 0
    currency_replacements: int = 0
    markdown_artifacts_cleaned: int = 0
    raw_pages: list[dict[str, Any]] = field(default_factory=list)


def _classify_content_role(section_number: str, section_title: str, is_faq: bool = False) -> str:
    lower_title = section_title.lower()
    if is_faq:
        return "faq_canonical"
    if "-EXT-" in str(section_number):
        return "ext_annexure"
    if any(hint in lower_title for hint in _BOILERPLATE_TITLE_HINTS):
        return "ops_standard_canonical"
    if "master schedule" in lower_title or "sla and compensation matrix" in lower_title:
        return "fee_schedule"
    if "table of contents" in lower_title:
        return "toc"
    return "core_policy"


def _normalize_cell(cell: Any) -> str:
    if cell is None:
        return ""
    return re.sub(r"\s+", " ", str(cell)).strip()


def _extract_pdf_elements(pdf_path: Path) -> tuple[list[dict[str, Any]], int, dict[str, Any]]:
    """Extract ordered text lines and bordered tables page-by-page using PyMuPDF + pdfplumber."""
    fitz_doc = fitz.open(str(pdf_path))
    if fitz_doc.is_encrypted:
        fitz_doc.close()
        raise ValueError(f"PDF is encrypted and cannot be parsed: {pdf_path.name}")

    page_count = len(fitz_doc)
    if page_count == 0:
        fitz_doc.close()
        raise ValueError(f"PDF has zero pages: {pdf_path.name}")

    pages_data: list[dict[str, Any]] = []
    header_meta = {
        "title": "",
        "document_code": "",
        "effective_date": "",
        "issuing_authority": "",
        "classification": "",
    }

    with pdfplumber.open(str(pdf_path)) as plumber_doc:
        for idx in range(page_count):
            page_num = idx + 1
            f_page = fitz_doc[idx]
            p_page = plumber_doc.pages[idx]
            page_height = float(f_page.rect.height)

            # Extract tables + bounding boxes via pdfplumber
            found_tables = p_page.find_tables(
                table_settings={
                    "vertical_strategy": "lines",
                    "horizontal_strategy": "lines",
                    "snap_tolerance": 4,
                    "join_tolerance": 4,
                }
            )
            table_bboxes: list[tuple[float, float, float, float]] = []
            elements: list[dict[str, Any]] = []
            for tbl in found_tables:
                raw_rows = tbl.extract() or []
                cleaned_rows = [
                    [_normalize_cell(c) for c in row]
                    for row in raw_rows
                    if any(_normalize_cell(c) for c in row)
                ]
                if not cleaned_rows:
                    continue
                bbox = tuple(float(v) for v in tbl.bbox)
                table_bboxes.append(bbox)
                elements.append(
                    {
                        "kind": "table",
                        "y0": bbox[1],
                        "y1": bbox[3],
                        "page": page_num,
                        "rows": cleaned_rows,
                    }
                )

            # Extract text lines via PyMuPDF dict API, skipping lines inside table bboxes
            page_dict = f_page.get_text("dict")
            raw_text_lines: list[str] = []
            for block in page_dict.get("blocks", []):
                if block.get("type") != 0:
                    continue
                for line in block.get("lines", []):
                    bbox = line.get("bbox", [0, 0, 0, 0])
                    cx = (bbox[0] + bbox[2]) / 2.0
                    cy = (bbox[1] + bbox[3]) / 2.0
                    text = "".join(span.get("text", "") for span in line.get("spans", [])).strip()
                    if not text:
                        continue
                    raw_text_lines.append(text)
                    in_table = any(
                        (tb[0] - 2 <= cx <= tb[2] + 2) and (tb[1] - 2 <= cy <= tb[3] + 2)
                        for tb in table_bboxes
                    )
                    if in_table:
                        continue
                    max_font = max((span.get("size", 10.0) for span in line.get("spans", [])), default=10.0)
                    is_bold = any(bool(span.get("flags", 0) & 16) for span in line.get("spans", []))
                    elements.append(
                        {
                            "kind": "line",
                            "y0": float(bbox[1]),
                            "y1": float(bbox[3]),
                            "page": page_num,
                            "text": text,
                            "font_size": float(max_font),
                            "is_bold": is_bold,
                        }
                    )

            elements.sort(key=lambda el: (el["y0"], el["kind"] != "line"))
            pages_data.append(
                {
                    "page_number": page_num,
                    "page_height": page_height,
                    "raw_text": "\n".join(raw_text_lines),
                    "elements": elements,
                }
            )

    fitz_doc.close()

    # Extract header metadata from page 1 top lines
    p1_lines = [el for el in pages_data[0]["elements"] if el["kind"] == "line"][:12]
    title_parts: list[str] = []
    for line in p1_lines:
        txt = line["text"]
        if m := _DOC_CODE_RE.match(txt):
            header_meta["document_code"] = m.group(1).strip()
            break
        if line["font_size"] >= 14.0 or (not header_meta["document_code"] and len(title_parts) < 2):
            if "document code" not in txt.lower() and "table of contents" not in txt.lower():
                title_parts.append(txt)
    header_meta["title"] = " ".join(title_parts).strip() or pdf_path.stem

    for line in p1_lines:
        txt = line["text"]
        if m := _DOC_CODE_RE.match(txt):
            header_meta["document_code"] = m.group(1).strip()
        elif m := _EFF_DATE_RE.match(txt):
            header_meta["effective_date"] = m.group(1).strip()
        elif m := _AUTHORITY_RE.match(txt):
            header_meta["issuing_authority"] = m.group(1).strip()
        elif m := _CLASS_RE.match(txt):
            header_meta["classification"] = m.group(1).strip()

    return pages_data, page_count, header_meta


def parse_pdf(pdf_path: Path, document_category: str) -> ParsedDocument:
    """Parse a FinBase PDF into clean hierarchical section/table/FAQ units."""
    pages_data, page_count, meta = _extract_pdf_elements(pdf_path)

    doc = ParsedDocument(
        filename=pdf_path.name,
        document_title=meta["title"],
        document_code=meta["document_code"] or pdf_path.stem.upper(),
        effective_date=meta["effective_date"] or "Unknown",
        issuing_authority=meta["issuing_authority"],
        classification=meta["classification"],
        document_category=document_category,
        page_count=page_count,
        raw_pages=[
            {"page_number": p["page_number"], "raw_text": p["raw_text"]} for p in pages_data
        ],
    )

    # State machine walking all elements in reading order
    in_toc = False
    toc_section_nums: list[str] = []
    body_section_nums: set[str] = set()
    units: list[dict[str, Any]] = []

    current_unit: dict[str, Any] | None = None
    last_table_unit: dict[str, Any] | None = None
    last_table_page: int = -1
    last_table_ncols: int = -1
    parent_section_number = "0"
    parent_section_title = "Overview"
    unit_seq = 0

    def flush_unit() -> None:
        nonlocal current_unit
        if current_unit is None:
            return
        raw_body = "\n".join(current_unit["lines"]).strip()
        if not raw_body and not current_unit.get("is_table"):
            current_unit = None
            return
        cleaned = clean_text(raw_body)
        doc.currency_replacements += cleaned.currency_replacements
        doc.markdown_artifacts_cleaned += cleaned.markdown_artifacts_cleaned
        current_unit["raw_text"] = raw_body
        current_unit["cleaned_text"] = cleaned.cleaned_text
        current_unit.pop("lines", None)
        units.append(current_unit)
        current_unit = None

    def start_unit(
        *,
        section_number: str,
        section_title: str,
        page_number: int,
        content_role: str,
        is_table: bool = False,
        initial_lines: list[str] | None = None,
    ) -> dict[str, Any]:
        nonlocal unit_seq, current_unit
        flush_unit()
        unit_seq += 1
        current_unit = {
            "unit_id": f"{pdf_path.stem}-U{unit_seq:04d}",
            "source_filename": pdf_path.name,
            "document_title": doc.document_title,
            "document_code": doc.document_code,
            "document_category": doc.document_category,
            "effective_date": doc.effective_date,
            "section_number": section_number,
            "section_title": section_title,
            "page_number": page_number,
            "page_end": page_number,
            "content_role": content_role,
            "is_table": is_table,
            "lines": list(initial_lines or []),
        }
        return current_unit

    for page in pages_data:
        page_num = page["page_number"]
        page_elems = page["elements"]
        first_elem_seen = False

        for el in page_elems:
            if el["kind"] == "line":
                text = el["text"]
                # Skip document header lines before ToC / Section 1
                if page_num == 1 and not in_toc and parent_section_number == "0":
                    if text.lower().startswith("table of contents"):
                        in_toc = True
                        start_unit(
                            section_number="TOC",
                            section_title="Table of Contents",
                            page_number=page_num,
                            content_role="toc",
                            initial_lines=[text],
                        )
                        continue
                    if not _SECTION_RE.match(text):
                        continue

                # ToC entries
                if in_toc:
                    if m_sec := _SECTION_RE.match(text):
                        in_toc = False
                        flush_unit()
                        # fall through to normal section handling
                    else:
                        if m_toc := _TOC_ENTRY_RE.search(text):
                            toc_section_nums.append(m_toc.group(1))
                        if current_unit is not None:
                            current_unit["lines"].append(text)
                            current_unit["page_end"] = page_num
                        continue

                # Detect main Section heading
                if m_sec := _SECTION_RE.match(text):
                    sec_num = m_sec.group(1)
                    sec_title = m_sec.group(2).strip()
                    base_num = sec_num.split(".")[0]
                    body_section_nums.add(base_num)
                    parent_section_number = sec_num
                    parent_section_title = sec_title
                    role = _classify_content_role(sec_num, sec_title)
                    start_unit(
                        section_number=sec_num,
                        section_title=sec_title,
                        page_number=page_num,
                        content_role=role,
                        initial_lines=[f"Section {sec_num}: {sec_title}"],
                    )
                    first_elem_seen = True
                    continue

                # Detect FAQ Q### heading inside FAQ Directory
                if m_faq := _FAQ_START_RE.match(text):
                    faq_id = m_faq.group(1)
                    start_unit(
                        section_number=parent_section_number,
                        section_title=f"{parent_section_title} ({faq_id})",
                        page_number=page_num,
                        content_role="faq_canonical",
                        initial_lines=[text],
                    )
                    first_elem_seen = True
                    continue

                # Detect Subsection heading (e.g., 1.1 FinBase Neo Credit Card)
                if m_sub := _SUBSECTION_RE.match(text):
                    # Avoid false matches on bulleted items or monetary lines
                    sub_num = m_sub.group(1)
                    sub_title = m_sub.group(2).strip()
                    if el["is_bold"] or el["font_size"] >= 10.5:
                        role = _classify_content_role(sub_num, sub_title)
                        start_unit(
                            section_number=sub_num,
                            section_title=sub_title,
                            page_number=page_num,
                            content_role=role,
                            initial_lines=[f"{sub_num} {sub_title}"],
                        )
                        first_elem_seen = True
                        continue

                # Append regular prose line (handle wrapped FAQ question titles cleanly)
                if current_unit is not None:
                    current_unit["lines"].append(text)
                    current_unit["page_end"] = page_num
                first_elem_seen = True

            elif el["kind"] == "table":
                rows = el["rows"]
                ncols = len(rows[0]) if rows else 0
                # Check multi-page continuation of previous table (no intervening heading/prose AND not a repeated header)
                is_continuation = (
                    not first_elem_seen
                    and last_table_unit is not None
                    and last_table_page == page_num - 1
                    and ncols == last_table_ncols
                    and bool(rows)
                    and rows[0] != last_table_unit["table_headers"]
                )

                if is_continuation and last_table_unit is not None:
                    existing_headers = last_table_unit["table_headers"]
                    # Skip repeated header row if present
                    new_rows = rows[1:] if rows and rows[0] == existing_headers else rows
                    last_table_unit["table_rows"].extend(new_rows)
                    last_table_unit["page_end"] = page_num
                    last_table_page = page_num
                    # Rebuild table text
                    parsed_tbl = ParsedTable(
                        headers=existing_headers,
                        rows=last_table_unit["table_rows"],
                        page_start=last_table_unit["page_number"],
                        page_end=page_num,
                        section_number=last_table_unit["section_number"],
                        section_title=last_table_unit["section_title"],
                    )
                    raw_tbl = (
                        f"Table — Section {parsed_tbl.section_number}: {parsed_tbl.section_title}\n"
                        f"{parsed_tbl.to_markdown()}\n\nStructured rows:\n{parsed_tbl.to_linearized_rows()}"
                    )
                    cleaned_tbl = clean_text(raw_tbl)
                    # Note: delta replacements logged cleanly
                    last_table_unit["raw_text"] = raw_tbl
                    last_table_unit["cleaned_text"] = cleaned_tbl.cleaned_text
                    first_elem_seen = True
                    continue

                # Flush preceding prose unit so table stays atomic with exact metadata!
                flush_unit()
                doc.tables_count += 1
                headers = rows[0]
                body_rows = rows[1:] if len(rows) > 1 else []
                parsed_tbl = ParsedTable(
                    headers=headers,
                    rows=body_rows,
                    page_start=page_num,
                    page_end=page_num,
                    section_number=parent_section_number,
                    section_title=parent_section_title,
                )
                raw_tbl = (
                    f"Table — Section {parent_section_number}: {parent_section_title}\n"
                    f"{parsed_tbl.to_markdown()}\n\nStructured rows:\n{parsed_tbl.to_linearized_rows()}"
                )
                cleaned_tbl = clean_text(raw_tbl)
                doc.currency_replacements += cleaned_tbl.currency_replacements
                doc.markdown_artifacts_cleaned += cleaned_tbl.markdown_artifacts_cleaned

                unit_seq += 1
                role = _classify_content_role(parent_section_number, parent_section_title)
                table_unit = {
                    "unit_id": f"{pdf_path.stem}-U{unit_seq:04d}",
                    "source_filename": pdf_path.name,
                    "document_title": doc.document_title,
                    "document_code": doc.document_code,
                    "document_category": doc.document_category,
                    "effective_date": doc.effective_date,
                    "section_number": parent_section_number,
                    "section_title": parent_section_title,
                    "page_number": page_num,
                    "page_end": page_num,
                    "content_role": role,
                    "is_table": True,
                    "table_headers": headers,
                    "table_rows": list(body_rows),
                    "raw_text": raw_tbl,
                    "cleaned_text": cleaned_tbl.cleaned_text,
                }
                units.append(table_unit)
                last_table_unit = table_unit
                last_table_page = page_num
                last_table_ncols = ncols
                first_elem_seen = True

    flush_unit()

    # Remove internal table arrays before saving/chunking? Keep lightweight copy count only
    for u in units:
        u.pop("table_headers", None)
        u.pop("table_rows", None)

    doc.toc_sections = toc_section_nums
    doc.missing_toc_sections = [
        f"Section {num}" for num in toc_section_nums if num not in body_section_nums
    ]
    doc.units = units
    return doc


def parse_docx(docx_path: Path, document_category: str) -> ParsedDocument:
    """Parse a DOCX document (paragraphs + tables) for extensible multi-format ingestion."""
    word_doc = DocxDocument(str(docx_path))
    units: list[dict[str, Any]] = []
    current_lines: list[str] = []
    current_title = "Overview"
    current_sec = "1"
    seq = 0
    curr_repl = 0
    md_repl = 0

    def flush() -> None:
        nonlocal seq, current_lines, curr_repl, md_repl
        if not current_lines:
            return
        raw = "\n".join(current_lines).strip()
        cleaned = clean_text(raw)
        curr_repl += cleaned.currency_replacements
        md_repl += cleaned.markdown_artifacts_cleaned
        seq += 1
        units.append(
            {
                "unit_id": f"{docx_path.stem}-U{seq:04d}",
                "source_filename": docx_path.name,
                "document_title": docx_path.stem.replace("_", " "),
                "document_code": docx_path.stem.upper(),
                "document_category": document_category,
                "effective_date": "Unknown",
                "section_number": current_sec,
                "section_title": current_title,
                "page_number": 1,
                "page_end": 1,
                "content_role": "core_policy",
                "is_table": False,
                "raw_text": raw,
                "cleaned_text": cleaned.cleaned_text,
            }
        )
        current_lines = []

    for para in word_doc.paragraphs:
        txt = para.text.strip()
        if not txt:
            continue
        if para.style and "heading" in para.style.name.lower():
            flush()
            m = re.match(r"^(\d+(?:\.\d+)?)\s*\.?\s*(.+)$", txt)
            if m:
                current_sec, current_title = m.group(1), m.group(2)
            else:
                current_title = txt
            current_lines = [txt]
        else:
            current_lines.append(txt)
    flush()

    tables_count = len(word_doc.tables)
    for t_idx, tbl in enumerate(word_doc.tables, start=1):
        rows = [[_normalize_cell(cell.text) for cell in row.cells] for row in tbl.rows]
        if not rows:
            continue
        parsed_tbl = ParsedTable(
            headers=rows[0],
            rows=rows[1:],
            page_start=1,
            page_end=1,
            section_number=f"T{t_idx}",
            section_title=f"Table {t_idx}",
        )
        raw = f"Table {t_idx}\n{parsed_tbl.to_markdown()}\n\nStructured rows:\n{parsed_tbl.to_linearized_rows()}"
        cleaned = clean_text(raw)
        seq += 1
        units.append(
            {
                "unit_id": f"{docx_path.stem}-U{seq:04d}",
                "source_filename": docx_path.name,
                "document_title": docx_path.stem.replace("_", " "),
                "document_code": docx_path.stem.upper(),
                "document_category": document_category,
                "effective_date": "Unknown",
                "section_number": f"T{t_idx}",
                "section_title": f"Table {t_idx}",
                "page_number": 1,
                "page_end": 1,
                "content_role": "core_policy",
                "is_table": True,
                "raw_text": raw,
                "cleaned_text": cleaned.cleaned_text,
            }
        )

    return ParsedDocument(
        filename=docx_path.name,
        document_title=docx_path.stem.replace("_", " "),
        document_code=docx_path.stem.upper(),
        effective_date="Unknown",
        issuing_authority="",
        classification="",
        document_category=document_category,
        page_count=1,
        units=units,
        tables_count=tables_count,
        currency_replacements=curr_repl,
        markdown_artifacts_cleaned=md_repl,
    )

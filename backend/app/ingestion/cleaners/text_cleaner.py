"""Text cleaning, currency glyph normalization, anomaly flagging, and deduplication."""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any

# Corrupted rupee glyph in the supplied PDFs:
# - Visual PDF / raw font: ■ (U+25A0)
# - PyMuPDF text extraction maps the missing ₹ glyph to standalone ASCII 'I' before digits
# - pdfplumber table extraction maps the same missing ₹ glyph to standalone ASCII 'n' before digits
_CURRENCY_GLYPH_RE = re.compile(r"(?:■(?=\s*\d)|(?<![A-Za-z0-9])[In](?=\d))")
_MARKDOWN_BOLD_RE = re.compile(r"\*\*(.+?)\*\*")
_MARKDOWN_LINK_RE = re.compile(r"\[([^\]]+)\]\(#[^)]+\)")
_INLINE_BACKTICK_RE = re.compile(r"`([^`]+)`")
_MULTI_SPACE_RE = re.compile(r"[ \t]{2,}")
_MULTI_NEWLINE_RE = re.compile(r"\n{3,}")

# Anomaly detectors tuned transparently for real FinBase source defects (never auto-corrected!)
_MALFORMED_INR_PATTERNS = [
    (
        re.compile(r"₹\s*5,00,0(?!\d)"),
        "MALFORMED_CURRENCY_VALUE",
        "Source contains ambiguous malformed figure '5,00,0' (missing trailing digit; could be ₹5,000 or ₹50,000). Do not guess.",
    ),
    (
        re.compile(r"₹\s*1,00,0(?!\d)"),
        "MALFORMED_CURRENCY_VALUE",
        "Source contains ambiguous malformed figure '1,00,0' (malformed grouping; could be ₹1,000 or ₹10,000). Do not guess.",
    ),
]

# Patterns for template-normalized duplicate fingerprinting
_DYNAMIC_ID_PATTERNS = [
    (re.compile(r"\bQ\d{3}\b"), "QXXX"),
    (re.compile(r"\((?:Wealth product query|Payment incident case|Card operational case|Operational inquiry|Operational case|Security case)\s+\d+\)"), "(CASE N)"),
    (re.compile(r"\b(?:WLTH-POL|PAY-SOP|CC-RULE|SAV-RULE|PL-REG|SEC-POL)-\d{3}\b"), "CLAUSE-XXX"),
    (re.compile(r"\b(?:WLTH-SEBI|PAY-REC|CC-BILL|SAV-AUD|PL-VAL|SEC-LOG)-\d{4}\b"), "AUDIT-XXXX"),
    (re.compile(r"\b(?:WLT-CAT|PL|SAV-CAT|KYC-SEC-DIR)-0?\d+\b"), "CAT-XX"),
    (re.compile(r"\b(?:FB-WLTH|FB-PAY-MEC|FB-CCO|FB-SAV-OPS|FB-OPS|FB-SEC-STD)-\d{3}\b"), "STD-XXX"),
    (re.compile(r"\b(?:PAY-ERR|CC-SEC|SAV-OPS|MET-PL)-\d{3,4}\b"), "ROW-XXX"),
    (re.compile(r"\b(?:FB-STD-[A-Z]+|REG)-\d{4}\b"), "EXT-XXXX"),
    (re.compile(r"Risk Level \d+"), "Risk Level N"),
    (re.compile(r"Central Clearing Switch node \d+"), "Switch node N"),
    (re.compile(r"\b(Section|Standard|Guideline|Protocol|Rule|Clause)\s+\d+(?:\.\d+)?\b"), r"\1 N"),
    (re.compile(r"\bStandards?\s+\d+\b"), "Standards N"),
    (re.compile(r"\s+"), " "),
]


@dataclass
class CleaningResult:
    cleaned_text: str
    raw_text: str
    currency_replacements: int = 0
    markdown_artifacts_cleaned: int = 0


def clean_text(raw_text: str) -> CleaningResult:
    """Clean extraction artifacts while preserving raw numbers, policies, and symbols."""
    if not raw_text:
        return CleaningResult(cleaned_text="", raw_text="")

    text = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("\u00a0", " ")  # non-breaking space

    # 1. Normalize corrupted rupee glyph ■ -> ₹ ONLY when adjacent to digits (logged!)
    text, curr_count = _CURRENCY_GLYPH_RE.subn("₹", text)

    # 2. Strip unrendered Markdown wrappers (**bold**, [label](#anchor), `code`)
    md_count = 0
    text, n = _MARKDOWN_LINK_RE.subn(r"\1", text)
    md_count += n
    text, n = _MARKDOWN_BOLD_RE.subn(r"\1", text)
    md_count += n
    text, n = _INLINE_BACKTICK_RE.subn(r"\1", text)
    md_count += n

    # 3. Normalize horizontal whitespace and excessive blank lines
    lines = [_MULTI_SPACE_RE.sub(" ", line).strip() for line in text.split("\n")]
    normalized = "\n".join(lines)
    normalized = _MULTI_NEWLINE_RE.sub("\n\n", normalized).strip()

    return CleaningResult(
        cleaned_text=normalized,
        raw_text=raw_text,
        currency_replacements=curr_count,
        markdown_artifacts_cleaned=md_count,
    )


def template_fingerprint(text: str) -> str:
    """Generate a normalized signature to cluster repeated boilerplate/FAQ templates."""
    fp = text.lower().strip()
    # Apply case-sensitive rules on original first for clean ID masking
    masked = text
    for pattern, repl in _DYNAMIC_ID_PATTERNS:
        masked = pattern.sub(repl, masked)
    # Remove punctuation variance and trailing digits attached to headings
    masked = re.sub(r"\s+", " ", masked).strip().lower()
    masked = re.sub(r"[^a-z0-9₹%.\s/-]", "", masked)
    if not masked:
        return fp
    import hashlib

    return hashlib.sha256(masked.encode("utf-8")).hexdigest()[:16]


def detect_unit_anomalies(
    *,
    filename: str,
    document_code: str,
    section_number: str,
    page_number: int,
    text: str,
) -> list[dict[str, Any]]:
    """Flag malformed figures, internal cross-ref mismatches, and known policy conflicts."""
    flags: list[dict[str, Any]] = []
    lower = text.lower()

    for pattern, code, note in _MALFORMED_INR_PATTERNS:
        if pattern.search(text):
            flags.append(
                {
                    "code": code,
                    "severity": "high",
                    "source_filename": filename,
                    "document_code": document_code,
                    "section_number": section_number,
                    "page_number": page_number,
                    "description": note,
                }
            )

    # sample_5.pdf FAQ wrong cross-references (FAQs cite Section 4.2/4.1 instead of body 6.2/6.1)
    if filename == "sample_5.pdf" and section_number == "23":
        if "section 4.2" in lower and "foreclos" in lower:
            flags.append(
                {
                    "code": "WRONG_INTERNAL_CROSS_REF",
                    "severity": "medium",
                    "source_filename": filename,
                    "document_code": document_code,
                    "section_number": section_number,
                    "page_number": page_number,
                    "description": (
                        "FAQ cites 'Section 4.2' for foreclosure rules, but in the body text "
                        "foreclosure rules are located in Section 6.2 (Section 4.2 covers Processing Fees)."
                    ),
                }
            )
        if "section 4.1" in lower and "part-prepay" in lower:
            flags.append(
                {
                    "code": "WRONG_INTERNAL_CROSS_REF",
                    "severity": "medium",
                    "source_filename": filename,
                    "document_code": document_code,
                    "section_number": section_number,
                    "page_number": page_number,
                    "description": (
                        "FAQ cites 'Section 4.1' for part-prepayment rules, but in the body text "
                        "part-prepayment is in Section 6.1 (Section 4.1 covers APR)."
                    ),
                }
            )
        if "12, 24, 36, 48, and 60" in lower:
            flags.append(
                {
                    "code": "CONFLICTING_TENURE_LIST",
                    "severity": "low",
                    "source_filename": filename,
                    "document_code": document_code,
                    "section_number": section_number,
                    "page_number": page_number,
                    "description": (
                        "FAQ omits 18-month tenure, whereas Section 3 (PL-MICRO slab) permits 12, 18, and 24 months."
                    ),
                }
            )

    # sample_5.pdf mandate registration fee range conflict
    if filename == "sample_5.pdf" and section_number == "4.2" and "150 to" in lower and "400" in lower:
        flags.append(
            {
                "code": "CONFLICTING_FEE_RANGE",
                "severity": "medium",
                "source_filename": filename,
                "document_code": document_code,
                "section_number": section_number,
                "page_number": page_number,
                "description": (
                    "Section 4.2 lists e-mandate registration fee as ₹150–₹400, whereas Section 21 "
                    "Master Schedule lists ₹150–₹350."
                ),
            }
        )
    if filename == "sample_5.pdf" and section_number == "21" and "150 - ₹350" in text:
        flags.append(
            {
                "code": "CONFLICTING_FEE_RANGE",
                "severity": "medium",
                "source_filename": filename,
                "document_code": document_code,
                "section_number": section_number,
                "page_number": page_number,
                "description": (
                    "Section 21 lists e-mandate registration fee as ₹150–₹350, whereas Section 4.2 "
                    "lists ₹150–₹400."
                ),
            }
        )

    # sample_5.pdf foreclosure GST omission in body 6.2 vs Sec 21/23
    if filename == "sample_5.pdf" and section_number == "6.2" and "gst" not in lower:
        flags.append(
            {
                "code": "GST_OMISSION_CONFLICT",
                "severity": "medium",
                "source_filename": filename,
                "document_code": document_code,
                "section_number": section_number,
                "page_number": page_number,
                "description": (
                    "Section 6.2 states 3% / 1.5% foreclosure charges without mentioning GST, while "
                    "Section 21 and Section 23 FAQs explicitly add '+ 18% GST Extra'."
                ),
            }
        )

    # sample_1.pdf Section 5 title promises Silver, body covers Gold only
    if (
        filename == "sample_1.pdf"
        and section_number == "5"
        and "digital gold and silver" in lower
        and lower.count("silver") == 1
    ):
        flags.append(
            {
                "code": "MISSING_SUBPRODUCT_TERMS",
                "severity": "medium",
                "source_filename": filename,
                "document_code": document_code,
                "section_number": section_number,
                "page_number": page_number,
                "description": (
                    "Section 5 heading references '24K Digital Gold and Silver', but the body text "
                    "contains terms for Digital Gold only (no Silver purity, limits, or delivery rules)."
                ),
            }
        )

    # sample_2.pdf SLA wording variance
    if filename == "sample_2.pdf" and section_number == "2" and "t+2 business days" in lower:
        flags.append(
            {
                "code": "SLA_POLICY_NUANCE",
                "severity": "medium",
                "source_filename": filename,
                "document_code": document_code,
                "section_number": section_number,
                "page_number": page_number,
                "description": (
                    "Section 2 generalizes failed transaction auto-reversal as T+2 business days "
                    "(compensation beyond T+2). Section 21 SLA Matrix differentiates Regulatory vs "
                    "FinBase SLAs by channel (e.g., P2P UPI Reg T+1 / comp >T+2; P2M & ATM Reg T+5 / comp >T+5; IMPS T+1)."
                ),
            }
        )

    # sample_2.pdf undefined mandate bounce fee
    if filename == "sample_2.pdf" and "standard bounce fee" in lower:
        flags.append(
            {
                "code": "UNDEFINED_FEE_AMOUNT",
                "severity": "low",
                "source_filename": filename,
                "document_code": document_code,
                "section_number": section_number,
                "page_number": page_number,
                "description": (
                    "Response code U88 references 'standard bounce fee' without specifying an exact "
                    "amount in sample_2.pdf (note: sample_5.pdf specifies ₹500 + 18% GST for personal loan EMI bounce only)."
                ),
            }
        )

    # sample_3.pdf forex markup GST omission in Sec 1.x vs Sec 21
    if filename == "sample_3.pdf" and section_number in {"1.1", "1.2", "1.3"} and "markup" in lower and "gst" not in lower:
        flags.append(
            {
                "code": "GST_OMISSION_CONFLICT",
                "severity": "low",
                "source_filename": filename,
                "document_code": document_code,
                "section_number": section_number,
                "page_number": page_number,
                "description": (
                    f"Section {section_number} states foreign currency markup percentage without mentioning GST, "
                    "whereas Section 21 Fee Schedule lists '+ GST'."
                ),
            }
        )

    # sample_3.pdf Luxe waiver calendar vs membership year
    if filename == "sample_3.pdf" and section_number == "23" and "previous calendar year" in lower:
        flags.append(
            {
                "code": "WAIVER_PERIOD_CONFLICT",
                "severity": "low",
                "source_filename": filename,
                "document_code": document_code,
                "section_number": section_number,
                "page_number": page_number,
                "description": (
                    "FAQ refers to 'previous calendar year' for Luxe fee waiver spend, whereas "
                    "Section 1.2 states 'preceding membership year'."
                ),
            }
        )

    return flags


@dataclass
class DuplicateCluster:
    cluster_id: str
    document_filename: str
    content_role: str
    canonical_unit_id: str
    canonical_section: str
    canonical_page: int
    total_occurrences: int
    duplicate_locations: list[dict[str, Any]] = field(default_factory=list)
    sample_text: str = ""


def cluster_duplicates(units: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Group template-identical units across a document without silently deleting records.

    Returns (updated_units, duplicate_clusters_report).
    """
    groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for unit in units:
        if unit.get("content_role") == "toc":
            unit["is_canonical"] = False
            unit["duplicate_group_id"] = f"{unit['source_filename']}::toc"
            unit["duplicate_count"] = 1
            unit["duplicate_locations"] = []
            continue
        fp = template_fingerprint(unit["cleaned_text"])
        key = (unit["source_filename"], fp)
        groups[key].append(unit)

    clusters_report: list[dict[str, Any]] = []
    cluster_seq = 0
    for (filename, fp), members in groups.items():
        cluster_seq += 1
        group_id = f"DUP-{cluster_seq:04d}-{fp[:8]}"
        # Choose earliest page / section occurrence as canonical representative
        canonical = sorted(
            members, key=lambda u: (u["page_number"], str(u["section_number"]), u["unit_id"])
        )[0]
        locations = [
            {
                "unit_id": m["unit_id"],
                "section_number": m["section_number"],
                "section_title": m["section_title"],
                "page_number": m["page_number"],
            }
            for m in members
        ]
        for m in members:
            m["duplicate_group_id"] = group_id
            m["is_canonical"] = m["unit_id"] == canonical["unit_id"]
            m["duplicate_count"] = len(members)
            m["duplicate_locations"] = (
                [loc for loc in locations if loc["unit_id"] != canonical["unit_id"]]
                if m["is_canonical"]
                else []
            )
            # Upgrade role tag for duplicates so analytics/UI are crystal clear
            if not m["is_canonical"]:
                role = m.get("content_role", "core_policy")
                if role == "faq_canonical":
                    m["content_role"] = "faq_duplicate"
                elif role == "ops_standard_canonical":
                    m["content_role"] = "ops_standard_duplicate"
                else:
                    m["content_role"] = f"{role}_duplicate"

        if len(members) > 1:
            clusters_report.append(
                {
                    "cluster_id": group_id,
                    "source_filename": filename,
                    "content_role": canonical.get("content_role", ""),
                    "canonical_unit_id": canonical["unit_id"],
                    "canonical_section": canonical["section_number"],
                    "canonical_page": canonical["page_number"],
                    "total_occurrences": len(members),
                    "duplicate_count": len(members) - 1,
                    "sample_text": canonical["cleaned_text"][:220],
                    "locations": locations[:25],  # keep report compact while recording full count
                }
            )

    return units, clusters_report

"""Unit tests for text cleaning, currency normalization, anomaly detection, dedup, and chunking."""

from __future__ import annotations

from app.ingestion.chunkers.structure_chunker import chunk_units
from app.ingestion.cleaners.text_cleaner import (
    clean_text,
    cluster_duplicates,
    detect_unit_anomalies,
    template_fingerprint,
)
from app.ingestion.parsers.pdf_parser import ParsedTable


def test_currency_glyph_normalization_logged():
    raw = "Minimum deposit is ■1,000 up to I50,00,000. Table cell n100 SIP. Section 1 and Bullet ■ stay intact."
    res = clean_text(raw)
    assert res.currency_replacements == 3
    assert "₹1,000" in res.cleaned_text
    assert "₹50,00,000" in res.cleaned_text
    assert "₹100 SIP" in res.cleaned_text
    assert "Section 1" in res.cleaned_text
    assert "Bullet ■ stay intact." in res.cleaned_text


def test_markdown_artifact_cleanup():
    raw = "• [Section 1: Test](#section-1)\nRate is **7.50% p.a.** Contact `support@finbase.com`."
    res = clean_text(raw)
    assert "**" not in res.cleaned_text
    assert "(#section-1)" not in res.cleaned_text
    assert "`" not in res.cleaned_text
    assert "7.50% p.a." in res.cleaned_text
    assert "support@finbase.com" in res.cleaned_text
    assert res.markdown_artifacts_cleaned == 3


def test_anomaly_detection_flags_malformed_and_conflicts():
    a1 = detect_unit_anomalies(
        filename="sample_5.pdf",
        document_code="FB-POL-PL-2026-V4",
        section_number="21",
        page_number=9,
        text="Loan Cancellation / Reversal Fee: ₹1,00,0 + Interest accrued during cooling days",
    )
    assert any(a["code"] == "MALFORMED_CURRENCY_VALUE" for a in a1)

    a2 = detect_unit_anomalies(
        filename="sample_4.pdf",
        document_code="FB-POL-SAV-2026-V3",
        section_number="4",
        page_number=2,
        text="SAV-OPS-403 Contactless Tap ₹5,00,0 ₹25,000 Free",
    )
    assert any(a["code"] == "MALFORMED_CURRENCY_VALUE" for a in a2)

    a3 = detect_unit_anomalies(
        filename="sample_5.pdf",
        document_code="FB-POL-PL-2026-V4",
        section_number="23",
        page_number=9,
        text="According to FinBase Personal Loan Policy Section 4.2, the foreclosure charge is 3%.",
    )
    assert any(a["code"] == "WRONG_INTERNAL_CROSS_REF" for a in a3)


def test_template_fingerprint_and_duplicate_clustering():
    t1 = "Q001: What is the daily limit? (Payment incident case 1) Under Section 1, ₹1,00,000. [Clause PAY-SOP-001]."
    t2 = "Q011: What is the daily limit? (Payment incident case 11) Under Section 1, ₹1,00,000. [Clause PAY-SOP-011]."
    assert template_fingerprint(t1) == template_fingerprint(t2)

    units = [
        {
            "unit_id": "s2-U001",
            "source_filename": "sample_2.pdf",
            "section_number": "23",
            "section_title": "FAQ (Q001)",
            "page_number": 9,
            "content_role": "faq_canonical",
            "cleaned_text": t1,
        },
        {
            "unit_id": "s2-U011",
            "source_filename": "sample_2.pdf",
            "section_number": "23",
            "section_title": "FAQ (Q011)",
            "page_number": 10,
            "content_role": "faq_canonical",
            "cleaned_text": t2,
        },
    ]
    deduped, clusters = cluster_duplicates(units)
    assert len(clusters) == 1
    assert clusters[0]["total_occurrences"] == 2
    assert deduped[0]["is_canonical"] is True
    assert deduped[1]["is_canonical"] is False
    assert deduped[1]["content_role"] == "faq_duplicate"


def test_table_markdown_and_linearization():
    tbl = ParsedTable(
        headers=["Slab", "Min", "Max"],
        rows=[["PL-MICRO", "₹50,000", "₹1,50,000"]],
        page_start=2,
        page_end=2,
        section_number="3",
        section_title="Loan Slabs",
    )
    md = tbl.to_markdown()
    lin = tbl.to_linearized_rows()
    assert "| Slab | Min | Max |" in md
    assert "Slab: PL-MICRO; Min: ₹50,000; Max: ₹1,50,000." in lin


def test_structure_chunker_excludes_toc_and_duplicates():
    units = [
        {
            "unit_id": "u0",
            "source_filename": "sample_1.pdf",
            "document_title": "Test",
            "document_code": "FB-T",
            "document_category": "FD",
            "section_number": "TOC",
            "section_title": "Table of Contents",
            "page_number": 1,
            "content_role": "toc",
            "is_canonical": False,
            "cleaned_text": "ToC",
        },
        {
            "unit_id": "u1",
            "source_filename": "sample_1.pdf",
            "document_title": "Test",
            "document_code": "FB-T",
            "document_category": "FD",
            "section_number": "1",
            "section_title": "Rates",
            "page_number": 1,
            "content_role": "core_policy",
            "is_canonical": True,
            "duplicate_group_id": "DUP-1",
            "duplicate_count": 2,
            "cleaned_text": "FD rate is 7.50% p.a. for 1 to 2 years.",
            "anomalies": [],
        },
        {
            "unit_id": "u2",
            "source_filename": "sample_1.pdf",
            "document_title": "Test",
            "document_code": "FB-T",
            "document_category": "FD",
            "section_number": "1",
            "section_title": "Rates Copy",
            "page_number": 2,
            "content_role": "faq_duplicate",
            "is_canonical": False,
            "duplicate_group_id": "DUP-1",
            "duplicate_count": 2,
            "cleaned_text": "FD rate is 7.50% p.a.",
            "anomalies": [],
        },
    ]
    chunks = chunk_units(units, include_duplicates=False)
    assert len(chunks) == 1
    assert chunks[0]["section_number"] == "1"
    assert chunks[0]["duplicate_count"] == 2

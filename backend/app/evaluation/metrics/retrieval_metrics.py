"""Deterministic retrieval, groundedness, citation, and abstention metrics."""

from __future__ import annotations

import re
from typing import Any


def _match_expected_source(hit: dict[str, Any], expected: dict[str, Any]) -> bool:
    """Check whether a retrieved chunk matches an expected doc + section (prefix/exact)."""
    exp_doc = str(expected.get("source_filename", "")).lower()
    if exp_doc and str(hit.get("source_filename", "")).lower() != exp_doc:
        return False
    exp_sections = expected.get("section_numbers") or []
    if not exp_sections:
        return True
    hit_sec = str(hit.get("section_number", "")).strip()
    return any(hit_sec == str(s).strip() or hit_sec.startswith(f"{s}.") for s in exp_sections)


def retrieval_metrics_for_case(
    hits: list[dict[str, Any]],
    expected_sources: list[dict[str, Any]],
    k_values: tuple[int, ...] = (3, 5),
) -> dict[str, float]:
    """Compute Recall@K, Precision@K, and MRR over unique expected doc/section targets."""
    if not expected_sources:
        return {}

    metrics: dict[str, float] = {}
    first_rank: int | None = None
    for rank, hit in enumerate(hits, start=1):
        if any(_match_expected_source(hit, exp) for exp in expected_sources):
            first_rank = rank
            break
    metrics["mrr"] = round(1.0 / first_rank, 4) if first_rank is not None else 0.0

    for k in k_values:
        top = hits[:k]
        matched_targets = sum(
            1
            for exp in expected_sources
            if any(_match_expected_source(hit, exp) for hit in top)
        )
        relevant_in_top = sum(
            1
            for hit in top
            if any(_match_expected_source(hit, exp) for exp in expected_sources)
        )
        metrics[f"recall_at_{k}"] = round(matched_targets / len(expected_sources), 4)
        denom = max(1, min(k, len(top))) if top else k
        metrics[f"precision_at_{k}"] = round(relevant_in_top / denom, 4)

    return metrics


def _normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def key_fact_coverage(answer: str, required_facts: list[str]) -> float:
    """Measure deterministic presence of verified ground-truth facts/numbers in the answer."""
    if not required_facts:
        return 1.0
    norm_ans = _normalize_text(answer)
    hits = 0
    for fact in required_facts:
        norm_fact = _normalize_text(fact)
        # Support "A|B" synonym alternatives
        alts = [a.strip() for a in norm_fact.split("|") if a.strip()]
        if any(a in norm_ans for a in alts):
            hits += 1
    return round(hits / len(required_facts), 4)


def groundedness_lexical_score(answer: str, citations: list[dict[str, Any]]) -> float:
    """Estimate fraction of numeric/policy tokens in the answer directly backed by cited text."""
    if not citations:
        return 0.0
    source_blob = _normalize_text(" ".join(c.get("excerpt", "") for c in citations))
    # Extract concrete numeric claims (amounts, percentages, counts, timelines like T+2)
    claims = re.findall(r"(?:₹\s*[\d,]+(?:\.\d+)?|\d+(?:\.\d+)?%|T\+\d+)", answer, re.IGNORECASE)
    if not claims:
        # Check non-stopword content overlap when answer has no numeric tokens
        ans_words = {w for w in re.findall(r"[a-z]{4,}", answer.lower())}
        src_words = {w for w in re.findall(r"[a-z]{4,}", source_blob)}
        if not ans_words:
            return 1.0
        return round(min(1.0, len(ans_words & src_words) / max(1, len(ans_words))), 4)

    supported = 0
    norm_blob_nospace = source_blob.replace(" ", "")
    for claim in claims:
        token = claim.lower().replace(" ", "")
        if token in norm_blob_nospace or token.lstrip("₹") in norm_blob_nospace:
            supported += 1
    return round(supported / len(claims), 4)


def citation_accuracy_score(
    citations: list[dict[str, Any]], expected_sources: list[dict[str, Any]]
) -> float:
    """Verify whether cited sources include the expected official document/section."""
    if not expected_sources:
        return 1.0 if not citations else 0.5
    if not citations:
        return 0.0
    matched = sum(
        1
        for exp in expected_sources
        if any(_match_expected_source(cit, exp) for cit in citations)
    )
    return round(matched / len(expected_sources), 4)


def abstention_accuracy(
    *,
    expected_abstain: bool,
    actual_abstained: bool,
    expected_ambiguity: bool,
    actual_ambiguity: bool,
    answer: str,
) -> float:
    """Check whether out-of-KB queries abstain and ambiguous/malformed queries warn properly."""
    if expected_abstain:
        return 1.0 if actual_abstained else 0.0
    if expected_ambiguity:
        warned = actual_ambiguity or any(
            k in answer.lower()
            for k in ("ambiguous", "malformed", "conflict", "discrepanc", "inconsisten", "confirm with", "not specified")
        )
        return 1.0 if warned else 0.0
    return 1.0 if not actual_abstained else 0.0

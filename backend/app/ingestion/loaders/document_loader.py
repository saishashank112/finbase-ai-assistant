"""Document discovery and validation loaders (PDF & DOCX)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from app.utils.tokens import sha256_file

SUPPORTED_EXTENSIONS = {".pdf", ".docx"}

CATEGORY_BY_FILENAME: dict[str, str] = {
    "sample_1.pdf": "Fixed Deposits & Wealth",
    "sample_2.pdf": "Payments & UPI",
    "sample_3.pdf": "Credit Cards",
    "sample_4.pdf": "Savings & Banking",
    "sample_5.pdf": "Personal Loans",
    "sample_6.pdf": "KYC & Security",
}


@dataclass(frozen=True)
class DiscoveredDocument:
    path: Path
    filename: str
    extension: str
    size_bytes: int
    sha256: str
    document_category: str


def infer_category(filename: str, title: str = "") -> str:
    lower = filename.lower()
    if lower in CATEGORY_BY_FILENAME:
        return CATEGORY_BY_FILENAME[lower]
    hay = f"{lower} {title.lower()}"
    if any(k in hay for k in ("deposit", "wealth", "mutual", "gold")):
        return "Fixed Deposits & Wealth"
    if any(k in hay for k in ("upi", "payment", "refund", "settlement")):
        return "Payments & UPI"
    if "credit card" in hay or "cardholder" in hay:
        return "Credit Cards"
    if "savings" in hay or "banking" in hay:
        return "Savings & Banking"
    if "loan" in hay:
        return "Personal Loans"
    if any(k in hay for k in ("kyc", "compliance", "security")):
        return "KYC & Security"
    return "General Banking"


def discover_documents(documents_dir: Path) -> list[DiscoveredDocument]:
    """Discover and validate supported source documents without modifying originals."""
    if not documents_dir.exists():
        raise FileNotFoundError(f"Documents directory does not exist: {documents_dir}")

    discovered: list[DiscoveredDocument] = []
    for entry in sorted(documents_dir.iterdir()):
        if not entry.is_file():
            continue
        ext = entry.suffix.lower()
        if ext not in SUPPORTED_EXTENSIONS:
            continue
        size = entry.stat().st_size
        if size == 0:
            raise ValueError(f"Empty document detected: {entry.name}")
        discovered.append(
            DiscoveredDocument(
                path=entry,
                filename=entry.name,
                extension=ext,
                size_bytes=size,
                sha256=sha256_file(entry),
                document_category=infer_category(entry.name),
            )
        )
    return discovered

"""Canada Health Canada & CFIA recalls and safety alerts parser."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Iterable

from ..http import HttpClient
from ..models import RecallNotice, SourceError
from ..sanitize import clean_text, parse_iso_datetime, redact_contacts

SOURCE_ID = "canada_recalls"
OPEN_DATA_URLS = {
    "en": "https://recalls-rappels.canada.ca/sites/default/files/opendata-donneesouvertes/HCRSAMOpenData.json",
    "fr": "https://recalls-rappels.canada.ca/sites/default/files/opendata-donneesouvertes/SCRSAMDonneesOuvertes.json",
}
DEFAULT_ORGANIZATIONS = ("CFIA", "Consumer product safety")
LICENSE_NAME = "Open Government Licence – Canada v2.0"
_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


def fetch_canada_recalls(
    limit: int = 20,
    *,
    language: str = "en",
    organizations: Iterable[str] | None = DEFAULT_ORGANIZATIONS,
    active_only: bool = False,
    client: HttpClient | None = None,
) -> list[RecallNotice]:
    """Fetch Health Canada / CFIA recalls (defaulting to food and consumer products)."""
    if limit <= 0:
        return []

    lang = language.lower()
    if lang not in OPEN_DATA_URLS:
        raise ValueError(f"Unsupported language {language!r}; expected 'en' or 'fr'.")

    http = client or HttpClient(timeout=30.0)
    payload = http.get_json(SOURCE_ID, OPEN_DATA_URLS[lang])
    if not isinstance(payload, list):
        raise SourceError(SOURCE_ID, "Expected JSON array from Health Canada Open Data")

    org_filter = {o.strip().lower() for o in organizations} if organizations is not None else None

    parsed: list[RecallNotice] = []
    for row in payload:
        if not isinstance(row, dict):
            continue
        org = clean_text(row.get("Organization"))
        if org_filter is not None and org.lower() not in org_filter:
            continue
        archived = clean_text(str(_pick(row, "Archived", "Archivé") or ""))
        if active_only and archived == "1":
            continue
        parsed.append(_parse_row(row, language=lang))

    parsed.sort(key=lambda item: item.published_at or _EPOCH, reverse=True)
    return parsed[:limit]


def _pick(row: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        if key in row and row[key] not in (None, ""):
            return row[key]
    return ""


def _parse_row(row: dict[str, Any], *, language: str) -> RecallNotice:
    notice_id = clean_text(str(_pick(row, "NID")))
    title = clean_text(str(_pick(row, "Title", "Titre")))
    url = clean_text(str(_pick(row, "URL"))) or "https://recalls-rappels.canada.ca/"
    product = clean_text(str(_pick(row, "Product", "Produit")))
    category = clean_text(str(_pick(row, "Category", "Catégorie")))
    issue = clean_text(str(_pick(row, "Issue", "Problème")))
    remedy = redact_contacts(
        clean_text(str(_pick(row, "What you should do", "Ce que vous devriez faire")))
    )
    risk_level = clean_text(str(_pick(row, "Recall class", "Classe de rappel")))
    published = parse_iso_datetime(str(_pick(row, "Last updated", "Dernière mise à jour")))

    hazards = (issue,) if issue else ()

    return RecallNotice(
        source=SOURCE_ID,
        notice_id=notice_id,
        country="CA",
        title=title or product or notice_id,
        published_at=published,
        url=url,
        product=product,
        category=category,
        hazards=hazards,
        risk_level=risk_level,
        identifiers=(notice_id,) if notice_id else (),
        summary=issue,
        remedy=remedy,
        language=language,
        license_name=LICENSE_NAME,
        raw=row,
    )

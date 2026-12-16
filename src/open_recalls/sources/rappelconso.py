"""France RappelConso V2 (DGCCRF / DGAL) product & food recall parser."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlencode

from ..http import HttpClient
from ..models import RecallNotice, SourceError
from ..sanitize import clean_text, parse_iso_datetime, redact_contacts

SOURCE_ID = "rappelconso"
DATASET_RECORDS_URL = (
    "https://data.economie.gouv.fr/api/explore/v2.1/catalog/datasets/"
    "rappelconso-v2-gtin-espaces/records"
)
LICENSE_NAME = "Licence Ouverte v2.0 (Etalab)"
_MAX_PAGE_LIMIT = 100
_MAX_OFFSET = 10000


def fetch_rappelconso(
    limit: int = 20,
    *,
    include_eu_safety_gate: bool = False,
    client: HttpClient | None = None,
) -> list[RecallNotice]:
    """Fetch recent French RappelConso V2 recalls."""
    if limit <= 0:
        return []

    http = client or HttpClient()
    notices: list[RecallNotice] = []
    offset = 0

    while len(notices) < limit and offset < _MAX_OFFSET:
        batch_size = min(_MAX_PAGE_LIMIT, max(limit - len(notices), 20))
        query = urlencode(
            {
                "limit": batch_size,
                "offset": offset,
                "order_by": "date_publication DESC",
            }
        )
        payload = http.get_json(SOURCE_ID, f"{DATASET_RECORDS_URL}?{query}")
        if not isinstance(payload, dict):
            raise SourceError(SOURCE_ID, "Expected JSON object from RappelConso API")

        results = payload.get("results") or []
        if not isinstance(results, list):
            raise SourceError(SOURCE_ID, "Invalid 'results' list in RappelConso response")
        if not results:
            break

        for row in results:
            if not isinstance(row, dict):
                continue
            if not include_eu_safety_gate and _is_eu_safety_gate_mirror(row):
                continue
            notices.append(_parse_row(row))
            if len(notices) >= limit:
                break

        if len(results) < batch_size:
            break
        offset += len(results)

    return notices


def _is_eu_safety_gate_mirror(row: dict[str, Any]) -> bool:
    link = str(row.get("lien_vers_la_fiche_rappel") or "")
    if "/rapex" in link.lower():
        return True
    if row.get("numero_version") == 0:
        return True
    return False


def _split_multi(value: Any) -> tuple[str, ...]:
    if not value:
        return ()
    parts = [clean_text(part) for part in str(value).split("|")]
    return tuple(p for p in parts if p)


def _parse_identifiers(value: Any) -> tuple[str, ...]:
    """Parse RappelConso '$'-separated GTIN / batch entries."""
    if not value:
        return ()
    tokens: list[str] = []
    entries = value if isinstance(value, list) else str(value).split("|")
    for entry in entries:
        parts = [clean_text(p) for p in str(entry).split("$") if clean_text(p)]
        if parts:
            tokens.append(" / ".join(parts[:2]))
    return tuple(dict.fromkeys(tokens))


def _parse_row(row: dict[str, Any]) -> RecallNotice:
    notice_id = clean_text(str(row.get("numero_fiche") or row.get("id") or ""))
    brand = clean_text(row.get("marque_produit"))
    model = clean_text(row.get("modeles_ou_references"))
    title = clean_text(row.get("libelle")) or " ".join(p for p in (brand, model) if p) or notice_id

    category_parts = [
        clean_text(row.get("categorie_produit")),
        clean_text(row.get("sous_categorie_produit")),
    ]
    category = " / ".join(p for p in category_parts if p)

    hazards = _split_multi(row.get("risques_encourus"))
    summary_parts = [
        clean_text(row.get("motif_rappel")),
        clean_text(row.get("description_complementaire_risque")),
    ]
    summary = redact_contacts("\n".join(p for p in summary_parts if p))

    remedy_parts = [
        clean_text(row.get("conduites_a_tenir_par_le_consommateur")),
        clean_text(row.get("modalites_de_compensation")),
    ]
    remedy = redact_contacts("\n".join(p for p in remedy_parts if p))

    url = clean_text(row.get("lien_vers_la_fiche_rappel")) or "https://rappel.conso.gouv.fr/"

    return RecallNotice(
        source=SOURCE_ID,
        notice_id=notice_id,
        country="FR",
        title=title,
        published_at=parse_iso_datetime(row.get("date_publication"), assume_tz="Europe/Paris"),
        url=url,
        product=model or title,
        brand=brand,
        category=category,
        hazards=hazards,
        identifiers=_parse_identifiers(row.get("identification_produits")),
        summary=summary,
        remedy=remedy,
        language="fr",
        license_name=LICENSE_NAME,
        raw=row,
    )

"""EU Safety Gate (RAPEX) non-food product recall parser."""

from __future__ import annotations

from typing import Any

from ..http import HttpClient
from ..models import RecallNotice, SourceError
from ..sanitize import clean_text, parse_iso_datetime

SOURCE_ID = "eu_safety_gate"
MOST_RECENT_URL = "https://ec.europa.eu/safety-gate-alerts/public/api/notification/mostRecent/?"
ALERT_DETAIL_URL = (
    "https://ec.europa.eu/safety-gate-alerts/screen/webReport/alertDetail/{alert_id}?lang={lang}"
)
LICENSE_NAME = "CC BY 4.0 / CC0 1.0 (European Commission Safety Gate)"


def fetch_eu_safety_gate(
    limit: int = 20,
    *,
    language: str = "en",
    client: HttpClient | None = None,
) -> list[RecallNotice]:
    """Fetch recent EU Safety Gate alerts (non-food dangerous products)."""
    if limit <= 0:
        return []

    http = client or HttpClient()
    notices: list[RecallNotice] = []
    page = 0

    while len(notices) < limit:
        payload = http.post_json(
            SOURCE_ID,
            MOST_RECENT_URL,
            {"language": language, "page": str(page)},
        )
        if not isinstance(payload, dict):
            raise SourceError(SOURCE_ID, "Expected JSON object from Safety Gate API")

        items = payload.get("content") or []
        if not isinstance(items, list):
            raise SourceError(SOURCE_ID, "Invalid 'content' list in Safety Gate response")
        if not items:
            break

        for item in items:
            if not isinstance(item, dict):
                continue
            notices.append(_parse_item(item, language=language))
            if len(notices) >= limit:
                break

        if payload.get("last") is True:
            break
        page += 1

    return notices


def _parse_item(item: dict[str, Any], *, language: str) -> RecallNotice:
    alert_id = item.get("id")
    reference = clean_text(str(item.get("reference") or alert_id or ""))
    product_obj = item.get("product") or {}
    if not isinstance(product_obj, dict):
        product_obj = {}

    product_generic = clean_text(product_obj.get("name"))
    product_specific = clean_text(product_obj.get("nameSpecific"))
    product_name = product_specific or product_generic

    brands_raw = product_obj.get("brands") or []
    brands: list[str] = []
    if isinstance(brands_raw, list):
        for entry in brands_raw:
            if isinstance(entry, dict):
                b = clean_text(entry.get("brandName") or entry.get("name"))
            else:
                b = clean_text(str(entry))
            if b:
                brands.append(b)

    risk_obj = item.get("risk") or {}
    hazards: list[str] = []
    if isinstance(risk_obj, dict):
        for rt in risk_obj.get("riskType") or []:
            if isinstance(rt, dict):
                label = clean_text(rt.get("name") or rt.get("key"))
                if label:
                    hazards.append(label)

    title_parts = [p for p in (", ".join(brands), product_name, reference) if p]
    title = " — ".join(title_parts) if title_parts else reference

    url = (
        ALERT_DETAIL_URL.format(alert_id=alert_id, lang=language)
        if alert_id is not None
        else "https://ec.europa.eu/safety-gate-alerts/"
    )

    return RecallNotice(
        source=SOURCE_ID,
        notice_id=reference,
        country="EU",
        title=title,
        published_at=parse_iso_datetime(item.get("publicationDate")),
        url=url,
        product=product_name,
        brand=", ".join(brands),
        category=product_generic,
        hazards=tuple(hazards),
        risk_level="serious" if hazards else "",
        identifiers=(reference,) if reference else (),
        summary=clean_text(item.get("corrigendum")),
        language=language,
        license_name=LICENSE_NAME,
        raw=item,
    )

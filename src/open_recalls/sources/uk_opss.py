"""UK Office for Product Safety and Standards (OPSS / GOV.UK) recall parser."""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlencode

from ..http import HttpClient
from ..models import RecallNotice, SourceError
from ..sanitize import clean_text, parse_iso_datetime, redact_contacts

SOURCE_ID = "uk_opss"
SEARCH_URL = "https://www.gov.uk/api/search.json"
GOVUK_BASE = "https://www.gov.uk"
LICENSE_NAME = "Open Government Licence v3.0 (Crown copyright)"
_PSD_RE = re.compile(r"\b(\d{4}-\d{4})\b")
_FIELDS = (
    "title",
    "link",
    "description",
    "public_timestamp",
    "product_alert_type",
    "product_risk_level",
    "product_category",
    "product_measure_type",
    "product_recall_alert_date",
)


def fetch_uk_opss(
    limit: int = 20,
    *,
    alert_type: str | None = None,
    risk_level: str | None = None,
    client: HttpClient | None = None,
) -> list[RecallNotice]:
    """Fetch recent UK OPSS product safety alerts, reports, and recalls."""
    if limit <= 0:
        return []

    http = client or HttpClient()
    notices: list[RecallNotice] = []
    start = 0

    while len(notices) < limit:
        count = min(1000, limit - len(notices))
        params: list[tuple[str, str]] = [
            ("filter_format", "product_safety_alert_report_recall"),
            ("order", "-public_timestamp"),
            ("start", str(start)),
            ("count", str(count)),
        ]
        if alert_type:
            params.append(("filter_product_alert_type", alert_type))
        if risk_level:
            params.append(("filter_product_risk_level", risk_level))
        for field_name in _FIELDS:
            params.append(("fields", field_name))

        url = f"{SEARCH_URL}?{urlencode(params)}"
        payload = http.get_json(SOURCE_ID, url)
        if not isinstance(payload, dict):
            raise SourceError(SOURCE_ID, "Expected JSON object from GOV.UK Search API")

        results = payload.get("results") or []
        if not isinstance(results, list):
            raise SourceError(SOURCE_ID, "Invalid 'results' list in GOV.UK response")
        if not results:
            break

        for row in results:
            if not isinstance(row, dict):
                continue
            notices.append(_parse_row(row))
            if len(notices) >= limit:
                break

        if len(results) < count:
            break
        start += len(results)

    return notices


def _parse_row(row: dict[str, Any]) -> RecallNotice:
    title = clean_text(row.get("title"))
    link = clean_text(row.get("link"))
    url = f"{GOVUK_BASE}{link}" if link.startswith("/") else (link or GOVUK_BASE)

    match = _PSD_RE.search(title) or _PSD_RE.search(link)
    notice_id = match.group(1) if match else link.rsplit("/", 1)[-1]

    category = clean_text(row.get("product_category")).replace("-", " ")
    risk_level = clean_text(row.get("product_risk_level"))
    if risk_level == "not-provided":
        risk_level = ""

    measures_raw = row.get("product_measure_type") or []
    measures = (
        ", ".join(m.replace("-", " ") for m in measures_raw if isinstance(m, str))
        if isinstance(measures_raw, list)
        else clean_text(str(measures_raw))
    )

    published = parse_iso_datetime(
        row.get("public_timestamp") or row.get("product_recall_alert_date")
    )

    return RecallNotice(
        source=SOURCE_ID,
        notice_id=notice_id,
        country="GB",
        title=title,
        published_at=published,
        url=url,
        product=title,
        category=category,
        risk_level=risk_level,
        identifiers=(notice_id,) if notice_id else (),
        summary=redact_contacts(clean_text(row.get("description"))),
        remedy=clean_text(measures),
        language="en",
        license_name=LICENSE_NAME,
        raw=row,
    )

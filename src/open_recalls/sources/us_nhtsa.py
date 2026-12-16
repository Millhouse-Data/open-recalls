"""US NHTSA vehicle safety recalls parser (Socrata open data & Vehicle Recalls API)."""

from __future__ import annotations

from typing import Any
from urllib.parse import urlencode

from ..http import HttpClient
from ..models import RecallNotice, SourceError
from ..sanitize import clean_text, parse_dmy_date, parse_iso_datetime

SOURCE_ID = "us_nhtsa"
SOCRATA_URL = "https://data.transportation.gov/resource/6axg-epim.json"
API_BY_VEHICLE_URL = "https://api.nhtsa.gov/recalls/recallsByVehicle"
API_BY_CAMPAIGN_URL = "https://api.nhtsa.gov/recalls/campaignNumber"
CAMPAIGN_PAGE_URL = "https://www.nhtsa.gov/recalls?nhtsaId={campaign}"
LICENSE_NAME = "Public Domain (U.S. Government Works / NHTSA)"


def fetch_us_nhtsa(
    limit: int = 20,
    *,
    client: HttpClient | None = None,
) -> list[RecallNotice]:
    """Fetch recent US NHTSA recall campaigns from data.transportation.gov."""
    if limit <= 0:
        return []

    http = client or HttpClient()
    query = urlencode({"$limit": limit, "$order": "report_received_date DESC"})
    payload = http.get_json(SOURCE_ID, f"{SOCRATA_URL}?{query}")
    if not isinstance(payload, list):
        raise SourceError(SOURCE_ID, "Expected JSON array from NHTSA Socrata endpoint")

    return [_parse_socrata_row(row) for row in payload if isinstance(row, dict)]


def fetch_us_nhtsa_vehicle(
    make: str,
    model: str,
    model_year: int,
    *,
    client: HttpClient | None = None,
) -> list[RecallNotice]:
    """Fetch US NHTSA recalls for a specific vehicle make, model, and model year."""
    http = client or HttpClient()
    query = urlencode({"make": make, "model": model, "modelYear": model_year})
    payload = http.get_json(SOURCE_ID, f"{API_BY_VEHICLE_URL}?{query}")
    return _parse_api_response(payload)


def fetch_us_nhtsa_campaign(
    campaign_number: str,
    *,
    client: HttpClient | None = None,
) -> list[RecallNotice]:
    """Fetch US NHTSA recall details for a specific campaign number (e.g. '20V314000')."""
    http = client or HttpClient()
    query = urlencode({"campaignNumber": campaign_number.strip().upper()})
    payload = http.get_json(SOURCE_ID, f"{API_BY_CAMPAIGN_URL}?{query}")
    return _parse_api_response(payload)


def _parse_api_response(payload: Any) -> list[RecallNotice]:
    if not isinstance(payload, dict):
        raise SourceError(SOURCE_ID, "Expected JSON object from NHTSA API")
    results = payload.get("results") or []
    if not isinstance(results, list):
        raise SourceError(SOURCE_ID, "Invalid 'results' list in NHTSA API response")
    return [_parse_api_row(row) for row in results if isinstance(row, dict)]


def _parse_int(value: Any) -> int | None:
    if value in (None, ""):
        return None
    try:
        return int(float(str(value).replace(",", "").strip()))
    except ValueError:
        return None


def _extract_url(value: Any, campaign: str) -> str:
    if isinstance(value, dict) and value.get("url"):
        return clean_text(str(value["url"]))
    if isinstance(value, str) and value.startswith(("http://", "https://")):
        return clean_text(value)
    return CAMPAIGN_PAGE_URL.format(campaign=campaign) if campaign else "https://www.nhtsa.gov/recalls"


def _parse_socrata_row(row: dict[str, Any]) -> RecallNotice:
    campaign = clean_text(str(row.get("nhtsa_id") or ""))
    subject = clean_text(row.get("subject"))
    manufacturer = clean_text(row.get("manufacturer"))
    component = clean_text(row.get("component"))
    defect = clean_text(row.get("recall_description") or row.get("defect_summary"))
    consequence = clean_text(row.get("consequence_summary"))
    remedy = clean_text(row.get("corrective_action"))

    hazards: list[str] = []
    if component:
        hazards.append(component)
    if str(row.get("do_not_drive_advisory", "")).lower() in ("true", "yes", "1"):
        hazards.append("DO NOT DRIVE")
    if str(row.get("park_outside_advisory", "")).lower() in ("true", "yes", "1"):
        hazards.append("PARK OUTSIDE")

    summary = "\n".join(p for p in (defect, consequence) if p)

    return RecallNotice(
        source=SOURCE_ID,
        notice_id=campaign,
        country="US",
        title=subject or f"{manufacturer} — {campaign}".strip(" —"),
        published_at=parse_iso_datetime(row.get("report_received_date")),
        url=_extract_url(row.get("recall_link"), campaign),
        product=component,
        brand=manufacturer,
        category="Vehicles & Equipment",
        hazards=tuple(hazards),
        risk_level="urgent" if ("DO NOT DRIVE" in hazards or "PARK OUTSIDE" in hazards) else "",
        identifiers=(campaign,) if campaign else (),
        summary=summary,
        remedy=remedy,
        affected_units=_parse_int(row.get("potentially_affected")),
        language="en",
        license_name=LICENSE_NAME,
        raw=row,
    )


def _parse_api_row(row: dict[str, Any]) -> RecallNotice:
    campaign = clean_text(str(row.get("NHTSACampaignNumber") or ""))
    make = clean_text(row.get("Make"))
    model = clean_text(row.get("Model"))
    year = clean_text(str(row.get("ModelYear") or ""))
    component = clean_text(row.get("Component"))
    manufacturer = clean_text(row.get("Manufacturer"))

    vehicle_label = " ".join(p for p in (year, make, model) if p)
    title = f"{vehicle_label}: {component}".strip(": ") if vehicle_label else (component or campaign)

    hazards: list[str] = []
    if component:
        hazards.append(component)
    if row.get("parkIt") is True:
        hazards.append("DO NOT DRIVE")
    if row.get("parkOutSide") is True:
        hazards.append("PARK OUTSIDE")

    summary = "\n".join(
        p for p in (clean_text(row.get("Summary")), clean_text(row.get("Consequence"))) if p
    )

    return RecallNotice(
        source=SOURCE_ID,
        notice_id=campaign,
        country="US",
        title=title,
        published_at=parse_dmy_date(row.get("ReportReceivedDate")),
        url=CAMPAIGN_PAGE_URL.format(campaign=campaign) if campaign else "https://www.nhtsa.gov/recalls",
        product=vehicle_label or component,
        brand=make or manufacturer,
        category="Vehicles & Equipment",
        hazards=tuple(hazards),
        risk_level="urgent" if (row.get("parkIt") is True or row.get("parkOutSide") is True) else "",
        identifiers=(campaign,) if campaign else (),
        summary=summary,
        remedy=clean_text(row.get("Remedy")),
        affected_units=_parse_int(row.get("PotentialNumberofUnitsAffected")),
        language="en",
        license_name=LICENSE_NAME,
        raw=row,
    )

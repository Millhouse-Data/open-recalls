"""Official government recall source registry and individual fetchers."""

from __future__ import annotations

from ..models import SourceInfo
from .canada_recalls import fetch_canada_recalls
from .eu_safety_gate import fetch_eu_safety_gate
from .rappelconso import fetch_rappelconso
from .uk_opss import fetch_uk_opss
from .us_nhtsa import fetch_us_nhtsa, fetch_us_nhtsa_campaign, fetch_us_nhtsa_vehicle

SOURCES: dict[str, SourceInfo] = {
    "eu_safety_gate": SourceInfo(
        id="eu_safety_gate",
        name="EU Safety Gate (RAPEX)",
        country="EU",
        language="en",
        license_name="CC BY 4.0 / CC0 1.0",
        license_url="https://ec.europa.eu/info/legal-notice_en",
        portal_url="https://ec.europa.eu/safety-gate-alerts/",
        tracker_url="https://millhousedata.com/recalls-safety/",
        description="European Commission rapid alert system for dangerous non-food products.",
    ),
    "rappelconso": SourceInfo(
        id="rappelconso",
        name="RappelConso (France)",
        country="FR",
        language="fr",
        license_name="Licence Ouverte v2.0 (Etalab)",
        license_url="https://www.etalab.gouv.fr/wp-content/uploads/2017/04/ETALAB-Licence-Ouverte-v2.0.pdf",
        portal_url="https://rappel.conso.gouv.fr/",
        tracker_url="https://millhousedata.com/rappels/",
        description="French DGCCRF/DGAL official product and food recall open dataset (V2).",
    ),
    "uk_opss": SourceInfo(
        id="uk_opss",
        name="UK OPSS (GOV.UK)",
        country="GB",
        language="en",
        license_name="Open Government Licence v3.0",
        license_url="https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/",
        portal_url="https://www.gov.uk/product-safety-alerts-reports-recalls",
        tracker_url="https://millhousedata.com/uk-product-recalls/",
        description="UK Office for Product Safety and Standards product safety alerts, reports, and recalls.",
    ),
    "canada_recalls": SourceInfo(
        id="canada_recalls",
        name="Health Canada & CFIA",
        country="CA",
        language="en",
        license_name="Open Government Licence – Canada v2.0",
        license_url="https://open.canada.ca/en/open-government-licence-canada",
        portal_url="https://recalls-rappels.canada.ca/",
        tracker_url="https://millhousedata.com/canada-recalls/",
        description="Canadian Food Inspection Agency (food) and Health Canada (consumer product) recalls.",
    ),
    "us_nhtsa": SourceInfo(
        id="us_nhtsa",
        name="US NHTSA Vehicle Recalls",
        country="US",
        language="en",
        license_name="Public Domain (U.S. Government Works)",
        license_url="https://www.usa.gov/government-copyright",
        portal_url="https://www.nhtsa.gov/recalls",
        tracker_url="https://millhousedata.com/recalls/",
        description="U.S. National Highway Traffic Safety Administration vehicle and equipment recalls.",
    ),
}

__all__ = [
    "SOURCES",
    "fetch_canada_recalls",
    "fetch_eu_safety_gate",
    "fetch_rappelconso",
    "fetch_uk_opss",
    "fetch_us_nhtsa",
    "fetch_us_nhtsa_campaign",
    "fetch_us_nhtsa_vehicle",
]

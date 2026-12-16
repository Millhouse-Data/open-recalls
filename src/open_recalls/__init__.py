"""Unified zero-dependency Python parser for official government recall feeds."""

from __future__ import annotations

from .client import fetch_latest
from .http import HttpClient
from .models import FetchResult, RecallNotice, SourceError, SourceInfo
from .sources import (
    SOURCES,
    fetch_canada_recalls,
    fetch_eu_safety_gate,
    fetch_rappelconso,
    fetch_uk_opss,
    fetch_us_nhtsa,
    fetch_us_nhtsa_campaign,
    fetch_us_nhtsa_vehicle,
)

__version__ = "0.1.0"

__all__ = [
    "SOURCES",
    "FetchResult",
    "HttpClient",
    "RecallNotice",
    "SourceError",
    "SourceInfo",
    "__version__",
    "fetch_canada_recalls",
    "fetch_eu_safety_gate",
    "fetch_latest",
    "fetch_rappelconso",
    "fetch_uk_opss",
    "fetch_us_nhtsa",
    "fetch_us_nhtsa_campaign",
    "fetch_us_nhtsa_vehicle",
]

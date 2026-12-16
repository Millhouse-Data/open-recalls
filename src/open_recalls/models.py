"""Data models and exceptions for open-recalls."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any


class SourceError(RuntimeError):
    """Raised when an upstream government recall feed fails or returns invalid data."""

    def __init__(self, source: str, message: str, *, status_code: int | None = None) -> None:
        self.source = source
        self.status_code = status_code
        super().__init__(f"[{source}] {message}")


@dataclass(frozen=True, slots=True)
class SourceInfo:
    """Metadata describing a supported government recall feed."""

    id: str
    name: str
    country: str
    language: str
    license_name: str
    license_url: str
    portal_url: str
    tracker_url: str
    description: str


@dataclass(frozen=True, slots=True)
class RecallNotice:
    """Normalized recall or product safety notice across official open-data feeds."""

    source: str
    notice_id: str
    country: str
    title: str
    published_at: datetime | None
    url: str
    product: str = ""
    brand: str = ""
    category: str = ""
    hazards: tuple[str, ...] = ()
    risk_level: str = ""
    identifiers: tuple[str, ...] = ()
    summary: str = ""
    remedy: str = ""
    affected_units: int | None = None
    language: str = "en"
    license_name: str = ""
    raw: dict[str, Any] = field(default_factory=dict, repr=False, compare=False)

    def to_dict(self, *, include_raw: bool = False) -> dict[str, Any]:
        """Serialize the notice to a JSON-friendly dictionary."""
        data = asdict(self)
        if self.published_at is not None:
            data["published_at"] = self.published_at.isoformat()
        data["hazards"] = list(self.hazards)
        data["identifiers"] = list(self.identifiers)
        if not include_raw:
            data.pop("raw", None)
        return data


@dataclass(frozen=True, slots=True)
class FetchResult:
    """Aggregated result from querying one or more recall sources."""

    notices: tuple[RecallNotice, ...]
    errors: dict[str, str] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        """Return True when all requested sources succeeded without errors."""
        return not self.errors

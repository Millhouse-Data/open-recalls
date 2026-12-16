"""High-level multi-source aggregator for open-recalls."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Callable, Iterable

from .http import HttpClient
from .models import FetchResult, RecallNotice, SourceError
from .sources import (
    SOURCES,
    fetch_canada_recalls,
    fetch_eu_safety_gate,
    fetch_rappelconso,
    fetch_uk_opss,
    fetch_us_nhtsa,
)

_FETCHERS: dict[str, Callable[..., list[RecallNotice]]] = {
    "eu_safety_gate": fetch_eu_safety_gate,
    "rappelconso": fetch_rappelconso,
    "uk_opss": fetch_uk_opss,
    "canada_recalls": fetch_canada_recalls,
    "us_nhtsa": fetch_us_nhtsa,
}

_EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


def fetch_latest(
    sources: Iterable[str] | None = None,
    *,
    limit_per_source: int = 10,
    client: HttpClient | None = None,
) -> FetchResult:
    """Fetch recent recall notices across one or more official sources.

    Individual upstream failures are captured in ``FetchResult.errors`` so
    transient outages on one government API do not discard results from others.
    """
    selected = list(SOURCES.keys()) if sources is None else list(sources)
    unknown = [s for s in selected if s not in _FETCHERS]
    if unknown:
        valid = ", ".join(sorted(_FETCHERS))
        raise ValueError(f"Unknown source(s): {', '.join(unknown)}. Valid sources: {valid}")

    http = client or HttpClient()
    all_notices: list[RecallNotice] = []
    errors: dict[str, str] = {}

    for source_id in selected:
        fetcher = _FETCHERS[source_id]
        try:
            all_notices.extend(fetcher(limit=limit_per_source, client=http))
        except SourceError as exc:
            errors[source_id] = str(exc)

    all_notices.sort(key=lambda item: item.published_at or _EPOCH, reverse=True)
    return FetchResult(notices=tuple(all_notices), errors=errors)

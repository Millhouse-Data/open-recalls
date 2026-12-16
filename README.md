# open-recalls

[![CI](https://github.com/Millhouse-Data/open-recalls/actions/workflows/ci.yml/badge.svg)](https://github.com/Millhouse-Data/open-recalls/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)

A lightweight, **zero-dependency** Python library and CLI that queries and normalizes official government **product, food, and vehicle recall feeds** into a single `RecallNotice` dataclass.

Built and maintained by **[Millhouse Data](https://millhousedata.com/recalls-safety/)** — browse the live human-readable recall trackers at **[millhousedata.com/recalls-safety/](https://millhousedata.com/recalls-safety/)** and the full open-data source directory at **[millhousedata.com/sources/](https://millhousedata.com/sources/)**.

## Supported Official Feeds

| Source ID | Agency & Scope | Country | License | Live Tracker |
|---|---|---|---|---|
| `eu_safety_gate` | European Commission Safety Gate (non-food) | EU | CC BY 4.0 / CC0 1.0 | [Recalls & Safety Hub](https://millhousedata.com/recalls-safety/) |
| `rappelconso` | DGCCRF / DGAL RappelConso V2 (food & consumer) | FR | Licence Ouverte v2.0 | [millhousedata.com/rappels/](https://millhousedata.com/rappels/) |
| `uk_opss` | UK OPSS / GOV.UK Product Safety | GB | Open Government Licence v3.0 | [millhousedata.com/uk-product-recalls/](https://millhousedata.com/uk-product-recalls/) |
| `canada_recalls` | Health Canada & CFIA (food & consumer) | CA | Open Government Licence – Canada v2.0 | [millhousedata.com/canada-recalls/](https://millhousedata.com/canada-recalls/) |
| `us_nhtsa` | US NHTSA Vehicle & Equipment Recalls | US | Public Domain (U.S. Gov) | [millhousedata.com/recalls/](https://millhousedata.com/recalls/) |

All five upstream feeds are **keyless** (no API key or registration required).

## Installation

```bash
pip install open-recalls
```

Requires Python 3.10 or newer. No external runtime dependencies.

## Quickstart (Python)

```python
from open_recalls import fetch_latest, fetch_rappelconso, fetch_us_nhtsa_vehicle

# Fetch the latest 5 notices from each supported feed
result = fetch_latest(limit_per_source=5)
for notice in result.notices:
    print(notice.source, notice.published_at, notice.notice_id, notice.title)
    print(" ->", notice.url)

if result.errors:
    print("Upstream warnings:", result.errors)

# Query a single feed
fr_recalls = fetch_rappelconso(limit=10)

# Query US NHTSA recalls for a specific vehicle
vehicle_recalls = fetch_us_nhtsa_vehicle("Honda", "Accord", 2023)
```

## CLI Usage

```bash
# List supported feeds, licenses, and live trackers
open-recalls sources

# Fetch latest recalls in table or JSON format
open-recalls fetch --source eu_safety_gate --source uk_opss --limit 5
open-recalls fetch --source rappelconso --limit 3 --format json
```

## Data Hygiene & Compliance Notes

- **No third-party photos or PDFs:** `open-recalls` returns structured metadata and official government URLs only; it never downloads or redistributes third-party product photos or PDFs.
- **Privacy sanitization:** Free-text consumer advice fields automatically redact email addresses and phone numbers and unwrap Microsoft Outlook SafeLinks URLs that can embed staff email addresses.
- **Timestamp normalization:** `RappelConso` timestamps are converted from `Europe/Paris` wall-clock time to UTC (the upstream API labels Paris local time with `+00:00`).
- **Health Canada scope:** `fetch_canada_recalls()` defaults to `organizations=("CFIA", "Consumer product safety")` (food and consumer goods), excluding medical devices, pharmaceuticals, and cannabis notices unless explicitly requested.
- **Non-endorsement:** This library is an independent open-source tool and is not affiliated with, endorsed by, or officially connected to the European Commission, DGCCRF, UK OPSS, Health Canada, CFIA, or NHTSA. Always verify critical compliance decisions against the official agency notice URL.

## Related Resources

- **Live Recall Trackers:** [https://millhousedata.com/recalls-safety/](https://millhousedata.com/recalls-safety/)
- **Open Data Sources Directory:** [https://millhousedata.com/sources/](https://millhousedata.com/sources/)
- **Public API & Feed Status:** [https://millhousedata.com/api-status/](https://millhousedata.com/api-status/)
- **Field Guide Repository:** [Millhouse-Data/open-public-data-sources](https://github.com/Millhouse-Data/open-public-data-sources)

## License

MIT License — see [LICENSE](LICENSE). Upstream recall data remains subject to each government publisher's open license (see table above).

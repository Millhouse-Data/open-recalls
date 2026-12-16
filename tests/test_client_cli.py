"""Tests for high-level client aggregation and CLI."""

from __future__ import annotations

import json

import pytest

from open_recalls import HttpClient, SOURCES, cli, fetch_latest


def test_fetch_latest_isolates_upstream_errors_and_sorts_newest_first() -> None:
    def transport(method: str, url: str, headers: dict[str, str], body: bytes | None, timeout: float):
        if "safety-gate-alerts" in url:
            return 504, {}, b"Gateway Timeout"
        if "gov.uk" in url:
            payload = {
                "results": [
                    {
                        "title": "Product Recall: Heater (2612-0001)",
                        "link": "/product-safety-alerts-reports-recalls/heater-2612-0001",
                        "description": "Fire hazard",
                        "public_timestamp": "2026-12-16T12:00:00Z",
                    }
                ]
            }
            return 200, {}, json.dumps(payload).encode("utf-8")
        if "data.transportation.gov" in url:
            payload = [
                {
                    "nhtsa_id": "26V999000",
                    "subject": "Brake line",
                    "manufacturer": "Test Motors",
                    "report_received_date": "2026-12-15T00:00:00.000",
                }
            ]
            return 200, {}, json.dumps(payload).encode("utf-8")
        raise AssertionError(f"Unexpected URL: {url}")

    result = fetch_latest(
        ["eu_safety_gate", "uk_opss", "us_nhtsa"],
        limit_per_source=1,
        client=HttpClient(transport=transport),
    )
    assert not result.ok
    assert "eu_safety_gate" in result.errors
    assert [n.source for n in result.notices] == ["uk_opss", "us_nhtsa"]


def test_fetch_latest_rejects_unknown_source() -> None:
    with pytest.raises(ValueError, match="Unknown source"):
        fetch_latest(["nonexistent"])


def test_cli_sources_lists_all_five_feeds(capsys: pytest.CaptureFixture[str]) -> None:
    rc = cli.main(["sources"])
    assert rc == 0
    out = capsys.readouterr().out
    for source_id in SOURCES:
        assert source_id in out
    assert "https://millhousedata.com/recalls-safety/" in out

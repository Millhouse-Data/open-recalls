"""Tests for privacy sanitization, text normalization, and date parsing."""

from __future__ import annotations

from datetime import timezone

from open_recalls.sanitize import (
    clean_text,
    parse_dmy_date,
    parse_iso_datetime,
    redact_contacts,
    unwrap_safelinks,
)


def test_unwrap_safelinks_extracts_target_url_and_drops_staff_email() -> None:
    raw = (
        "See https://eur02.safelinks.protection.outlook.com/"
        "?url=https%3A%2F%2Fexample.gov.uk%2Fguidance&data=05%7C02%7C"
        "jane.doe%40businessandtrade.gov.uk%7C1234&sdata=abc for details."
    )
    cleaned = unwrap_safelinks(raw)
    assert cleaned == "See https://example.gov.uk/guidance for details."
    assert "jane.doe" not in cleaned


def test_redact_contacts_masks_emails_and_phones_but_preserves_dates_and_short_codes() -> None:
    text = (
        "Published 2026-12-16. Model XJ-4500 batch 202612. "
        "Email support@merchant.example or call +33 6 12 34 56 78."
    )
    cleaned = redact_contacts(text)
    assert "2026-12-16" in cleaned
    assert "XJ-4500" in cleaned
    assert "202612" in cleaned
    assert "support@merchant.example" not in cleaned
    assert "[email redacted]" in cleaned
    assert "6 12 34 56 78" not in cleaned
    assert "[phone redacted]" in cleaned


def test_clean_text_normalizes_rappelconso_line_markers() -> None:
    assert clean_text("Line one¤Line   two\r\nLine three") == "Line one\nLine two\nLine three"


def test_parse_iso_datetime_converts_paris_wall_clock_to_utc() -> None:
    dt = parse_iso_datetime("2026-12-11T11:37:20+00:00", assume_tz="Europe/Paris")
    assert dt is not None
    assert dt.tzinfo == timezone.utc
    assert dt.hour == 10
    assert dt.minute == 37


def test_parse_dmy_date_parses_nhtsa_format() -> None:
    dt = parse_dmy_date("28/05/2020")
    assert dt is not None
    assert (dt.year, dt.month, dt.day) == (2020, 5, 28)

"""Privacy sanitization, text cleanup, and date parsing utilities."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from urllib.parse import parse_qs, urlparse
from zoneinfo import ZoneInfo

_SAFELINKS_RE = re.compile(
    r"https?://[a-z0-9.-]*safelinks\.protection\.outlook\.com/\?[^\s<>\"')]+",
    re.IGNORECASE,
)
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(
    r"(?:(?<!\d)(?:\+|00)?\d{1,3}[\s.-]?)?(?:\(?\d{2,4}\)?[\s.-]?){2,4}\d{2,4}(?!\d)"
)
_WHITESPACE_RE = re.compile(r"[ \t]+")


def unwrap_safelinks(text: str) -> str:
    """Strip Microsoft Outlook SafeLinks wrappers that can expose staff email addresses."""
    if not text:
        return ""

    def _replace(match: re.Match[str]) -> str:
        raw_url = match.group(0)
        parsed = urlparse(raw_url)
        targets = parse_qs(parsed.query).get("url", [])
        if targets and targets[0].startswith(("http://", "https://")):
            return targets[0]
        return "[link removed]"

    return _SAFELINKS_RE.sub(_replace, text)


def redact_contacts(text: str) -> str:
    """Redact personal/merchant email addresses and phone numbers from free-text fields."""
    if not text:
        return ""
    cleaned = unwrap_safelinks(text)
    cleaned = _EMAIL_RE.sub("[email redacted]", cleaned)
    cleaned = _PHONE_RE.sub(_redact_phone_if_long, cleaned)
    return cleaned


def _redact_phone_if_long(match: re.Match[str]) -> str:
    candidate = match.group(0)
    digits = sum(ch.isdigit() for ch in candidate)
    # Avoid redacting short model numbers, batch codes, or 4-digit years.
    if digits < 8 or digits > 15:
        return candidate
    if re.fullmatch(r"\d{4}[-/]\d{2}[-/]\d{2}", candidate.strip()):
        return candidate
    return "[phone redacted]"


def clean_text(text: str | None) -> str:
    """Normalize whitespace and special line-break markers such as RappelConso '¤'."""
    if not text:
        return ""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n").replace("¤", "\n")
    lines = [_WHITESPACE_RE.sub(" ", line).strip() for line in normalized.split("\n")]
    return "\n".join(line for line in lines if line)


def parse_iso_datetime(value: str | None, *, assume_tz: str | None = None) -> datetime | None:
    """Parse an ISO-8601 date or timestamp into a timezone-aware UTC datetime.

    When ``assume_tz`` is provided (e.g. ``"Europe/Paris"`` for RappelConso), any
    existing offset is replaced with that wall-clock zone before converting to UTC.
    """
    if not value:
        return None
    raw = value.strip()
    if not raw:
        return None
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(raw)
    except ValueError:
        for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y%m%d"):
            try:
                dt = datetime.strptime(raw[:10], fmt)
                break
            except ValueError:
                continue
        else:
            return None

    if assume_tz:
        dt = dt.replace(tzinfo=ZoneInfo(assume_tz))
    elif dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)

    return dt.astimezone(timezone.utc)


def parse_dmy_date(value: str | None) -> datetime | None:
    """Parse a DD/MM/YYYY or DD-MM-YYYY date string into a UTC datetime."""
    if not value:
        return None
    raw = value.strip()
    for fmt in ("%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(raw[:10], fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None

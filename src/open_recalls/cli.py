"""Command-line interface for open-recalls."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Sequence

from . import __version__
from .client import fetch_latest
from .sources import SOURCES


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="open-recalls",
        description="Query official government product, food, and vehicle recall feeds.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("sources", help="List supported official recall feeds and licenses.")

    fetch_cmd = subparsers.add_parser("fetch", help="Fetch recent recall notices.")
    fetch_cmd.add_argument(
        "--source",
        action="append",
        dest="sources",
        choices=sorted(SOURCES.keys()),
        help="Source ID to query (repeatable; defaults to all sources).",
    )
    fetch_cmd.add_argument(
        "--limit",
        type=int,
        default=5,
        help="Maximum notices per source (default: 5).",
    )
    fetch_cmd.add_argument(
        "--format",
        choices=("table", "json"),
        default="table",
        help="Output format (default: table).",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "sources":
        for info in SOURCES.values():
            print(f"{info.id:16} {info.country:4} {info.name} [{info.license_name}]")
            print(f"                 Portal: {info.portal_url}")
            print(f"                 Live:   {info.tracker_url}")
        return 0

    if args.command == "fetch":
        result = fetch_latest(args.sources, limit_per_source=args.limit)
        if args.format == "json":
            payload = {
                "notices": [notice.to_dict() for notice in result.notices],
                "errors": result.errors,
            }
            print(json.dumps(payload, indent=2, ensure_ascii=False))
        else:
            for notice in result.notices:
                date_str = notice.published_at.strftime("%Y-%m-%d") if notice.published_at else "unknown"
                print(f"[{notice.source}] {date_str} | {notice.notice_id} | {notice.title}")
                print(f"  URL: {notice.url}")
            for source_id, msg in result.errors.items():
                print(f"ERROR ({source_id}): {msg}", file=sys.stderr)
        return 0 if result.notices or result.ok else 1

    return 1


if __name__ == "__main__":
    raise SystemExit(main())

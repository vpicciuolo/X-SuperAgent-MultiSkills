#!/usr/bin/env python3
"""Dependency-free post linting and CSV analytics for OYYO X."""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Iterable

VERSION = "1.0.0"
URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)
HASHTAG_RE = re.compile(r"(?<!\w)#[\w-]+", re.UNICODE)
MENTION_RE = re.compile(r"(?<!\w)@[A-Za-z0-9_]{1,15}")
HYPE_TERMS = (
    "game changer",
    "revolutionary",
    "guaranteed",
    "secret algorithm",
    "will change everything",
)
NUMERIC_FIELDS = (
    "impressions",
    "likes",
    "replies",
    "reposts",
    "quotes",
    "bookmarks",
    "profile_visits",
    "follows",
    "link_clicks",
    "meaningful_conversations",
)


def lint_text(text: str, limit: int = 280) -> dict[str, Any]:
    stripped = text.strip()
    hashtags = HASHTAG_RE.findall(stripped)
    mentions = MENTION_RE.findall(stripped)
    urls = URL_RE.findall(stripped)
    warnings: list[str] = []
    errors: list[str] = []
    if not stripped:
        errors.append("post is empty")
    if len(stripped) > limit:
        errors.append(f"raw character count {len(stripped)} exceeds configured limit {limit}")
    if len(hashtags) > 2:
        warnings.append("more than two hashtags; verify every hashtag is necessary")
    if len(mentions) > 4:
        warnings.append("more than four mentions; verify this is not unsolicited or spammy")
    if len(set(tag.casefold() for tag in hashtags)) != len(hashtags):
        warnings.append("duplicate hashtag")
    lowered = stripped.casefold()
    found_hype = [term for term in HYPE_TERMS if term in lowered]
    if found_hype:
        warnings.append("hype language: " + ", ".join(found_hype))
    if urls and stripped in urls:
        warnings.append("link-only post; add useful context")
    return {
        "ok": not errors,
        "raw_characters": len(stripped),
        "configured_limit": limit,
        "lines": len(stripped.splitlines()) if stripped else 0,
        "hashtags": hashtags,
        "mentions": mentions,
        "urls": urls,
        "errors": errors,
        "warnings": warnings,
        "note": "X may count URLs or Unicode differently; verify the live composer before publishing.",
    }


def parse_number(value: str | None) -> float | None:
    if value is None or not value.strip():
        return None
    cleaned = value.replace(",", "").strip()
    try:
        value = float(cleaned)
        return value if math.isfinite(value) and value >= 0 else None
    except ValueError:
        return None


def rows_from_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def aggregate(rows: Iterable[dict[str, str]]) -> dict[str, Any]:
    material = list(rows)
    totals: dict[str, float | None] = {}
    observed: dict[str, int] = {}
    for field in NUMERIC_FIELDS:
        values = [parse_number(row.get(field)) for row in material]
        available = [value for value in values if value is not None]
        totals[field] = sum(available) if available else None
        observed[field] = len(available)

    rate_specs = {
        "like_rate": ("likes", "impressions"),
        "reply_rate": ("replies", "impressions"),
        "repost_quote_rate": (("reposts", "quotes"), "impressions"),
        "profile_visit_rate": ("profile_visits", "impressions"),
        "follow_per_impression": ("follows", "impressions"),
        "link_click_rate": ("link_clicks", "impressions"),
        "follow_conversion": ("follows", "profile_visits"),
    }
    rates: dict[str, float | None] = {}
    for name, (numerator_spec, denominator_field) in rate_specs.items():
        numerator_fields = (
            numerator_spec if isinstance(numerator_spec, tuple) else (numerator_spec,)
        )
        numerator = 0.0
        denominator = 0.0
        usable = 0
        for row in material:
            denominator_value = parse_number(row.get(denominator_field))
            numerator_values = [parse_number(row.get(field)) for field in numerator_fields]
            if denominator_value is None or any(value is None for value in numerator_values):
                continue
            numerator += sum(value for value in numerator_values if value is not None)
            denominator += denominator_value
            usable += 1
        rates[name] = numerator / denominator if usable and denominator else None

    return {"rows": len(material), "totals": totals, "observed_rows": observed, "rates": rates}


def analytics(path: Path) -> dict[str, Any]:
    rows = rows_from_csv(path)
    grouped: dict[str, dict[str, list[dict[str, str]]]] = {
        "pillar": defaultdict(list),
        "format": defaultdict(list),
    }
    for row in rows:
        for field in grouped:
            grouped[field][(row.get(field) or "").strip() or "(missing)"].append(row)
    return {
        "source": str(path.resolve()),
        "overall": aggregate(rows),
        "groups": {
            field: {name: aggregate(items) for name, items in sorted(values.items())}
            for field, values in grouped.items()
        },
        "method": "Missing values remain missing. Rates use only rows where numerator and denominator are both present.",
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=VERSION)
    sub = parser.add_subparsers(dest="command", required=True)
    lint = sub.add_parser("lint", help="lint one proposed post")
    source = lint.add_mutually_exclusive_group(required=True)
    source.add_argument("--text")
    source.add_argument("--file", type=Path)
    lint.add_argument("--limit", type=int, default=280)
    report = sub.add_parser("analytics", help="summarize an X content log CSV")
    report.add_argument("csv_file", type=Path)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "lint":
            text = args.text if args.text is not None else args.file.read_text(encoding="utf-8")
            result = lint_text(text, args.limit)
            exit_code = 0 if result["ok"] else 1
        else:
            result = analytics(args.csv_file)
            exit_code = 0
    except (OSError, csv.Error, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())

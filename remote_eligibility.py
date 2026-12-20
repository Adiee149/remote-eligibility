"""Classify explicit location rules. No scraping, network, or personal data required."""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal


@dataclass(frozen=True)
class Decision:
    status: Literal["eligible", "ineligible", "review"]
    reason: str


def _code(value: object) -> str:
    if not isinstance(value, str) or not re.fullmatch("[A-Za-z]{2}", value.strip()):
        raise ValueError("Expected a two-letter country code")
    return value.strip().upper()


def _countries(rules: dict, key: str) -> set[str]:
    values = rules.get(key, [])
    if not isinstance(values, list):
        raise ValueError(f"{key} must be an array of country codes")
    return {_code(value) for value in values}


def classify(country: str, rules: dict) -> Decision:
    """Evaluate structured location rules only; eligibility is not work authorization."""
    code = _code(country)
    if not isinstance(rules, dict):
        raise ValueError("Each job must be a JSON object")
    allowed = _countries(rules, "allowed_countries")
    excluded = _countries(rules, "excluded_countries")
    worldwide = rules.get("worldwide", False)
    mode = rules.get("work_mode", "unknown")
    uncertain = rules.get("needs_review", False)
    if not isinstance(worldwide, bool) or not isinstance(uncertain, bool):
        raise ValueError("worldwide and needs_review must be booleans")
    if mode not in ("remote", "hybrid", "onsite", "unknown"):
        raise ValueError("work_mode must be remote, hybrid, onsite, or unknown")

    if code in excluded:
        return Decision("ineligible", "country_explicitly_excluded")
    if allowed and code not in allowed:
        return Decision("ineligible", "country_not_on_allowlist")
    if uncertain:
        return Decision("review", "additional_location_conditions")
    if code in allowed:
        return Decision("eligible", "country_on_allowlist")
    if worldwide and mode == "remote":
        return Decision("eligible", "explicit_worldwide_remote")
    return Decision("review", "country_eligibility_not_established")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--country", required=True, help="Two-letter country code, e.g. IN")
    parser.add_argument("input", nargs="?", default="-", help="JSON Lines file, or - for stdin")
    args = parser.parse_args(argv)
    try:
        country = _code(args.country)
    except ValueError as exc:
        parser.error(str(exc))
    invalid = False
    try:
        source = sys.stdin if args.input == "-" else Path(args.input).open(encoding="utf-8-sig")
        try:
            for number, line in enumerate(source, 1):
                if not line.strip():
                    continue
                try:
                    record = json.loads(line)
                    decision = classify(country, record)
                    print(json.dumps({"id": record.get("id"), **asdict(decision)}, ensure_ascii=True))
                except (ValueError, RecursionError) as exc:
                    invalid = True
                    print(f"line {number}: {exc}", file=sys.stderr)
        finally:
            if source is not sys.stdin:
                source.close()
    except (OSError, UnicodeError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    return 1 if invalid else 0


if __name__ == "__main__":
    raise SystemExit(main())

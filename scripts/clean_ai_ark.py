#!/usr/bin/env python3
"""Clean an AI Ark CSV: blank emails, within-CSV dupes, optional blocklist, true SEGs.

Never dedupes against past campaigns, other batches, or master lists.
"""

from __future__ import annotations

import argparse
import csv
import json
import subprocess
from collections import Counter
from pathlib import Path

from _common import email_domain, normalize_domain, require_client

SEG_PATTERNS = (
    "mimecast",
    "pphosted",
    "proofpoint",
    "ppe-hosted",
    "barracuda",
    "barracudanetworks",
    "iphmx",
    "ironport",
    "sophos",
    "trendmicro",
    "tmes",
    "titanhq",
    "spamtitan",
    "messagelabs",
    "symantec",
    "fireeye",
    "forcepoint",
)

EMAIL_KEYS = ("email", "Email", "EMAIL", "work_email", "Work Email")
LINKEDIN_KEYS = ("linkedin", "LinkedIn", "linkedin_url", "Person Linkedin Url", "person_linkedin_url")
PROVIDER_KEYS = (
    "mx",
    "MX",
    "mx_host",
    "email_provider",
    "Email Provider",
    "provider",
    "gateway",
    "seg",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Clean an AI Ark export CSV.")
    parser.add_argument("--client", help="Client slug. Required unless --output is set.")
    parser.add_argument("--input", required=True, help="Path to the AI Ark CSV")
    parser.add_argument("--output", help="Cleaned CSV path")
    parser.add_argument("--excluded", help="Excluded rows CSV path")
    parser.add_argument("--blocklist", help="Optional local blocklist file, one email or domain per line")
    parser.add_argument("--skip-mx", action="store_true", help="Skip live MX lookups (offline mode)")
    parser.add_argument("--dry-run", action="store_true", help="Print counts without writing files")
    return parser.parse_args()


def first_value(row: dict[str, str], keys: tuple[str, ...]) -> str:
    lower_map = {k.lower(): v for k, v in row.items()}
    for key in keys:
        if key in row and str(row[key]).strip():
            return str(row[key]).strip()
        if key.lower() in lower_map and str(lower_map[key.lower()]).strip():
            return str(lower_map[key.lower()]).strip()
    return ""


def load_blocklist(path: str | None) -> set[str]:
    blocked: set[str] = set()
    if not path:
        return blocked
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        item = line.strip().lower()
        if item and not item.startswith("#"):
            blocked.add(item)
    return blocked


def mx_hosts(domain: str) -> list[str]:
    try:
        result = subprocess.run(
            ["dig", "+short", "MX", domain],
            check=False,
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.TimeoutExpired):
        return []
    hosts = []
    for line in result.stdout.splitlines():
        parts = line.strip().split()
        if not parts:
            continue
        host = parts[-1].rstrip(".").lower()
        if host:
            hosts.append(host)
    return hosts


def looks_like_seg(text: str) -> bool:
    lowered = (text or "").lower()
    return any(pattern in lowered for pattern in SEG_PATTERNS)


def row_is_seg(row: dict[str, str], domain: str, skip_mx: bool, cache: dict[str, bool]) -> bool:
    provider_blob = " ".join(first_value(row, (key,)) for key in PROVIDER_KEYS)
    if looks_like_seg(provider_blob):
        return True
    if skip_mx or not domain:
        return False
    if domain not in cache:
        cache[domain] = any(looks_like_seg(host) for host in mx_hosts(domain))
    return cache[domain]


def normalize_linkedin_premium(row: dict[str, str]) -> None:
    raw = ""
    for key, value in row.items():
        if "premium" in key.lower() and "linkedin" in key.lower():
            raw = str(value).strip().lower()
            break
    if raw in {"yes", "y", "true", "1", "premium"}:
        row["linkedin_premium"] = "yes"
    elif raw:
        row["linkedin_premium"] = "no"


def main() -> None:
    args = parse_args()
    input_path = Path(args.input)
    if not input_path.exists():
        raise SystemExit(f"Input CSV not found: {input_path}")

    output_path: Path
    excluded_path: Path
    if args.client:
        root = require_client(args.client)
        output_path = Path(args.output) if args.output else root / "output" / "cleaned.csv"
        excluded_path = Path(args.excluded) if args.excluded else root / "output" / "excluded.csv"
    else:
        if not args.output:
            raise SystemExit("Pass --client or --output")
        output_path = Path(args.output)
        excluded_path = Path(args.excluded) if args.excluded else output_path.with_name("excluded.csv")

    with input_path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)

    blocked = load_blocklist(args.blocklist)
    seen_emails: set[str] = set()
    kept: list[dict[str, str]] = []
    excluded: list[dict[str, str]] = []
    linkedin_only: list[dict[str, str]] = []
    counts = Counter()
    mx_cache: dict[str, bool] = {}

    extra_fields = ["exclude_code", "exclude_reason", "linkedin_premium"]
    out_fields = fieldnames + [name for name in extra_fields if name not in fieldnames]

    for row in rows:
        counts["rows_in"] += 1
        email = first_value(row, EMAIL_KEYS).lower()
        linkedin = first_value(row, LINKEDIN_KEYS)
        domain = email_domain(email) or normalize_domain(first_value(row, ("website", "Website", "company_website", "Company Website")))
        normalize_linkedin_premium(row)

        if not email:
            counts["blank_email"] += 1
            row["exclude_code"] = "blank_email"
            row["exclude_reason"] = "Blank email"
            excluded.append(row)
            if linkedin:
                linkedin_only.append(row)
            continue

        if email in seen_emails:
            counts["dupe_within_csv"] += 1
            row["exclude_code"] = "dupe_within_csv"
            row["exclude_reason"] = "Duplicate email within the current CSV"
            excluded.append(row)
            continue
        seen_emails.add(email)

        if email in blocked or domain in blocked:
            counts["blocklist"] += 1
            row["exclude_code"] = "blocklist"
            row["exclude_reason"] = "Email or domain is on the blocklist"
            excluded.append(row)
            continue

        if row_is_seg(row, domain, args.skip_mx, mx_cache):
            counts["seg"] += 1
            row["exclude_code"] = "seg"
            row["exclude_reason"] = "True secure email gateway"
            excluded.append(row)
            continue

        kept.append(row)
        counts["rows_out"] += 1

    report = {
        "rows_in": counts["rows_in"],
        "blank_email": counts["blank_email"],
        "dupe_within_csv": counts["dupe_within_csv"],
        "blocklist": counts["blocklist"],
        "seg": counts["seg"],
        "rows_out": counts["rows_out"],
        "linkedin_only": len(linkedin_only),
        "skip_mx": args.skip_mx,
        "note": "Deduped within the current CSV only. Past campaigns were not used.",
    }
    print(json.dumps(report, indent=2))

    if args.dry_run:
        return

    output_path.parent.mkdir(parents=True, exist_ok=True)
    excluded_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=out_fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(kept)
    with excluded_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=out_fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(excluded)
    print(f"Wrote {output_path}")
    print(f"Wrote {excluded_path}")


if __name__ == "__main__":
    main()

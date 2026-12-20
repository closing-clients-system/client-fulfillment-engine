#!/usr/bin/env python3
"""Read-only campaign stats and warmup pulls, plus a weekly client report."""

from __future__ import annotations

import argparse
import json
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import requests

from _common import (
    env_or_empty,
    load_client_yaml,
    load_env,
    redact,
    require_client,
    write_json,
)

SMARTLEAD_BASE = "https://server.smartlead.ai/api/v1"
PLUSVIBE_BASE = "https://api.plusvibe.ai/api/v1"
INSTANTLY_BASE = "https://api.instantly.ai/api/v2"
BROWSER_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Read-only performance pull and weekly report.")
    parser.add_argument("--client", required=True)
    parser.add_argument("--campaign-id", default="")
    parser.add_argument("--provider", choices=("smartlead", "plusvibe", "instantly"))
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def get_json(url: str, headers: dict[str, str]) -> Any:
    response = requests.get(url, headers=headers, timeout=60)
    if response.status_code >= 400:
        raise SystemExit(f"Read-only GET failed {response.status_code}: {redact(response.text[:300])}")
    try:
        return response.json()
    except json.JSONDecodeError:
        return {"raw": redact(response.text[:300])}


def planned_gets(provider: str, campaign_id: str) -> list[str]:
    cid = campaign_id or "{campaign_id}"
    if provider == "smartlead":
        return [
            f"GET {SMARTLEAD_BASE}/campaigns/{cid}",
            f"GET {SMARTLEAD_BASE}/campaigns/{cid}/analytics",
            f"GET {SMARTLEAD_BASE}/email-accounts (warmup scores, read-only)",
        ]
    if provider == "plusvibe":
        return [
            f"GET {PLUSVIBE_BASE}/campaign/get/campaign?campaign_id={cid}",
            f"GET {PLUSVIBE_BASE}/analytics/campaign (read-only)",
        ]
    return [
        f"GET {INSTANTLY_BASE}/campaigns/{cid}",
        f"GET {INSTANTLY_BASE}/campaigns/analytics?id={cid}",
        "Verify Instantly v2 endpoints against Instantly current API docs before live use.",
    ]


def metric(sent: float, positive: float | None, bounces: float | None) -> dict[str, Any]:
    rate = "UNKNOWN"
    per = "UNKNOWN"
    bounce_rate = "UNKNOWN"
    if sent and positive is not None:
        rate = f"{(positive / sent) * 100:.2f}%"
        per = f"{(sent / positive):.0f}" if positive else "n/a"
    if sent and bounces is not None:
        bounce_rate = f"{(bounces / sent) * 100:.1f}%"
    return {
        "sent": sent,
        "positive_replies": positive if positive is not None else "UNKNOWN",
        "positive_rate": rate,
        "sent_per_positive": per,
        "bounce_rate": bounce_rate,
    }


def write_weekly_report(root: Path, client_name: str, rows: list[dict[str, Any]]) -> Path:
    end = date.today()
    start = end - timedelta(days=6)
    path = root / "06-reports" / f"{end.isoformat()}-weekly.md"
    lines = [
        f"# {client_name}: Weekly Campaign Report",
        f"Week of {start.isoformat()} to {end.isoformat()}",
        "",
        "## Summary",
        "This report uses read-only sequencer stats. Numbers are not rounded up.",
        "",
        "## Results this week",
        "| Campaign | Sent | Positive replies | Positive rate | Sent per positive | Bounce rate |",
        "|---|---|---|---|---|---|",
    ]
    if not rows:
        lines.append("| No live stats pulled |  |  |  |  |  |")
    for row in rows:
        lines.append(
            "| {campaign} | {sent} | {positive_replies} | {positive_rate} | {sent_per_positive} | {bounce_rate} |".format(
                **row
            )
        )
    lines.extend(
        [
            "",
            "## What is working",
            "- Name winning angles only after each variant has a few hundred sends.",
            "",
            "## Deliverability",
            "- Bounces: see table",
            "- Sending domains on blacklists: run scripts/check_blacklists.py",
            "",
            "## Next steps",
            "1. Student reviews this report (Gate F) before it goes to the client.",
            "2. Start the next list batch if runway is under 7 days.",
            "",
        ]
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def pull_smartlead(campaign_id: str) -> dict[str, Any]:
    key = env_or_empty("SMARTLEAD_API_KEY")
    if not key:
        raise SystemExit("SMARTLEAD_API_KEY is not set")
    headers = {"Accept": "application/json"}
    campaign = get_json(f"{SMARTLEAD_BASE}/campaigns/{campaign_id}?api_key={key}", headers)
    analytics = get_json(f"{SMARTLEAD_BASE}/campaigns/{campaign_id}/analytics?api_key={key}", headers)
    warmup = get_json(f"{SMARTLEAD_BASE}/email-accounts?api_key={key}", headers)
    return {"campaign": campaign, "analytics": analytics, "warmup": warmup}


def main() -> None:
    args = parse_args()
    load_env(args.client)
    root = require_client(args.client)
    client = load_client_yaml(args.client)
    provider = args.provider or ((client.get("sequencer") or {}).get("provider") or "smartlead")
    client_name = (client.get("client") or {}).get("name") or args.client

    print("Read-only performance pull. GET calls only. No campaign or inbox changes.")
    for item in planned_gets(provider, args.campaign_id):
        print(item)

    if args.dry_run:
        print("Dry run: no sequencer calls made.")
        return

    if not args.campaign_id:
        raise SystemExit("Pass --campaign-id for a live read-only pull")

    payload: dict[str, Any]
    if provider == "smartlead":
        payload = pull_smartlead(args.campaign_id)
    else:
        raise SystemExit(
            f"Live GET pull for {provider} is listed above. Re-run with --dry-run to preview, "
            "or pass Smartlead for the implemented read-only path."
        )

    write_json(root / "output" / "performance.json", payload)
    analytics = payload.get("analytics") or {}
    sent = float(analytics.get("sent_count") or analytics.get("sent") or 0)
    positive = analytics.get("interested") or analytics.get("positive_replies")
    bounces = analytics.get("bounce_count") or analytics.get("bounces")
    positive_n = float(positive) if positive is not None else None
    bounce_n = float(bounces) if bounces is not None else None
    stats = metric(sent, positive_n, bounce_n)
    stats["campaign"] = (payload.get("campaign") or {}).get("name") or args.campaign_id
    report_path = write_weekly_report(root, client_name, [stats])
    print(f"Wrote {report_path}")
    print("Gate F: student approves the report before it goes to the client.")


if __name__ == "__main__":
    main()

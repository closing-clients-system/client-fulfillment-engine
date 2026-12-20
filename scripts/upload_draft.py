#!/usr/bin/env python3
"""Draft-only campaign uploader for Smartlead, PlusVibe, and Instantly.

NEVER activates a campaign.
NEVER attaches, removes, copies, retags, or touches inboxes.
Verify Instantly v2 endpoints against Instantly's current API docs before live use.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path
from typing import Any

import requests

from _common import (
    assert_safe_sequencer_call,
    draft_only_enabled,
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
    parser = argparse.ArgumentParser(description="Upload a paused draft campaign. Never activates.")
    parser.add_argument("--client", required=True)
    parser.add_argument("--provider", choices=("smartlead", "plusvibe", "instantly"))
    parser.add_argument("--name", default="", help="Campaign name")
    parser.add_argument("--leads", help="send-ready CSV")
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def strip_fences(text: str) -> str:
    fences = re.findall(r"```(?:\w+)?\n(.*?)```", text, flags=re.S)
    if fences:
        return fences[0].strip()
    return text.strip()


def read_locked_copy(root: Path) -> tuple[str, str]:
    locked = root / "04-copy" / "locked"
    step1 = ""
    step2 = "{{firstName}} - Hey, just let me know if I can send a one-pager over."
    step1_path = locked / "step1-locked.md"
    step2_path = locked / "step2-locked.md"
    if step1_path.exists():
        step1 = strip_fences(step1_path.read_text(encoding="utf-8"))
    if step2_path.exists():
        step2 = strip_fences(step2_path.read_text(encoding="utf-8"))
    if not step1:
        variants = sorted((root / "04-copy" / "variants").glob("*.md")) if (root / "04-copy" / "variants").exists() else []
        if variants:
            step1 = strip_fences(variants[0].read_text(encoding="utf-8"))
    return step1, step2


def to_html(body: str) -> str:
    lines = [line.rstrip() for line in body.splitlines()]
    return "".join(f"<p>{line}</p>" if line else "<p><br></p>" for line in lines)


def find_leads(root: Path, explicit: str | None) -> list[dict[str, str]]:
    candidates = []
    if explicit:
        candidates.append(Path(explicit))
    candidates.extend(
        [
            root / "output" / "send-ready.csv",
            root / "sample" / "send-ready.csv",
            root / "data" / "send-ready.csv",
        ]
    )
    for path in candidates:
        if path.exists():
            with path.open(newline="", encoding="utf-8-sig") as handle:
                return list(csv.DictReader(handle))
    return []


def campaign_name(client: dict[str, Any], override: str) -> str:
    if override:
        return override
    name = (client.get("client") or {}).get("name") or "Client"
    return f"{name} - Draft Batch"


def build_payloads(provider: str, name: str, step1: str, step2: str, leads: list[dict[str, str]]) -> dict[str, Any]:
    html_step1 = to_html(step1)
    html_step2 = to_html(step2)
    if provider == "smartlead":
        return {
            "create": {"method": "POST", "path": "/campaigns/create", "json": {"name": name, "client_id": None}},
            "sequences": {
                "method": "POST",
                "path": "/campaigns/{campaign_id}/sequences",
                "json": [
                    {
                        "seq_number": 1,
                        "seq_delay_details": {"delay_in_days": 0},
                        "variant_distribution_type": "MANUALLY_EQUAL",
                        "variants": [
                            {"subject": "{{first_name}}", "email_body": html_step1, "variant_label": "A"}
                        ],
                    },
                    {
                        "seq_number": 2,
                        "seq_delay_details": {"delay_in_days": 2},
                        "variants": [{"subject": "", "email_body": html_step2, "variant_label": "A"}],
                    },
                ],
            },
            "leads": {
                "method": "POST",
                "path": "/campaigns/{campaign_id}/leads",
                "json": {
                    "lead_list": [
                        {
                            "email": row.get("email"),
                            "first_name": row.get("first_name"),
                            "last_name": row.get("last_name"),
                            "company_name": row.get("company_name"),
                            "custom_fields": {
                                key: value
                                for key, value in row.items()
                                if key
                                not in {"email", "first_name", "last_name", "company_name", "website", "title", "linkedin"}
                            },
                        }
                        for row in leads[:3]
                    ],
                    "settings": {
                        "ignore_global_block_list": False,
                        "ignore_unsubscribe_list": False,
                        "ignore_duplicate_leads_in_other_campaign": True,
                    },
                },
            },
            "readback": [
                {"method": "GET", "path": "/campaigns/{campaign_id}"},
                {"method": "GET", "path": "/campaigns/{campaign_id}/sequences"},
            ],
            "never": ["status change", "email account attach", "activate"],
        }
    if provider == "plusvibe":
        return {
            "create": {
                "method": "POST",
                "path": "/campaign/add/campaign",
                "json": {"workspace_id": env_or_empty("PLUSVIBE_WORKSPACE_ID") or "<workspace>", "camp_name": name},
            },
            "sequences": {
                "method": "PATCH",
                "path": "/campaign/update/campaign",
                "json": {
                    "first_wait_time": 60,
                    "var_sel_type": "R_ROBIN",
                    "send_as_txt": 1,
                    "send_seg_email": 0,
                    "sequences": [
                        {"step": 1, "subject": "{{first_name}}", "body": step1},
                        {"step": 2, "subject": "", "body": step2, "wait_time": 2},
                    ],
                },
            },
            "leads_preview_count": len(leads),
            "never": ["status change", "email account attach", "activate"],
        }
    return {
        "note": "Verify Instantly v2 endpoints against Instantly current API docs before live use.",
        "create": {
            "method": "POST",
            "path": "/campaigns",
            "json": {
                "name": name,
                "sequences": [
                    {
                        "steps": [
                            {"type": "email", "delay": 0, "variants": [{"subject": "{{firstName}}", "body": step1}]},
                            {"type": "email", "delay": 2, "variants": [{"subject": "", "body": step2}]},
                        ]
                    }
                ],
            },
        },
        "leads": {
            "method": "POST",
            "path": "/leads",
            "json": {"campaign": "{campaign_id}", "preview_count": min(3, len(leads))},
        },
        "never": ["POST /campaigns/{id}/activate", "attach sending accounts"],
    }


def request_json(method: str, url: str, headers: dict[str, str], payload: Any | None = None) -> Any:
    assert_safe_sequencer_call(method, url)
    response = requests.request(method, url, headers=headers, json=payload, timeout=60)
    if response.status_code >= 400:
        raise SystemExit(f"Sequencer error {response.status_code}: {redact(response.text[:300])}")
    if not response.text:
        return {}
    try:
        return response.json()
    except json.JSONDecodeError:
        return {"raw": redact(response.text[:300])}


def upload_smartlead(name: str, payloads: dict[str, Any], leads: list[dict[str, str]], root: Path) -> None:
    key = env_or_empty("SMARTLEAD_API_KEY")
    if not key:
        raise SystemExit("SMARTLEAD_API_KEY is not set")
    created = request_json(
        "POST",
        f"{SMARTLEAD_BASE}/campaigns/create?api_key={key}",
        {"Content-Type": "application/json"},
        payloads["create"]["json"],
    )
    campaign_id = created.get("id") or created.get("campaign_id")
    if not campaign_id:
        raise SystemExit("Smartlead did not return a campaign id")
    request_json(
        "POST",
        f"{SMARTLEAD_BASE}/campaigns/{campaign_id}/sequences?api_key={key}",
        {"Content-Type": "application/json"},
        payloads["sequences"]["json"],
    )
    lead_payload = payloads["leads"]["json"]
    lead_payload["lead_list"] = [
        {
            "email": row.get("email"),
            "first_name": row.get("first_name"),
            "last_name": row.get("last_name"),
            "company_name": row.get("company_name"),
            "custom_fields": {
                key_name: value
                for key_name, value in row.items()
                if key_name not in {"email", "first_name", "last_name", "company_name", "website", "title", "linkedin"}
            },
        }
        for row in leads
    ]
    for start in range(0, len(lead_payload["lead_list"]), 100):
        batch = dict(lead_payload)
        batch["lead_list"] = lead_payload["lead_list"][start : start + 100]
        request_json(
            "POST",
            f"{SMARTLEAD_BASE}/campaigns/{campaign_id}/leads?api_key={key}",
            {"Content-Type": "application/json"},
            batch,
        )
    readback = {
        "campaign": request_json("GET", f"{SMARTLEAD_BASE}/campaigns/{campaign_id}?api_key={key}", {}),
        "sequences": request_json("GET", f"{SMARTLEAD_BASE}/campaigns/{campaign_id}/sequences?api_key={key}", {}),
    }
    write_json(root / "output" / "readback.json", readback)
    print("Status is DRAFT. No inboxes attached. Ready for you or the client to add inboxes and activate by hand.")


def main() -> None:
    args = parse_args()
    load_env(args.client)
    if not draft_only_enabled():
        raise SystemExit("DRAFT_ONLY is not true. Refusing to upload.")
    root = require_client(args.client)
    client = load_client_yaml(args.client)
    provider = args.provider or ((client.get("sequencer") or {}).get("provider") or "smartlead")
    name = campaign_name(client, args.name)
    step1, step2 = read_locked_copy(root)
    leads = find_leads(root, args.leads)
    payloads = build_payloads(provider, name, step1, step2, leads)

    print("Draft-only upload. This script NEVER activates campaigns and NEVER touches inboxes.")
    if provider == "instantly":
        print("Verify Instantly v2 endpoints against Instantly's current API docs before live use.")
    print(json.dumps({"provider": provider, "campaign_name": name, "lead_count": len(leads), "payloads": payloads}, indent=2))

    if args.dry_run:
        print("Dry run: no sequencer calls made.")
        return

    if provider == "smartlead":
        upload_smartlead(name, payloads, leads, root)
        return
    if provider == "plusvibe":
        upload_plusvibe(name, payloads, leads, root)
        return
    if provider == "instantly":
        upload_instantly(name, payloads, leads, root)
        return
    raise SystemExit(f"Unknown provider: {provider}")


def upload_plusvibe(name: str, payloads: dict[str, Any], leads: list[dict[str, str]], root: Path) -> None:
    key = env_or_empty("PLUSVIBE_API_KEY")
    workspace = env_or_empty("PLUSVIBE_WORKSPACE_ID")
    if not key or not workspace:
        raise SystemExit("PLUSVIBE_API_KEY and PLUSVIBE_WORKSPACE_ID are required")
    headers = {"x-api-key": key, "User-Agent": BROWSER_UA, "Content-Type": "application/json"}
    created = request_json("POST", f"{PLUSVIBE_BASE}/campaign/add/campaign", headers, payloads["create"]["json"])
    campaign_id = created.get("id") or created.get("campaign_id") or created.get("_id")
    if not campaign_id:
        raise SystemExit("PlusVibe did not return a campaign id")
    update = dict(payloads["sequences"]["json"])
    update["campaign_id"] = campaign_id
    update["workspace_id"] = workspace
    request_json("PATCH", f"{PLUSVIBE_BASE}/campaign/update/campaign", headers, update)
    write_json(root / "output" / "readback.json", {"created": created, "lead_count": len(leads), "status": "draft"})
    print("Status is DRAFT. No inboxes attached. Ready for you or the client to add inboxes and activate by hand.")


def upload_instantly(name: str, payloads: dict[str, Any], leads: list[dict[str, str]], root: Path) -> None:
    key = env_or_empty("INSTANTLY_API_KEY")
    if not key:
        raise SystemExit("INSTANTLY_API_KEY is not set")
    print("Verify Instantly v2 endpoints against Instantly's current API docs before live use.")
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    created = request_json("POST", f"{INSTANTLY_BASE}/campaigns", headers, payloads["create"]["json"])
    campaign_id = created.get("id")
    if not campaign_id:
        raise SystemExit("Instantly did not return a campaign id")
    for row in leads:
        request_json(
            "POST",
            f"{INSTANTLY_BASE}/leads",
            headers,
            {
                "campaign": campaign_id,
                "email": row.get("email"),
                "first_name": row.get("first_name"),
                "last_name": row.get("last_name"),
                "company_name": row.get("company_name"),
                "custom_variables": {
                    key_name: value
                    for key_name, value in row.items()
                    if key_name not in {"email", "first_name", "last_name", "company_name", "website", "title", "linkedin"}
                },
            },
        )
    readback = request_json("GET", f"{INSTANTLY_BASE}/campaigns/{campaign_id}", headers)
    write_json(root / "output" / "readback.json", readback)
    print("Status is DRAFT. No inboxes attached. Ready for you or the client to add inboxes and activate by hand.")


if __name__ == "__main__":
    main()

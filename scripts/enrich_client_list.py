#!/usr/bin/env python3
"""Scrape prospect sites and run OpenRouter lead_info, ICP scoring, and custom variables."""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import time
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests

from _common import (
    DEFAULT_MODEL,
    OPENROUTER_URL,
    PROMPTS_DIR,
    env_or_empty,
    load_client_yaml,
    load_env,
    normalize_domain,
    redact,
    require_client,
    write_json,
)

USER_AGENT = "CCS-FulfillmentEngine/1.0 (+https://closingclients.example)"
PAGE_HINTS = (
    "about",
    "product",
    "service",
    "industr",
    "customer",
    "case",
    "capabilit",
    "solution",
)
SKIP_HINTS = ("blog", "career", "job", "legal", "privacy", "terms", "login")
MAX_CHARS = 12000


class TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._chunks: list[str] = []
        self._skip = False
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style", "noscript"}:
            self._skip = True
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.links.append(href)

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style", "noscript"}:
            self._skip = False

    def handle_data(self, data: str) -> None:
        if not self._skip:
            text = data.strip()
            if text:
                self._chunks.append(text)

    def text(self) -> str:
        return re.sub(r"\s+", " ", " ".join(self._chunks)).strip()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Enrich a client list with scrape + OpenRouter.")
    parser.add_argument("--client", required=True)
    parser.add_argument("--input", help="Cleaned CSV path")
    parser.add_argument("--limit", type=int, default=0, help="Process at most N unique domains")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--skip-scrape", action="store_true")
    return parser.parse_args()


def prompt_body(name: str) -> str:
    text = (PROMPTS_DIR / name).read_text(encoding="utf-8")
    match = re.search(r"```\n(.*)\n```", text, flags=re.S)
    return match.group(1).strip() if match else text


def find_input(root: Path, explicit: str | None) -> Path | None:
    if explicit:
        path = Path(explicit)
        return path if path.exists() else None
    candidates = [
        root / "output" / "cleaned.csv",
        root / "sample" / "send-ready.csv",
        root / "data" / "cleaned.csv",
    ]
    for path in candidates:
        if path.exists():
            return path
    return None


def fetch(url: str) -> tuple[str, str]:
    response = requests.get(url, timeout=15, headers={"User-Agent": USER_AGENT}, allow_redirects=True)
    response.raise_for_status()
    return response.url, response.text


def scrape_domain(domain: str) -> dict[str, Any]:
    attempts = [
        f"https://{domain}",
        f"https://www.{domain}",
        f"http://{domain}",
        f"http://www.{domain}",
    ]
    html = ""
    final_url = ""
    for url in attempts:
        try:
            final_url, html = fetch(url)
            break
        except requests.RequestException:
            continue
    if not html:
        return {"domain": domain, "status": "failed", "text": "", "pages": []}

    parser = TextExtractor()
    parser.feed(html)
    pages = [final_url]
    texts = [parser.text()]
    base_host = normalize_domain(urlparse(final_url).netloc)
    for href in parser.links:
        if len(pages) >= 9:
            break
        absolute = urljoin(final_url, href)
        parsed = urlparse(absolute)
        host = normalize_domain(parsed.netloc)
        path = (parsed.path or "").lower()
        if host != base_host:
            continue
        if any(skip in path for skip in SKIP_HINTS):
            continue
        if not any(hint in path for hint in PAGE_HINTS):
            continue
        if absolute in pages:
            continue
        try:
            _, page_html = fetch(absolute)
        except requests.RequestException:
            continue
        page_parser = TextExtractor()
        page_parser.feed(page_html)
        pages.append(absolute)
        texts.append(page_parser.text())

    combined = " ".join(texts)[:MAX_CHARS]
    status = "ok" if len(combined) >= 300 else "thin"
    redirected = normalize_domain(urlparse(final_url).netloc)
    if redirected and redirected != domain and not redirected.endswith("." + domain):
        status = "redirect"
    return {"domain": domain, "status": status, "text": combined, "pages": pages, "final_url": final_url}


def openrouter_json(system_prompt: str, user_prompt: str) -> dict[str, Any]:
    api_key = env_or_empty("OPENROUTER_API_KEY")
    if not api_key:
        raise SystemExit("OPENROUTER_API_KEY is not set")
    model = env_or_empty("OPENROUTER_MODEL") or DEFAULT_MODEL
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "response_format": {"type": "json_object"},
        "reasoning": {"enabled": False},
        "temperature": 0.2,
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    last_error = ""
    for attempt in range(2):
        response = requests.post(OPENROUTER_URL, headers=headers, json=payload, timeout=90)
        if response.status_code in {401, 402, 403, 429}:
            raise SystemExit(f"OpenRouter error {response.status_code}. Stopping. Do not switch providers.")
        if response.status_code >= 400:
            last_error = f"HTTP {response.status_code}"
            time.sleep(1)
            continue
        try:
            content = response.json()["choices"][0]["message"]["content"]
            return json.loads(content)
        except (KeyError, IndexError, json.JSONDecodeError, TypeError) as exc:
            last_error = str(exc)
            time.sleep(1)
    raise RuntimeError(f"Invalid JSON from OpenRouter after retry: {last_error}")


def fill_prompt(template: str, values: dict[str, str]) -> str:
    filled = template
    for key, value in values.items():
        filled = filled.replace("{{" + key + "}}", value)
    return filled


def icp_summary(client: dict[str, Any]) -> str:
    icp = client.get("icp") or {}
    parts = [
        "industries: " + ", ".join(icp.get("industries_include") or []),
        "keywords: " + ", ".join(icp.get("keywords_include") or []),
        f"employees: {icp.get('employee_min')} to {icp.get('employee_max')}",
        "geography: " + ", ".join(icp.get("geography") or []),
    ]
    return "; ".join(parts)


def hard_excludes_text(client: dict[str, Any]) -> str:
    rows = client.get("hard_excludes") or []
    return "\n".join(f"- {row.get('code')}: {row.get('rule')}" for row in rows) or "- none"


def soft_flags_text(client: dict[str, Any]) -> str:
    rows = client.get("soft_flags") or []
    if not rows:
        return "- none"
    return "\n".join(f"- {row.get('code')}: {row.get('rule')}" for row in rows)


def checkpoint_path(root: Path) -> Path:
    return root / "output" / "enrich-checkpoint.json"


def load_checkpoint(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"domains": {}}
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    args = parse_args()
    load_env(args.client)
    root = require_client(args.client)
    client = load_client_yaml(args.client)
    input_path = find_input(root, args.input)
    checkpoint_file = checkpoint_path(root)
    cache = load_checkpoint(checkpoint_file)

    if args.dry_run:
        print(f"Dry run enrichment for clients/{args.client}/")
        print(f"Model: {env_or_empty('OPENROUTER_MODEL') or DEFAULT_MODEL}")
        print(f"Endpoint: {OPENROUTER_URL}")
        print("Reasoning: off. JSON mode: on.")
        print(f"Input: {input_path if input_path else 'none found (ok for dry-run)'}")
        print(f"Checkpoint: {checkpoint_file}")
        print(f"Limit: {args.limit or 'none'}")
        print("Would scrape unique domains, then run lead_info, ICP score, and custom variables.")
        print("No network calls made.")
        return

    if input_path is None:
        raise SystemExit("No cleaned CSV found. Pass --input.")

    with input_path.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))

    domains: list[str] = []
    seen: set[str] = set()
    for row in rows:
        domain = normalize_domain(row.get("website") or row.get("Website") or row.get("domain") or "")
        if not domain:
            email = (row.get("email") or row.get("Email") or "").strip()
            if "@" in email:
                domain = normalize_domain(email.split("@", 1)[1])
        if domain and domain not in seen:
            seen.add(domain)
            domains.append(domain)
    if args.limit:
        domains = domains[: args.limit]

    lead_prompt = prompt_body("lead_info.md")
    score_prompt = prompt_body("client_icp_score.md")
    vars_prompt = prompt_body("custom_variables.md")
    client_info = client.get("client") or {}
    offer = client.get("offer") or {}

    out_dir = root / "output"
    out_dir.mkdir(parents=True, exist_ok=True)

    for domain in domains:
        entry = cache["domains"].setdefault(domain, {})
        if not args.skip_scrape and "scrape" not in entry:
            entry["scrape"] = scrape_domain(domain)
            write_json(checkpoint_file, cache)
        scrape = entry.get("scrape") or {"text": "", "status": "skipped"}
        row = next(
            (
                item
                for item in rows
                if normalize_domain(item.get("website") or item.get("Website") or "") == domain
            ),
            {},
        )
        if "lead_info" not in entry:
            user = fill_prompt(
                lead_prompt,
                {
                    "company_name": row.get("company_name") or row.get("Company") or domain,
                    "domain": domain,
                    "industry": row.get("industry") or row.get("Industry") or "Not stated",
                    "company_size": row.get("company_size") or row.get("Employees") or "Not stated",
                    "company_products_services": row.get("products") or "Not stated",
                    "company_description": row.get("description") or "Not stated",
                    "company_seo_description": row.get("seo_description") or "Not stated",
                    "websiteContent": scrape.get("text") or "Not stated",
                },
            )
            try:
                entry["lead_info"] = openrouter_json(lead_prompt, user)
            except Exception as exc:  # noqa: BLE001
                entry["lead_info_error"] = redact(str(exc))
            write_json(checkpoint_file, cache)
        if "score" not in entry and "lead_info" in entry:
            user = fill_prompt(
                score_prompt,
                {
                    "client_name": str(client_info.get("name") or args.client),
                    "client_offer_summary": str(offer.get("summary") or ""),
                    "company_name": row.get("company_name") or row.get("Company") or domain,
                    "domain": domain,
                    "lead_info": json.dumps(entry["lead_info"]),
                    "icp_summary": icp_summary(client),
                    "min_acv_usd": str((client.get("icp") or {}).get("min_acv_usd")),
                    "hard_excludes_with_codes": hard_excludes_text(client),
                    "soft_flags": soft_flags_text(client),
                },
            )
            try:
                entry["score"] = openrouter_json(score_prompt, user)
            except Exception as exc:  # noqa: BLE001
                entry["score_error"] = redact(str(exc))
            write_json(checkpoint_file, cache)
        label = (entry.get("score") or {}).get("label")
        if label in {"GOOD", "MAYBE"} and "variables" not in entry:
            user = fill_prompt(
                vars_prompt,
                {
                    "lead_info": json.dumps(entry.get("lead_info") or {}),
                    "buyer_title": row.get("title") or row.get("Title") or "",
                    "angle_slot": "1",
                    "approved_examples": "None yet. Follow the rules.",
                },
            )
            try:
                entry["variables"] = openrouter_json(vars_prompt, user)
            except Exception as exc:  # noqa: BLE001
                entry["variables_error"] = redact(str(exc))
            write_json(checkpoint_file, cache)
        print(f"{domain}: scrape={scrape.get('status')} score={label or 'pending'}")

    write_json(out_dir / "enrichment.json", cache)
    print(f"Wrote {out_dir / 'enrichment.json'}")


if __name__ == "__main__":
    main()

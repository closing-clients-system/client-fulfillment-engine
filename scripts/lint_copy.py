#!/usr/bin/env python3
"""Lint client copy and render a 30-lead QA preview."""

from __future__ import annotations

import argparse
import csv
import random
import re
from pathlib import Path

from _common import load_client_yaml, require_client

EM_DASH = "\u2014"
EN_DASH = "\u2013"
BANNED_CTAS = (
    "quick call",
    "a few minutes",
    "short call",
    "quick chat",
)
BANNED_HOUSE = (
    "outbound",
    "cold email",
    "sequences",
    "deliverability",
    "agency",
    "pipeline",
)
FIRST_WORD_BANS = ("hey", "hi", "hello")
VAR_RE = re.compile(r"\{\{\s*([^{}]+?)\s*\}\}")
SMARTLEAD_SPIN_RE = re.compile(r"(?<!\{)\{([^{}]+)\}(?!\})")
DOUBLE_SPIN_RE = re.compile(r"\{\{([^{}]+)\}\}")
ALLOWED_TAGS = {
    "firstname",
    "first_name",
    "firstName",
    "lastname",
    "last_name",
    "email",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Lint CCS campaign copy.")
    parser.add_argument("--client", help="Client slug")
    parser.add_argument("--copy", help="Copy file or directory")
    parser.add_argument("--leads", help="Optional CSV of leads for render QA")
    parser.add_argument("--sample-size", type=int, default=30)
    return parser.parse_args()


def collect_copy_files(client_root: Path | None, copy_arg: str | None) -> list[Path]:
    paths: list[Path] = []
    if copy_arg:
        target = Path(copy_arg)
        if target.is_file():
            return [target]
        if target.is_dir():
            paths.extend(sorted(target.rglob("*.md")))
            return paths
        raise SystemExit(f"Copy path not found: {copy_arg}")
    if client_root is None:
        raise SystemExit("Pass --client or --copy")
    for folder in (client_root / "04-copy" / "locked", client_root / "04-copy" / "variants"):
        if folder.exists():
            paths.extend(sorted(folder.glob("*.md")))
    return paths


def extract_bodies(text: str) -> list[str]:
    fences = re.findall(r"```(?:\w+)?\n(.*?)```", text, flags=re.S)
    if fences:
        return [block.strip() for block in fences if block.strip()]
    return [text.strip()]


def collapse_spintax(body: str) -> str:
    collapsed = VAR_RE.sub(
        lambda match: match.group(1).split("|")[0] if "|" in match.group(1) else match.group(0),
        body,
    )
    collapsed = SMARTLEAD_SPIN_RE.sub(
        lambda match: match.group(1).split("|")[0] if "|" in match.group(1) else match.group(0),
        collapsed,
    )
    return collapsed


def unbalanced_spintax(body: str) -> list[str]:
    issues = []
    if body.count("{") != body.count("}"):
        issues.append("unbalanced curly braces in spintax")
    if body.count("{{") != body.count("}}"):
        issues.append("unbalanced double braces")
    for match in SMARTLEAD_SPIN_RE.finditer(body):
        inner = match.group(1)
        if "|" not in inner and not inner.startswith("{"):
            continue
        if inner.count("|") < 1:
            issues.append(f"spintax missing options: {{{inner}}}")
    return issues


def lint_body(body: str, banned_phrases: list[str], is_step2: bool) -> list[str]:
    issues: list[str] = []
    if EM_DASH in body or EN_DASH in body:
        issues.append("contains an em dash or en dash")
    lowered = body.lower()
    for phrase in BANNED_CTAS:
        if phrase in lowered:
            issues.append(f'banned CTA: "{phrase}"')
    for phrase in banned_phrases:
        if phrase and phrase.lower() in lowered:
            issues.append(f'banned phrase: "{phrase}"')
    for phrase in BANNED_HOUSE:
        if re.search(rf"\b{re.escape(phrase)}\b", lowered):
            issues.append(f'house banned word: "{phrase}"')
    if "{{companyName}}" in body or "{{company_name}}" in body:
        issues.append("uses companyName variable")
    first_line = next((line.strip() for line in body.splitlines() if line.strip()), "")
    first_word = re.split(r"[\s,]+", first_line, maxsplit=1)[0].lower().strip(",")
    if not is_step2 and first_word in FIRST_WORD_BANS:
        issues.append(f'step 1 starts with "{first_word}"')
    questions = collapse_spintax(body).count("?")
    if not is_step2 and questions > 1:
        issues.append(f"more than one question ({questions})")
    issues.extend(unbalanced_spintax(body))
    for match in VAR_RE.finditer(body):
        name = match.group(1).strip()
        if "|" in name:
            continue
        key = name.lower()
        if key in {item.lower() for item in ALLOWED_TAGS}:
            continue
        if key.startswith("custom_"):
            continue
        issues.append(f"unresolved or unknown variable: {{{{{name}}}}}")
    return issues


def find_leads(client_root: Path | None, leads_arg: str | None) -> list[dict[str, str]]:
    candidates = []
    if leads_arg:
        candidates.append(Path(leads_arg))
    if client_root:
        candidates.extend(
            [
                client_root / "sample" / "send-ready.csv",
                client_root / "output" / "send-ready.csv",
                client_root / "data" / "send-ready.csv",
            ]
        )
    for path in candidates:
        if path.exists():
            with path.open(newline="", encoding="utf-8-sig") as handle:
                return list(csv.DictReader(handle))
    return []


def render(body: str, lead: dict[str, str]) -> str:
    rendered = body
    first = lead.get("first_name") or lead.get("firstName") or lead.get("First Name") or "Alex"
    replacements = {
        "firstName": first,
        "first_name": first,
        "FirstName": first,
    }
    for key, value in lead.items():
        replacements[key] = value
        replacements[f"custom_{key}"] = value
    def repl(match: re.Match[str]) -> str:
        name = match.group(1).strip()
        if "|" in name:
            options = [part.strip() for part in name.split("|") if part.strip() and part.strip().lower() != "random"]
            return options[0] if options else match.group(0)
        return replacements.get(name) or replacements.get(name.lower()) or match.group(0)

    rendered = VAR_RE.sub(repl, rendered)
    rendered = SMARTLEAD_SPIN_RE.sub(
        lambda match: match.group(1).split("|")[0] if "|" in match.group(1) else match.group(0),
        rendered,
    )
    return rendered


def main() -> None:
    args = parse_args()
    client_root = require_client(args.client) if args.client else None
    banned: list[str] = []
    if args.client:
        client = load_client_yaml(args.client)
        banned = list((client.get("voice") or {}).get("banned_phrases") or [])
    files = collect_copy_files(client_root, args.copy)
    if not files:
        raise SystemExit("No copy files found")

    all_issues = 0
    bodies: list[tuple[Path, str, bool]] = []
    for path in files:
        text = path.read_text(encoding="utf-8")
        is_step2 = "step2" in path.name.lower()
        for body in extract_bodies(text):
            issues = lint_body(body, banned, is_step2)
            bodies.append((path, body, is_step2))
            if issues:
                all_issues += len(issues)
                print(f"FAIL {path}:")
                for issue in issues:
                    print(f"  - {issue}")
            else:
                print(f"OK   {path}")

    leads = find_leads(client_root, args.leads)
    print("")
    print(f"Render QA preview ({min(args.sample_size, max(len(leads), 1))} leads)")
    sample = leads[:]
    random.Random(12).shuffle(sample)
    if not sample:
        sample = [{"first_name": "Marcus"}]
    sample = sample[: args.sample_size]
    preview_body = next((body for _, body, step2 in bodies if not step2), bodies[0][1])
    blanks = 0
    for index, lead in enumerate(sample, start=1):
        rendered = render(preview_body, lead)
        leftover = VAR_RE.findall(rendered)
        leftover = [item for item in leftover if "|" not in item]
        if leftover:
            blanks += 1
        print(f"--- lead {index}: {lead.get('first_name') or lead.get('firstName') or 'Alex'} ---")
        print(rendered)
        print("")
        if leftover:
            print(f"  unresolved after render: {leftover}")
    if blanks:
        all_issues += blanks
        print(f"Render QA found {blanks} leads with unresolved variables.")
    else:
        print("Render QA: no unresolved variables in the preview.")

    if all_issues:
        raise SystemExit(1)
    print("Copy lint passed.")


if __name__ == "__main__":
    main()

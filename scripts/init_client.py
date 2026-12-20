#!/usr/bin/env python3
"""Scaffold a new clients/<slug>/ workspace from templates/."""

from __future__ import annotations

import argparse
import shutil
from datetime import date
from pathlib import Path

from _common import CLIENTS_DIR, TEMPLATES_DIR, client_dir

STAGE_DIRS = (
    "01-onboarding",
    "02-research",
    "03-lists",
    "04-copy/variants",
    "04-copy/locked",
    "05-campaigns",
    "06-reports",
    "data",
    "output",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create a CCS client workspace.")
    parser.add_argument("--slug", required=True, help="Client folder slug, e.g. acme-packaging")
    parser.add_argument("--name", default="", help="Human client name")
    parser.add_argument("--dry-run", action="store_true", help="Print planned files and exit")
    return parser.parse_args()


def planned_paths(slug: str) -> list[Path]:
    root = client_dir(slug)
    paths = [root / name for name in STAGE_DIRS]
    paths.extend(
        [
            root / "client.yaml",
            root / "profile.md",
            root / "approvals.md",
            root / "STATUS.md",
            root / "01-onboarding" / "intake.md",
            root / "01-onboarding" / "case-studies.md",
            root / "05-campaigns" / "campaign-vault.md",
            root / "06-reports" / "weekly-report.md",
        ]
    )
    return paths


def fill(text: str, slug: str, name: str) -> str:
    today = date.today().isoformat()
    display = name or slug.replace("-", " ").title()
    return (
        text.replace("<client-slug>", slug)
        .replace("<Client Name>", display)
        .replace("<domain.example>", f"{slug}.example")
        .replace("<YYYY-MM-DD>", today)
        .replace("<domain>", f"{slug}.example")
    )


def write_status(path: Path, slug: str, name: str) -> None:
    display = name or slug
    path.write_text(
        "\n".join(
            [
                f"# Status: {display}",
                "",
                "- Stage: 1. Client onboarding",
                "- Open gates: A",
                "- Next action: complete intake and write client.yaml and profile.md",
                "",
                "## Log",
                f"- {date.today().isoformat()}: workspace created",
                "",
            ]
        ),
        encoding="utf-8",
    )


def main() -> None:
    args = parse_args()
    slug = args.slug.strip().lower()
    if not slug or any(ch in slug for ch in " /\\"):
        raise SystemExit("Slug must be a simple folder name.")
    root = client_dir(slug)
    paths = planned_paths(slug)
    if args.dry_run:
        print(f"Dry run: would scaffold clients/{slug}/")
        for path in paths:
            print(f"  {path.relative_to(CLIENTS_DIR.parent)}")
        return
    if root.exists():
        raise SystemExit(f"clients/{slug}/ already exists")
    for folder in STAGE_DIRS:
        (root / folder).mkdir(parents=True, exist_ok=True)
    mapping = {
        "client.yaml": root / "client.yaml",
        "profile.md": root / "profile.md",
        "approvals.md": root / "approvals.md",
        "weekly-report.md": root / "06-reports" / "weekly-report.md",
        "campaign-vault.md": root / "05-campaigns" / "campaign-vault.md",
    }
    for template_name, dest in mapping.items():
        src = TEMPLATES_DIR / template_name
        dest.write_text(fill(src.read_text(encoding="utf-8"), slug, args.name), encoding="utf-8")
    write_status(root / "STATUS.md", slug, args.name)
    (root / "01-onboarding" / "intake.md").write_text(
        f"# Intake: {args.name or slug}\n\nSource:\n\n- Not set yet\n",
        encoding="utf-8",
    )
    (root / "01-onboarding" / "case-studies.md").write_text(
        f"# Case studies: {args.name or slug}\n\nNot set yet.\n",
        encoding="utf-8",
    )
    shutil.copyfile(TEMPLATES_DIR / "profile.md", root / "profile.md")
    (root / "profile.md").write_text(
        fill((TEMPLATES_DIR / "profile.md").read_text(encoding="utf-8"), slug, args.name),
        encoding="utf-8",
    )
    print(f"Created clients/{slug}/")


if __name__ == "__main__":
    main()

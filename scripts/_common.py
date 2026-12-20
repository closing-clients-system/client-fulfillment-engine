"""Shared helpers for the CCS client fulfillment engine."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parent.parent
CLIENTS_DIR = REPO_ROOT / "clients"
TEMPLATES_DIR = REPO_ROOT / "templates"
PROMPTS_DIR = REPO_ROOT / "prompts"

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
DEFAULT_MODEL = "deepseek/deepseek-v4-flash"

SECRET_ENV_NAMES = (
    "OPENROUTER_API_KEY",
    "OPENAI_API_KEY",
    "SMARTLEAD_API_KEY",
    "PLUSVIBE_API_KEY",
    "INSTANTLY_API_KEY",
)

FORBIDDEN_SEQUENCER_PATH_BITS = (
    "/status",
    "/activate",
    "/start",
    "/pause",
    "/resume",
    "/launch",
    "email-account",
    "email_account",
    "emailaccount",
    "/inbox",
    "attach-email",
    "add-email-account",
)


def load_env(client_slug: str | None = None) -> None:
    load_dotenv(REPO_ROOT / ".env")
    if client_slug:
        creds = client_dir(client_slug) / "credentials.env"
        if creds.exists():
            load_dotenv(creds, override=True)


def client_dir(slug: str) -> Path:
    return CLIENTS_DIR / slug


def require_client(slug: str) -> Path:
    path = client_dir(slug)
    if not path.is_dir():
        raise SystemExit(f"Client folder not found: clients/{slug}/")
    return path


def load_client_yaml(slug: str) -> dict[str, Any]:
    path = require_client(slug) / "client.yaml"
    if not path.exists():
        raise SystemExit(f"Missing clients/{slug}/client.yaml")
    with path.open(encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data, dict):
        raise SystemExit(f"Invalid YAML in clients/{slug}/client.yaml")
    return data


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def redact(value: str) -> str:
    redacted = value
    for name in SECRET_ENV_NAMES:
        secret = os.getenv(name) or ""
        if secret:
            redacted = redacted.replace(secret, "[redacted]")
    redacted = re.sub(r"(api_key=)[^&\s]+", r"\1[redacted]", redacted, flags=re.I)
    redacted = re.sub(r"(Bearer\s+)\S+", r"\1[redacted]", redacted, flags=re.I)
    return redacted


def env_or_empty(name: str) -> str:
    return (os.getenv(name) or "").strip()


def draft_only_enabled() -> bool:
    value = (os.getenv("DRAFT_ONLY") or "true").strip().lower()
    return value not in {"0", "false", "no", "off"}


def assert_safe_sequencer_call(method: str, url: str) -> None:
    lowered = url.lower()
    method_u = method.upper()
    if method_u in {"GET", "HEAD"}:
        return
    for bit in FORBIDDEN_SEQUENCER_PATH_BITS:
        if bit in lowered:
            raise SystemExit(
                f"Refusing unsafe sequencer call {method_u} {redact(url)}. "
                "Campaigns stay drafts. Inboxes are never touched."
            )


def normalize_domain(value: str) -> str:
    text = (value or "").strip().lower()
    text = re.sub(r"^https?://", "", text)
    text = text.split("/")[0]
    text = text.split("?")[0]
    if text.startswith("www."):
        text = text[4:]
    return text.strip(".")


def email_domain(email: str) -> str:
    email = (email or "").strip().lower()
    if "@" not in email:
        return ""
    return normalize_domain(email.split("@", 1)[1])

#!/usr/bin/env python3
"""Read-only DNSBL checker for sending domains."""

from __future__ import annotations

import argparse
import json
import socket
import subprocess
from datetime import date

from _common import normalize_domain, require_client, write_json

DOMAIN_LISTS = (
    ("spamhaus_dbl", "dbl.spamhaus.org"),
    ("surbl", "multi.surbl.org"),
    ("uribl", "multi.uribl.com"),
)
IP_LISTS = (
    ("spamhaus_zen", "zen.spamhaus.org"),
    ("spamcop", "bl.spamcop.net"),
    ("barracuda", "b.barracudacentral.org"),
)
SPAMHAUS_BLOCKED = "127.255.255.254"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Check sending domains against DNS blacklists.")
    parser.add_argument("--client", help="Client slug")
    parser.add_argument("--domains", nargs="+", help="Sending domains to check")
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def dig_short(name: str, rtype: str = "A") -> tuple[str, list[str]]:
    try:
        result = subprocess.run(
            ["dig", "+short", rtype, name],
            check=False,
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.TimeoutExpired):
        return "error", []
    if result.returncode != 0:
        return "error", []
    answers = [line.strip() for line in result.stdout.splitlines() if line.strip()]
    if not answers:
        return "nxdomain", []
    return "ok", answers


def reverse_ipv4(ip: str) -> str:
    parts = ip.split(".")
    if len(parts) != 4:
        return ""
    return ".".join(reversed(parts))


def mx_ipv4s(domain: str) -> list[str]:
    status, hosts = dig_short(domain, "MX")
    if status != "ok":
        return []
    ips: list[str] = []
    for host_line in hosts:
        host = host_line.split()[-1].rstrip(".")
        try:
            infos = socket.getaddrinfo(host, None, socket.AF_INET)
        except socket.gaierror:
            continue
        for info in infos:
            ip = info[4][0]
            if ip not in ips:
                ips.append(ip)
    return ips


def interpret(list_name: str, status: str, answers: list[str]) -> str:
    if status == "error":
        return "UNKNOWN"
    if status == "nxdomain" or not answers:
        return "CLEAN"
    for answer in answers:
        ip = answer.split()[-1]
        if ip == SPAMHAUS_BLOCKED and "spamhaus" in list_name:
            return "UNKNOWN"
        if ip.startswith("127."):
            return "LISTED"
    return "UNKNOWN"


def check_domain(domain: str) -> dict:
    findings = []
    for list_name, zone in DOMAIN_LISTS:
        query = f"{domain}.{zone}"
        status, answers = dig_short(query, "A")
        findings.append(
            {
                "list": list_name,
                "query": query,
                "result": interpret(list_name, status, answers),
                "answers": answers,
            }
        )
    for ip in mx_ipv4s(domain):
        reversed_ip = reverse_ipv4(ip)
        if not reversed_ip:
            continue
        for list_name, zone in IP_LISTS:
            query = f"{reversed_ip}.{zone}"
            status, answers = dig_short(query, "A")
            findings.append(
                {
                    "list": list_name,
                    "query": query,
                    "mx_ip": ip,
                    "result": interpret(list_name, status, answers),
                    "answers": answers,
                }
            )
    listed = [item["list"] for item in findings if item["result"] == "LISTED"]
    unknown = [item["list"] for item in findings if item["result"] == "UNKNOWN"]
    overall = "LISTED" if listed else ("UNKNOWN" if unknown else "CLEAN")
    return {"domain": domain, "overall": overall, "listed": listed, "unknown": unknown, "findings": findings}


def main() -> None:
    args = parse_args()
    domains = [normalize_domain(item) for item in (args.domains or []) if normalize_domain(item)]
    root = require_client(args.client) if args.client else None
    if not domains and root:
        yaml_domain = ""
        client_yaml = root / "client.yaml"
        if client_yaml.exists():
            for line in client_yaml.read_text(encoding="utf-8").splitlines():
                if line.strip().startswith("domain:"):
                    yaml_domain = normalize_domain(line.split(":", 1)[1])
                    break
        if yaml_domain:
            domains = [yaml_domain]
    if not domains:
        raise SystemExit("Pass --domains or --client with a domain in client.yaml")

    if args.dry_run:
        print("Dry run DNSBL check. No DNS queries will be sent.")
        for domain in domains:
            print(f"Would check {domain} on Spamhaus DBL, SURBL, URIBL, Spamhaus ZEN, SpamCop, Barracuda")
        return

    report = {
        "date": date.today().isoformat(),
        "domains": [check_domain(domain) for domain in domains],
        "note": "Read-only DNS lookups. No DNS, inbox, or campaign settings were changed.",
    }
    print(json.dumps(report, indent=2))
    if root:
        snapshot = root / "output" / f"blacklist-{date.today().isoformat()}.json"
        write_json(snapshot, report)
        print(f"Wrote {snapshot}")


if __name__ == "__main__":
    main()

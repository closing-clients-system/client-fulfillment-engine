# Closing Clients System (CCS) Client Fulfillment Engine

This repository is a plug-and-play B2B cold-email fulfillment engine for CCS students. It takes one agency client from intake to a loaded **draft** campaign, then pulls weekly performance without the student having to remember the steps.

Each client lives in `clients/<client-slug>/`. Shared rules, templates, prompts, and scripts live at the repo root. The synthetic example client is `clients/example-redwood-automation/` (Redwood Industrial Automation, founder Dana Whitfield, domain `redwoodautomation.example`).

Reply handling after a positive reply belongs in a separate reply workflow. Inbox purchases, DNS, and warmup configuration are outside this engine. This engine only **reads** deliverability health.

## 5-minute setup

1. Clone the repo and create a virtualenv:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

2. Put keys in `.env`. Never commit `.env`. Per-client overrides go in `clients/<slug>/credentials.env`.

3. Scaffold a client:

```bash
python scripts/init_client.py --slug acme-packaging --name "Acme Packaging"
```

4. Open `clients/acme-packaging/` and follow `STATUS.md` plus the stage playbooks in `stages/`.

5. Hand the repo to an AI agent with this one-line prompt:

```
Read AGENTS.md and fulfill the next incomplete stage for client <slug>, stopping at every approval gate A through F, and never activating campaigns or touching inboxes.
```

## Multi-client folder model

```
clients/<client-slug>/
  client.yaml
  profile.md
  STATUS.md
  approvals.md
  01-onboarding/
  02-research/
  03-lists/<batch-id>/
  04-copy/
  05-campaigns/<campaign-id>/
  06-reports/
  data/          # local CSVs, gitignored
  output/        # local run output, gitignored
```

Scripts take `--client <slug>` and refuse to run if `clients/<slug>/` does not exist. Never write one client's ICP, copy, or list into another client's folder.

## The 6-stage lifecycle

| Stage | What happens | Gate |
|---|---|---|
| 1. Client onboarding | Intake, profile, ICP, hard excludes, case studies | **A.** Client confirms profile, ICP, and excludes |
| 2. Research and offer | Buyer pains, competitors, cold-traffic offer diagnosis | **B.** Student, then client, agree the wedge and angles |
| 3. List and enrichment | AI Ark list, clean, scrape, `lead_info`, ICP score, custom variables | **C.** Student approves the scored list and 30 rendered samples |
| 4. Copy and approval | 2-step copy, one variant at a time, then lock | **D.** Client approves locked copy |
| 5. Draft upload and deliverability | Load copy and list as a **draft**. Read-only warmup, stats, blacklist checks | **E.** Student reviews readback. Client or student activates by hand |
| 6. Performance and reporting | Read-only stats, winners, next batch, weekly report | **F.** Student approves the report and next-batch plan |

Silence is not approval. Approval is for an exact version. Any change after approval reopens the gate.

## Scripts

| Script | Purpose |
|---|---|
| `scripts/init_client.py` | Scaffold `clients/<slug>/` from `templates/` |
| `scripts/clean_ai_ark.py` | Drop blank emails, within-CSV duplicates, and true secure email gateways |
| `scripts/enrich_client_list.py` | Website scrape, OpenRouter `lead_info`, ICP scoring, custom variables |
| `scripts/lint_copy.py` | Copy linter plus 30-lead render QA preview |
| `scripts/upload_draft.py` | Draft-only campaign upload for Smartlead, PlusVibe, and Instantly |
| `scripts/check_blacklists.py` | Read-only DNSBL check for sending domains |
| `scripts/pull_performance.py` | Read-only stats and warmup pull, plus weekly report |

Useful flags: `--dry-run`, `--limit 5`, `--skip-mx`, `--client <slug>`.

## Hard rules

- Campaigns are created paused as drafts with **no inboxes attached**. Never activate, pause, or launch a campaign. Never attach, remove, copy, retag, or touch inboxes.
- Warmup and campaign stat pulls are read-only GET calls.
- Never dedupe a list against past campaigns. Only drop true duplicate emails within the current CSV, blank emails, and true secure email gateways.
- Bulk LLM steps use OpenRouter, default model `deepseek/deepseek-v4-flash`, reasoning off, JSON mode.
- Copy is spoken coworker tone, readable on first pass, 2-step sequence, one variant at a time, 30-lead render QA before upload.
- Never commit prospect CSVs, API keys, or real contact data.

## Example client

Walk `clients/example-redwood-automation/` to see a finished synthetic workspace: profile, research, list run report, locked copy, upload plan, approvals, and a weekly report.

## Stage playbooks

- [Stage 1: Client onboarding](stages/01-client-onboarding.md)
- [Stage 2: Research and offer](stages/02-research-and-offer.md)
- [Stage 3: List and enrichment](stages/03-list-and-enrichment.md)
- [Stage 4: Copy and frameworks](stages/04-copy-and-frameworks.md)
- [Stage 5: Sequencer and deliverability](stages/05-sequencer-and-deliverability.md)
- [Stage 6: Performance and reporting](stages/06-performance-and-reporting.md)

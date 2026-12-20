# CCS Client Fulfillment Engine: Agent Runbook

You are fulfilling B2B cold-email campaigns for Closing Clients System (CCS) students. Follow this runbook exactly. Shared rules live at the repo root. Each client lives only in `clients/<client-slug>/`.

`CLAUDE.md` is an identical copy of this file.

## One-line start

Read this file, resolve `--client <slug>`, inspect `clients/<slug>/STATUS.md`, and run the next incomplete stage. Stop at every approval gate. Never activate campaigns or touch inboxes.

## Lifecycle (do not skip or reorder)

1. **Client onboarding.** Intake, `client.yaml`, `profile.md`, ICP, hard excludes, case studies. Gate A: client confirms profile, ICP, and excludes.
2. **Research and offer.** Buyer pains in the prospects' own words, competitor positioning, cold-traffic offer diagnosis. Gate B: student, then client, agree the wedge offer and angles.
3. **List and enrichment.** AI Ark list, clean, scrape, `lead_info`, client ICP scoring, custom variables, 30-lead render QA. Gate C: student approves the scored list and 30 rendered samples.
4. **Copy and approval.** 2-step copy, one variant at a time, then lock. Gate D: client approves locked copy.
5. **Draft upload and deliverability.** Load approved copy and list as a draft. Read-only warmup, stats, and blacklist checks. Gate E: student reviews readback. Client or student activates by hand.
6. **Performance and reporting.** Read-only stats, winning angles, next batch, weekly report. Gate F: student approves the report and next-batch plan before it goes to the client.

Playbooks: `stages/01-client-onboarding.md` through `stages/06-performance-and-reporting.md`.

## Approval gates A-F

Record every approval in `clients/<slug>/approvals.md` with item, exact version, approver, date, and notes.

| Gate | What is approved | Who approves |
|---|---|---|
| A | Client profile, ICP, hard excludes, case studies | Client |
| B | Wedge offer and campaign angles | Student, then client |
| C | Scored list and 30 rendered variable samples | Student |
| D | Locked copy (step 1 variants and step 2) | Client |
| E | Draft campaign readback | Student. Activation is done by hand by the client or student |
| F | Weekly report and next-batch plan | Student, before it goes to the client |

Rules:

- Approval is for an exact version. Any change after approval reopens the gate.
- Never treat silence, a thumbs-up on something else, or an old approval as approval of a new version.
- Nothing is uploaded until Gate C and Gate D are approved.

## Hard rules (zero exceptions)

1. **Draft-only sequencer uploads.** Campaigns are always created and uploaded paused as drafts with **no inboxes attached**. Never activate, pause, start, launch, resume, or change the status, schedule, or limits of a campaign.
2. **Never touch inboxes.** Never attach, remove, copy, retag, or otherwise touch sending inboxes or email accounts in Smartlead, PlusVibe, or Instantly.
3. **Read-only monitoring.** Warmup score pulls and campaign stat pulls are strictly read-only GET calls. Never change warmup settings.
4. **Never send email or a reply.**
5. **Never change DNS, domains, or mailbox settings.**
6. **Never dedupe against past campaigns**, other batches, workspace lead lists, or master lists. Only drop true duplicate emails within the current CSV, plus blank emails and true secure email gateways (Mimecast, Proofpoint, Barracuda, Cisco IronPort, Sophos, and similar).
7. **Never print, log, or commit API keys, tokens, webhook URLs, or prospect contact data.**
8. **Never invent** ICP details, quotes, stats, case-study numbers, or customer names.
9. **Never skip or reorder enrichment steps** without the student's OK.
10. **Paid scraping or paid exports** only with the student's OK.
11. **No em dashes** in any copy a prospect or client reads.

If a sequencer API would require activating a campaign or attaching inboxes to finish a load, stop and report. Do not work around the safety rule.

## LLM defaults

All bulk LLM steps (`lead_info`, client ICP scoring, custom variables) use:

- Provider: OpenRouter
- Env: `OPENROUTER_API_KEY`
- Endpoint: `https://openrouter.ai/api/v1/chat/completions`
- Default model: `deepseek/deepseek-v4-flash`
- Reasoning: off (`"reasoning": {"enabled": false}`)
- JSON mode where structured output is needed (`response_format: {"type": "json_object"}`)
- Temperature: `0.2`

Prompts: `prompts/lead_info.md`, `prompts/client_icp_score.md`, `prompts/custom_variables.md`.

If OpenRouter returns an auth or quota error, stop and report. Do not switch providers silently. Use OpenAI only if the student chooses it.

## Copy rules

- Spoken coworker tone. If you would not say the line out loud to a coworker, cut it.
- Write for a baby boomer or Gen X business owner. Every line must make sense on first read.
- No vendor phrasing. Do not position the client as a lead or meeting vendor.
- No "quick call", "a few minutes", "short call", or "quick chat".
- No em dashes. Use periods, commas, and "and".
- Exactly 2 steps. Step 2 is a one-line bump on the same thread, empty subject, about 2 days later: `{{firstName}} - [bump]`.
- Review one variant at a time: the template, then the same email filled in for a real lead.
- After lock, run 30-lead render QA with `scripts/lint_copy.py` before upload.
- Custom variables in the body use the `custom_` prefix, for example `{{custom_whotheysellto}}`.
- Subject line is the first-name tag. First line is the first name, a comma, a line break, then the body. No "Hey", "Hi", or "Hello" at the start of step 1.
- Max one question per email. No `{{companyName}}`. Say "you" or "your team".
- Only results the client stated. Never write "free" unless the client asks.

## Client resolution

- Always take `--client <slug>` and resolve paths from `clients/<slug>/`.
- Refuse to run if the slug folder does not exist.
- Per-client secrets: `clients/<slug>/credentials.env` overrides root `.env`. Never print keys.
- Per-client fit rules live in that client's `client.yaml`. Never apply one client's ICP or excludes to another.
- Saved scrapes and `lead_info` can be reused across batches for the same domain. Reuse never removes a lead.

## Stage commands

### Stage 1

```bash
python scripts/init_client.py --slug <slug> --name "<Client Name>"
```

Fill intake, `client.yaml`, `profile.md`, case studies. Stop for Gate A.

### Stage 2

Write `02-research/buyer-pains.md`, `competitors.md`, and `offer-diagnosis.md`. Stop for Gate B.

### Stage 3

```bash
python scripts/clean_ai_ark.py --client <slug> --input clients/<slug>/data/ai-ark-export.csv --skip-mx
python scripts/clean_ai_ark.py --client <slug> --input clients/<slug>/data/ai-ark-export.csv
python scripts/enrich_client_list.py --client <slug> --limit 5 --dry-run
python scripts/enrich_client_list.py --client <slug> --limit 5
python scripts/enrich_client_list.py --client <slug>
python scripts/lint_copy.py --client <slug>
```

Follow `stages/03-list-and-enrichment.md` in order. Stop for Gate C.

### Stage 4

Write variants one at a time under `04-copy/variants/`. Lock approved copy under `04-copy/locked/`. Run `scripts/lint_copy.py`. Stop for Gate D.

### Stage 5

```bash
python scripts/upload_draft.py --client <slug> --dry-run
python scripts/upload_draft.py --client <slug>
python scripts/check_blacklists.py --client <slug> --dry-run
python scripts/check_blacklists.py --client <slug> --domains example.com
```

Verify Instantly v2 endpoints against current Instantly docs before live Instantly use. After load, read back status, steps, variants, and lead counts. Confirm draft or paused status and that no inboxes are attached. Stop for Gate E.

### Stage 6

```bash
python scripts/pull_performance.py --client <slug> --dry-run
python scripts/pull_performance.py --client <slug>
```

Write `06-reports/<YYYY-MM-DD>-weekly.md`. Stop for Gate F. Never send the report yourself.

## Example client

`clients/example-redwood-automation/` is a complete synthetic workspace for Redwood Industrial Automation. Use it as the reference shape. Do not copy its ICP onto a real client.

## Done means

- The current gate is recorded or you have stopped and asked for approval.
- No campaign was activated.
- No inbox was touched.
- No prospect CSV or secret was committed.
- `STATUS.md` names the current stage, open gates, and next action.

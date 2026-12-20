# Stage 5: Sequencer Draft Upload and Deliverability

**CCS Client Fulfillment Engine.** How to create a campaign and load approved copy and leads into Smartlead, PlusVibe or Instantly as a draft, verify it by reading it back, and check deliverability health without changing anything.

---

## 1. Hard rules

1. **NEVER activate a campaign.** Never set status ACTIVE, START, launch or resume. Create and load as DRAFT or PAUSED, then stop.
2. **NEVER attach, remove, touch or retag sending inboxes or email accounts.** Leave sending accounts empty. The client or student adds inboxes by hand.
3. **Never change schedule, sending limits, tracking or status** on an existing campaign unless the student asks for that exact change.
4. **Never send email.**
5. **Never print, log or commit API keys.** Keys come from `clients/<slug>/credentials.env` or root `.env`.
6. Load only after Gate C (list) and Gate D (locked copy) are approved.
7. Warmup, stats and blacklist checks are **read-only**.

## 2. Before upload

- Confirm the sequencer in `client.yaml`.
- Pull the live blocklist from the sequencer (GET only) and remove blocklisted leads if not already done.
- Confirm `send-ready.csv` has every variable the copy uses and no blank values in those columns.
- Convert bodies to the sequencer's format: HTML with `<br>` or `<p>` line breaks where the sequencer stores HTML, plain text where plain text is on. Spintax stays intact.
- Step 2 threads as a reply: empty subject.

Campaign name: `<Client Name> - <Angle> - <Batch date>`, for example `Redwood Industrial Automation - Downtime Assessment - Jan12`.

```bash
python scripts/upload_draft.py --client <slug> --dry-run
python scripts/upload_draft.py --client <slug>
```

## 3. Smartlead

- Base: `https://server.smartlead.ai/api/v1`
- Auth: `?api_key=$SMARTLEAD_API_KEY` as a **query parameter**, not a header. Never log full URLs, because they contain the key.
- Rate limit: 60 requests per 60 seconds. Back off on 429.

Draft flow:
1. `POST /campaigns/create` with `{"name": "<campaign name>", "client_id": <optional agency client id or null>}`. A new campaign is not active.
2. `POST /campaigns/{campaign_id}/sequences` with an array of steps:
   ```json
   [
     {"seq_number": 1, "seq_delay_details": {"delay_in_days": 0}, "variant_distribution_type": "MANUALLY_EQUAL",
      "variants": [{"subject": "{{first_name}}", "email_body": "<p>...</p>", "variant_label": "A"}]},
     {"seq_number": 2, "seq_delay_details": {"delay_in_days": 2},
      "variants": [{"subject": "", "email_body": "<p>{{first_name}} - Hey, just let me know if I can send a one-pager over.</p>", "variant_label": "A"}]}
   ]
   ```
3. `POST /campaigns/{campaign_id}/leads` with `lead_list` (batches of up to 100). Put variable columns in `custom_fields`. Set skip options so leads are not dropped for appearing in other campaigns, unless the student says otherwise.
4. Do not call any status endpoint. Do not add email accounts.
5. Read back: `GET /campaigns/{campaign_id}`, `GET /campaigns/{campaign_id}/sequences`, lead count. Confirm status is DRAFTED or PAUSED and no email accounts are attached.

Plain text on, and "send to leads behind a secure email gateway" off, if the settings endpoint exposes them and the student wants them set.

## 4. PlusVibe

- Base: `https://api.plusvibe.ai/api/v1`
- Auth: header `x-api-key: $PLUSVIBE_API_KEY`. Send a browser-like `User-Agent`, or Cloudflare may return 403. About 5 requests per second.
- Workspace: `$PLUSVIBE_WORKSPACE_ID`.

Draft flow:
1. `POST /campaign/add/campaign` with `{"workspace_id": "...", "camp_name": "..."}`.
2. `PATCH /campaign/update/campaign` with the full `sequences` array. A PATCH replaces the array, it is not a delta. Always send `first_wait_time` (default 60) and `var_sel_type: "R_ROBIN"`.
3. Settings when exposed: `send_as_txt = 1` (plain text on), `send_seg_email = 0` (do not send to leads behind a secure email gateway).
4. Upload leads with custom columns. Custom CSV columns become `{{custom_col}}` in the body. Do not name a column `custom_`.
5. Do not attach email accounts. Do not change status.
6. Read back campaign, sequences, lead count and status.

Spintax in PlusVibe needs the `random` keyword: `{{random|a|b|c}}`.

## 5. Instantly

- Base: `https://api.instantly.ai/api/v2`
- Auth: header `Authorization: Bearer $INSTANTLY_API_KEY`. Usually one key per client workspace.
- **Verify the v2 endpoints against Instantly's current API docs before going live.** Endpoint names below are the expected v2 shape.

Draft flow:
1. `POST /campaigns` with the campaign name and a 2-step `sequences` payload with variants. A new campaign starts as a draft.
2. `POST /leads` (or the bulk lead endpoint) with `campaign` id and `custom_variables`.
3. Do not call `POST /campaigns/{id}/activate`. Do not attach sending accounts.
4. Read back the campaign and confirm `status` is draft (0).

Spintax in Instantly: `{{option1|option2|option3}}`, no RANDOM keyword.

## 6. Readback and spot-check

After every load:
- Confirm campaign status is draft or paused.
- Confirm no sending accounts are attached.
- Confirm 2 steps, step 2 delay, and the variant count.
- Confirm uploaded, skipped, invalid and duplicate counts from the API.
- Spot-check custom variables on 10 random leads against `send-ready.csv`.
- Save `readback.json` and `upload-log.md` in `05-campaigns/<campaign-id>/`.

Report to the student: what was loaded, counts, and "Status is DRAFT. No inboxes attached. Ready for you or the client to add inboxes and activate by hand." Then stop (Gate E).

## 7. Campaign vault entry

Record for every campaign: name and id, client, offer and angle, copy version, variables and how they were made (model, prompt version, cost), funnel counts from raw to uploaded, settings, status. Later add sent, positive replies, meetings and meeting quality.

Template: `templates/campaign-vault.md`.

## 8. Read-only warmup and stats

- Read warmup scores and account stats only when asked, and report only what was asked (for example the cumulative warmup score).
- Never tag inboxes, mark them for replacement, pause them or change warmup settings.
- A warmup score alone does not prove delivery health. Look at bounces and sends too.

## 9. Domain blacklist check (DNS, read-only)

```bash
python scripts/check_blacklists.py --client <slug> --domains sending.example --dry-run
python scripts/check_blacklists.py --client <slug> --domains sending.example
```

List the sending domains in use for the client (read-only account list from the sequencer, or a list the student provides). Unique the domain after `@`.

Domain-based lists:
- `{domain}.dbl.spamhaus.org` (Spamhaus DBL)
- `{domain}.multi.surbl.org` (SURBL)
- `{domain}.multi.uribl.com` (URIBL)

MX IP-based lists (reverse the IPv4 octets of each MX host's A record):
- `{reversed-ip}.zen.spamhaus.org` (Spamhaus ZEN)
- `{reversed-ip}.bl.spamcop.net` (SpamCop)
- `{reversed-ip}.b.barracudacentral.org` (Barracuda)

Interpreting answers:
- NXDOMAIN means not listed.
- An A record in `127.0.0.0/8` means listed, **except** Spamhaus `127.255.255.254`, which means the query came through an open or public resolver and the result is blocked.
- If Spamhaus returns a blocked code, or a known listed test point does not resolve as listed, report Spamhaus as **UNKNOWN**, not clean.
- Never treat a lookup error as clean. Keep UNKNOWN and NOT CHECKED as separate states.

Save a dated JSON snapshot so the next check can show what changed. Report: domains checked, listed domains and which list, clean on reachable lists, and any UNKNOWN lists.

The check never changes DNS, domains, inboxes or campaigns.

## Gate E

The student reviews the readback. Activation is done by hand by the client or student. The agent stops.

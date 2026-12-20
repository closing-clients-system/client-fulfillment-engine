# Stage 3: List and Enrichment

**CCS Client Fulfillment Engine.** How to build, clean, scrape, profile, score and enrich a prospect list for one client, using that client's own ICP and fit rules.

Follow the steps in order. Do not skip, shrink or reorder a step (for example scraping only some sites, or building variables straight from data-provider descriptions) without the student's OK.

All LLM steps run on **OpenRouter, model `deepseek/deepseek-v4-flash`, reasoning off, JSON mode**, unless the student chooses OpenAI.

---

## 0. Batch folder

Create `clients/<slug>/03-lists/<batch-id>/` with subfolders `raw/`, `cleaned/`, `scrapes/`, `lead_info/`, `scored/`, `variables/`, `excluded/`.

`<batch-id>` is `<client-slug>-<YYYY-MM-DD>-<short-angle>`.

## 1. Build the AI Ark search URL from the client ICP

AI Ark is used through its web app. The agent builds a clickable people-search URL, the student opens it, checks the count, and exports the CSV.

Base: `https://app.ai-ark.com/search/people`

Parameter order:

```
?exclude_technologies=...&modality=UNSAVED&company_hq_include_location_region=...&contact_include_location_region=...&company_type_exclude=...&companies_include_keywords=...&current_job_include_job_title=...&exact_match=current_job_include_job_title%3AWORD&employee_size_custom=...
```

Fixed parameters (always present):

```
exclude_technologies=Outlook%5Emicrosoft+outlook%5Eoutlook+web+app
modality=UNSAVED
company_type_exclude=GOVERNMENT_AGENCY%5ENON_PROFIT%5EEDUCATIONAL
exact_match=current_job_include_job_title%3AWORD
```

From the client's `client.yaml`:

- `companies_include_keywords`: the client's `keywords_include`.
- `current_job_include_job_title`: decision-maker titles plus close variants (owner, founder, president, CEO, general manager, VP operations, plant manager, and so on).
- `employee_size_custom=MIN%3EMAX`: the client's headcount range.
- Location: the client's geography. Default US only or US + Canada if the client serves both.
- `exclude_industry`: only if the client asked to exclude industries. Never add industry exclusions automatically.

Encoding: space `+`, multi-value separator `^` becomes `%5E`, `::` becomes `%3A%3A`, `>` becomes `%3E`, `&` becomes `%26`.

If a directory exists for the client's niche (association members, exhibitor lists, certification registries, license databases), collect company domains from it and paste them into AI Ark company search to find contacts. Never invent domains.

Save the URL to `search-url.txt` and the export to `raw/` (local only, never committed).

## 2. Clean the export

```bash
python scripts/clean_ai_ark.py --client <slug> --input clients/<slug>/data/ai-ark-export.csv
```

Use a real CSV parser (RFC 4180). AI Ark exports contain quoted fields with embedded commas and newlines.

Remove ONLY:
1. Rows with a blank email.
2. Duplicate emails **within the current CSV**.
3. Blocklisted emails or domains (live blocklist pulled from the sequencer with GET only, plus any manual blocks).
4. Leads behind a **true secure email gateway (SEG)**: Mimecast, Proofpoint, Barracuda, Cisco IronPort, Sophos, Trend Micro, TitanHQ, Symantec and similar.

Keep:
- Leads on any other provider, including non-Google and non-Microsoft providers (Rackspace, Zoho, self-hosted and others).
- Leads with a blank email but a LinkedIn URL, in a separate file for LinkedIn outreach.
- Any LinkedIn Premium column, normalized to `linkedin_premium` = yes/no.

**Never dedupe against past campaigns, other batches, workspace lead lists or master lists.** Overlap with earlier campaigns is fine. Reusing saved scrapes, `lead_info` or scores for domains seen before is fine; dropping the lead because of overlap is not.

SEG check: resolve each domain's MX records and match the MX host against known gateway patterns. Move SEG rows to `excluded/` with code `seg`, and keep them in the master file for reference. Expect roughly 15 to 30% of a list to sit behind a SEG.

Use `--skip-mx` only for offline dry checks. A live clean must run the MX check.

Title filter: keep decision makers from the client's title list. Drop contacts whose function is clearly outside the decision (for example HR, IT or admin), unless the client says those roles buy.

Report counts: rows in, blank emails, within-CSV dupes, blocklist, SEG, title, rows out.

## 3. Scrape every website

```bash
python scripts/enrich_client_list.py --client <slug> --limit 5 --dry-run
python scripts/enrich_client_list.py --client <slug>
```

Scrape once per unique domain: the homepage plus up to 8 useful internal pages (about, products, services, industries, customers, case studies, capabilities). Skip blogs, careers, legal pages and files. Extract main text.

Fallback order:
1. HTTP fetch for every domain. Try https, https with www, http, http with www. Time out around 15 seconds per request.
2. If a site is failed or thin, retry once. Do not skip remaining sites.
3. Optional paid fallback only with the student's OK on spend.

Do not use Exa or Firecrawl.

Mark a company `ok` with at least 300 characters of text, otherwise `thin`. Mark parked domains and redirects to a different company. Save scrapes to `scrapes/` keyed by domain.

Normalize domains first: lowercase, strip protocol, `www.` and paths.

## 4. Build `lead_info`

One profile per company from the scrape plus the data-provider fields. It records what the company says about itself and does not judge fit. Store it and reuse it for every contact at that company.

Prompt: `prompts/lead_info.md`.

Model: OpenRouter `deepseek/deepseek-v4-flash`, reasoning off, JSON mode.

Aggregate the profile into a single `lead_info` column on the lead file.

## 5. Score fit against the client's ICP

Run once per company on `lead_info`, using the client's fit rules from `client.yaml`. Keep scoring loose: when the core checks pass and no hard exclude applies, label GOOD.

Prompt: `prompts/client_icp_score.md`.

Optional contact-level qualify: for contacts at GOOD or MAYBE companies, check that the person's title makes them the right contact (function and access to the decision beat seniority words). Return Yes or No.

Calibrate: hand-label 50 companies from the first batch, compare with model labels, and adjust the prompt. Keep prompt versions and change one thing at a time.

## 6. Cut the no's

Move BAD rows to `excluded/` with their codes and reasons. Back up first. Never hard-delete. MAYBE rows go to a review file for the student.

## 7. Generate custom AI variables

For keepers only, from `lead_info`. Prompt: `prompts/custom_variables.md`.

The standard set (stored as columns without prefix; the sequencer body refers to them with `custom_`):

| Column | What it is | Example shape |
|---|---|---|
| `whattheywin` | The outcome the prospect's buyers get from them | "cut changeover time on packaging lines" |
| `whotheysellto` | Plural buyer type the prospect sells to | "food and beverage plants" |
| `trigger` | A specific moment the prospect's buyers hit | "adding a new line before peak season" |
| `corework` | The work the prospect does, buyer-free | "robotic palletizing and case packing" |
| `buyerplusneed` | Buyer plus the thing they buy, not restating the trigger | "contract manufacturers that need end-of-line automation" |
| `qualifiedopp` | The step in this company's sales process right before a deal turns real; present-tense verb phrase after "the ones who", 3 to 9 words, no buyer noun | "send over line specs for a quote" |
| `howtheywin` | How they win customers, completes "rely on ___", never starts with "relying on", specific to the company | "referrals from plant engineers and trade shows" |

Variable rules:
- Plain spoken words a business owner would say. No jargon, no ad-copy adjectives.
- One plain buyer title, lowercase. Never "decision makers" or "stakeholders".
- Keep acronyms capitalized (AI, HVAC, CNC).
- Do not put `whotheysellto` and `trigger` in the same sentence if they repeat the buyer.
- Never copy prompt examples verbatim across leads.
- Use the client's approved variable spec if one exists. Do not write a new spec from scratch when an approved one exists.
- If the prospect sells only to consumers, return `{"skip": true, "reason": "..."}`.

Build a variables prompt the proven way: hand-write 10 to 15 outputs for real rows, get them approved, then paste 3 to 4 approved outputs into the prompt as few-shot examples. Save the prompt that actually ran in the batch folder.

## 8. Render QA loop

1. Pilot 30 random companies.
2. Render each variable into the locked copy templates (or draft templates if copy is not locked yet).
3. Read every line. Fix the prompt and re-pilot until all 30 read as natural English, with no blanks, no repeated buyer, no broken grammar.
4. Run the full list, then spot-check 30 more.

```bash
python scripts/lint_copy.py --client <slug>
```

## 9. Build the send-ready CSV

Write `send-ready.csv` with: `email`, `first_name`, `last_name`, `company_name`, `website`, `title`, `linkedin`, and the variable columns. Check that every variable used in the copy has a column and that no kept row renders blank. Keep this file local. Never commit it.

## 10. LLM call settings

```json
{
  "model": "deepseek/deepseek-v4-flash",
  "messages": [
    {"role": "system", "content": "<prompt>"},
    {"role": "user", "content": "<row inputs>"}
  ],
  "response_format": {"type": "json_object"},
  "reasoning": {"enabled": false},
  "temperature": 0.2
}
```

- Endpoint: `POST https://openrouter.ai/api/v1/chat/completions`, header `Authorization: Bearer $OPENROUTER_API_KEY`.
- Cap website text per company (about 12,000 characters) to control cost.
- Validate JSON. On invalid JSON, retry once, then flag the row.
- Keep a resume cache keyed by domain and prompt version so a crash does not bill the same row twice.
- If the provider returns an auth or quota error, stop and report. Do not switch providers silently.

## 11. Run report

`run-report.md` includes:
- Counts at each step: raw, blank emails, dupes within CSV, blocklist, SEG, title, scraped ok/thin/failed by method, GOOD/MAYBE/BAD, cut codes.
- LLM and scraping cost.
- Which spec and version each variable came from.
- 30 rendered examples.

## 12. Gate C

The student approves the scored list and the 30 rendered samples. Nothing is uploaded without approval, and inboxes are never touched.

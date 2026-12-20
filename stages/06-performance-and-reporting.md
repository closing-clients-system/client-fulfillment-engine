# Stage 6: Performance Pull and Next-Batch Iteration

**CCS Client Fulfillment Engine.** How to pull campaign and variant results, find the winning angles, turn them into the next batch, and write a clean weekly report for the client.

All pulls are **read-only**. Never pause, edit, start, delete or retag anything while reporting.

```bash
python scripts/pull_performance.py --client <slug> --dry-run
python scripts/pull_performance.py --client <slug>
```

---

## 1. Scope

- Recent campaigns for the client only. Skip archived and old finished campaigns unless asked.
- Do not dump full campaign inventories.

## 2. Core metrics

| Metric | Definition |
|---|---|
| Emails sent | Total sent in the period, per campaign |
| Positive replies | Replies tagged interested or positive in the sequencer |
| Positive reply rate | Positive replies / emails sent |
| Emails sent per positive reply | Emails sent / positive replies (lower is better) |
| Bounce rate | Bounces / emails sent |
| Runway (days) | Leads not yet contacted / new leads contacted per day |

Rules:
- Positive means tagged interested or positive. Never count all replies as positive.
- If the API only returns total replies, show total replies on a separate line and mark the positive rate **UNKNOWN**.
- Never invent or round up a number. Every number traces back to the sequencer or a DNS lookup.

## 3. Default table

| Client | Campaign | Sent | Positive replies | Positive rate | Sent per positive |
|---|---|---|---|---|---|

Lead with what is actually sending. Mention bounces or unhealthy accounts only if they change what to do next.

## 4. Variant and angle readout

1. Pull per-variant sends and positive replies for step 1, if the sequencer reports them.
2. Do not call a winner until each variant has a few hundred sends.
3. Name winners and losers in plain language ("the question about unplanned downtime", "the three-ideas version about faster changeovers"). Do not paste full emails unless asked.
4. Record results in `06-reports/winners.md` and the campaign vault entry.

## 5. From winners to the next batch

1. Identify what won: the angle (pain, trigger, outcome), the shape (three ideas, stealth offer, testimonial outcome), and the CTA style.
2. Write the next 2-step batch that does more of the winning angle, with new wording and some new variants so bodies do not repeat.
3. Keep every copy rule from Stage 4. Review one variant at a time. Client approves the new locked copy (Gate D again).
4. If positives are plenty but poor fits, tighten the list (ICP scoring, titles) rather than rewriting copy.
5. If sends are healthy but replies are near zero for several days, check deliverability (bounces, blacklist) before blaming copy.
6. Start the next list build before runway drops under 7 days, so a live campaign never runs out of leads.

Judge angles on the quality of positive replies and meetings, not reply volume alone.

## 6. Warning signs to call out

- A sudden jump in bounces.
- A sudden drop in emails sent.
- Several days of sends with no replies.
- Any sending domain on a blacklist.
- Runway under 5 to 7 days.

## 7. Weekly client report template

Save as `clients/<slug>/06-reports/<YYYY-MM-DD>-weekly.md`. Plain language for a business owner. The student approves it before it goes to the client (Gate F). The agent never sends the report itself.

See `templates/weekly-report.md`.

Leave out internal notes, prompt versions, costs and tooling details from the client-facing report unless the client asks.

## Gate F

The student approves the weekly report and the next-batch plan before either goes to the client.

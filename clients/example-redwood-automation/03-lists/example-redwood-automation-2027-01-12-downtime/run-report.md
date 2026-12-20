# Run report: example-redwood-automation-2027-01-12-downtime

| Step | Count |
|---|---|
| Raw AI Ark export rows | 4,120 |
| Blank emails removed | 612 |
| Duplicates within CSV removed | 48 |
| Blocklisted removed | 9 |
| SEG removed | 803 |
| Title filter removed | 311 |
| Unique domains scraped (ok / thin / failed) | 1,904 (1,711 / 142 / 51) |
| Scored GOOD / MAYBE / BAD | 1,402 / 386 / 549 |
| Variable QA drops | 37 |
| Send-ready leads | 1,612 |

Model: OpenRouter deepseek/deepseek-v4-flash, reasoning off, JSON mode.
Top BAD codes: competitor, consumer, closed.

Deduped within the current CSV only. Past campaigns were not used.

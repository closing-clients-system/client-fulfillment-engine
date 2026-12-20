# Stage 1: Client Onboarding

**CCS Client Fulfillment Engine.** How to take in a new B2B client, write the client profile, set ICP and hard-exclude rules, capture case studies, and record approval gates.

Create the client folder as soon as a new client is first discussed:

```bash
python scripts/init_client.py --slug <slug> --name "<Client Name>"
```

---

## 1. How to run intake

- Ask in a few grouped, conversational messages, not one question at a time.
- Work with partial answers. If something is skipped, write `Not set yet` and move on.
- Never invent an ICP, tone, offer, case study or deal term the client did not state.
- If the client has a deck, proposal, website or case-study page, ask for it and extract from it instead of making them re-explain.
- Record the source of each fact (call notes, website, deck) in `01-onboarding/intake.md`.

## 2. Intake questionnaire

### A. The client and the offer
1. What does the company sell, in the founder's own words?
2. What is the main product or service we should lead with in cold email?
3. What does a typical customer pay per year (ACV or first-year value)? Range is fine.
4. How long is a typical sales cycle, from first conversation to signed?
5. What is the wedge: the small, low-risk first step a stranger could say yes to (pilot, audit, assessment, sample, one-pager)?
6. What is sold after the wedge (the back-end engagement)?

### B. Ideal customer
7. Who buys from you? Industries, company types, size (employees or revenue), geography.
8. Who is the decision maker, by title? Who else is involved?
9. Who are your best customers today? Name 3 to 5 and what makes them good.
10. Who is a bad fit? Who should never get an email?
11. Are there competitors, partners, current customers or suppliers we must never email?
12. Any regulated or bid-driven buyers (government, procurement) to avoid?

### C. Proof and case studies
13. What results have you delivered? Numbers, timeframes, named or anonymous.
14. Which results can we mention in cold email, and can the customer be named?
15. Any certifications, awards, years in business or customer logos worth using?

### D. Voice and copy
16. How should the emails sound? Any words or claims to avoid?
17. Who is the sender (name and title shown in the signature)?
18. What should a positive reply receive: information, a one-pager, a call?

### E. Operations
19. Which sequencer does the client or agency use: Smartlead, PlusVibe or Instantly?
20. Who approves the list, the copy and the campaign on the client side?
21. How and how often does the client want reports?
22. Target volume and timeline for the first batch.

## 3. `client.yaml` schema

See `templates/client.yaml`. Fill every field from intake. Use `Not set yet` rather than inventing values.

## 4. `profile.md`

See `templates/profile.md`. Keep it human-readable. The machine-readable source of truth is `client.yaml`.

## 5. ICP and hard-exclude rules

- The ICP is the client's ICP, not the agency's. Record it exactly as the client described it, then translate it into AI Ark filters (industries, keywords, headcount, geography, titles).
- Default fit checks unless the client says otherwise:
  1. **B2B.** Sells mainly to businesses or organizations.
  2. **Deal value.** Typical customer value is high enough to justify the client's price. Use the client's own ACV.
  3. **Decision maker.** The contact owns or influences the buying decision.
- Sales-cycle length is recorded for context but is not a default cut unless the client asks for it.
- Common hard excludes (apply only when they fit the client's market): direct competitors, current customers, partners and suppliers the client names, consumer-only sellers, closed or inactive companies.
- Keep three labels at scoring time: **GOOD**, **MAYBE** (unclear or soft flag, review by hand), **BAD** (hard exclude or clearly not a fit). Every BAD gets a code and a one-line reason.
- If the client skips a company only because they personally do not want to work with it, log it as a personal call, not a fit rule.

## 6. Case-study capture

For each case study, capture: customer descriptor, whether the name can be used, the situation before, what the client did, the outcome with numbers and timeframe, and which prospect types it resembles.

- Only use numbers the client stated. Never round up or invent.
- If the client cannot name the customer, use an anonymous descriptor ("a mid-size packaging plant in Ohio").
- Case studies feed copy (testimonial-outcome openers) and later story selling on calls. Put the closest matching case study near the top of any client-facing summary.

## 7. Approval gates

Record every approval in `approvals.md`:

```markdown
| Gate | Item and version | Approved by | Date | Notes |
|---|---|---|---|---|
| A | profile.md v1 | <client approver> | <date> | ... |
```

| Gate | What is approved | Who approves |
|---|---|---|
| A | Client profile, ICP, hard excludes, case studies | Client |
| B | Wedge offer and campaign angles | Student, then client |
| C | Scored list and 30 rendered variable samples | Student |
| D | Locked copy (step 1 variants and step 2) | Client |
| E | Draft campaign readback | Student; activation is done by hand by the client or student |
| F | Weekly report and next-batch plan | Student, before it goes to the client |

Rules:

- Approval is for an exact version. Any change after approval reopens the gate.
- Never treat silence, a thumbs-up on something else, or an old approval as approval of a new version.

## Gate A

Stop until the client confirms `profile.md`, ICP, hard excludes, and case studies. Then set `client.status` to `research` and move to Stage 2.

# Stage 4: Copy and Frameworks

**CCS Client Fulfillment Engine.** Battle-tested rules for writing B2B cold email for a client's campaign, the frameworks to mix, and the one-variant-at-a-time review that ends with client-approved, locked copy.

Copy is written in the client's voice, signed by the client's sender. The prospect should feel a person at the client company wrote it.

---

## 1. Always

- **Spoken coworker note.** If you would not say the line out loud to a coworker, cut it. A few plain sentences, not a slogan or ad copy. If it reads punchy, add a sentence.
- **Write for the baby boomer or Gen X business owner reading it.** Every line must make sense to them on first read. If a stranger would ask "what does that mean?", rewrite it.
- **Plain opener.** Do not get cute. Do not assume they know the product, the workflow or the jargon.
- **Name the offer as if they have never heard of it.** For a product: "We built a tool called [Name] that [plain description of what it does]." For a service: say plainly what the client does and the outcome.
- **No vendor phrasing.** Avoid low-status agency lines such as "We handle introductions", "worth us setting up some introductions", "your team wouldn't have to do any of the prospecting", "right now", "these are basically". Do not position the client as a lead or meeting vendor.
- **No anecdotal or storytelling openers** about what the sender's team does or what the sender noticed about the prospect. Lead with the outcome or a real question.
- **No em dashes.** Use periods, commas and "and".
- **No `{{companyName}}`.** Say "you" or "your team". Exports carry messy legal names.
- **Never name their roles** ("your SDRs"). Say "your team".
- **No "Hey", "Hi" or "Hello"** at the start. First line is the first name, a comma, a line break, then the body.
- **Subject line:** `{{firstName}}` (or the sequencer's equivalent first-name tag).
- **Max one question per email.**
- **Dash bullets only**, the `-` character. Capitalize the first letter of each bullet. Blank line between the setup line and the first dash.
- **Never use he/him** unless the noun is already in the sentence.
- **No invented proof.** Only results the client stated. Never invent case-study numbers or stats. Do not name a testimonial person unless the client approved it.
- **Do not say "free"** unless the client asks for that campaign.
- **Pains must be sourced** from the research file, and the right pain goes to the right persona.
- **Behavioral signals stay out of the email.** LinkedIn activity and job posts are for targeting only. Public-record facts (filings, permits, regulations) can be used when the angle calls for it.
- **Custom variables use the `custom_` prefix** in the body, for example `{{custom_whotheysellto}}`.
- **Do not use the buyer variable and the trigger variable in the same email** if they repeat the buyer.
- **Signature:** the sender's first name, then the client company name on its own line, unless the client asks for something else.
- **Banned words in prospect-facing copy** unless the client uses them: outbound, cold email, sequences, deliverability, domain, agency, pipeline.

## 2. CTAs

Mix CTA styles across a variant set. Rotate so no single line dominates.

Information-first:
- Would it be worth sending over some information?
- If this is something we can help with, would it make sense to send over some information?
- Happy to send a one-pager if that would be easier.
- Can I send over a bit more on how that works?
- Would it be worth sharing more?
- Can I share some more information?

Conversation and intro:
- Would it be worth a conversation?
- Would it be worth a brief intro?
- Would it be worth grabbing some time?
- Would you be open to us walking you through it?

Hard no: "quick call", "a few minutes", "short call", "quick chat", and other generic low-status asks.

Do not put "Hey" in a closer. "Hey" is only acceptable inside the step 2 bump line.

## 3. Sequence: exactly 2 steps

- **Step 1:** the full offer.
- **Step 2:** one line, same thread, empty subject so it threads, sent about 2 days after step 1. Format: `{{firstName}} - [bump]`. First name and the line together, hyphen, no line break after the name. Never a body that is just "Hey."

Step 2 bump pool (no product recap):
- Hey, just let me know if I can send a one-pager over.
- Hey, just bumping this. Are you the right person on the team to be reaching out about this?
- If it's easier I can just send a one-pager over.
- Hey, happy to send a one-pager if that's useful.
- Hey, just bumping this. I can send a one-pager if that's easier.

## 4. Frameworks

Mix shapes across a set, not just shuffled bullets. Aim for 10 to 15 step 1 variants per campaign so inbox providers do not see near-identical bodies.

### A. Three ideas (default for products and services with several outcomes)

Two or three spoken sentences that say what the client offers, then three outcome bullets, then a CTA.

```
{{firstName}},

We [plain description of what the client does and the business outcome]. [One more plain sentence on how it works.]

We could probably help your team with:

- [Outcome one]
- [Outcome two]
- [Outcome three]

[CTA]
```

- The opener explains the offer. The bullets are three new outcomes. Do not repeat the opener in a bullet.
- Outcomes can be short full sentences, not punchy fragments.

### B. Stealth offer

A spoken question about a real, sourced pain, then context on the offer, then a question CTA.

```
{{firstName}},

How are you guys handling [a specific pain from the research, for this persona]?

[Plain description of what the client does] so your team [benefit tied to that pain].

If this is something we can help with, would it make sense to send over some information?
```

- The question must match the persona's pain.
- Always give product or service context after the question.
- Always end on a question. Never end stealth with a statement.

### C. Testimonial business outcome opener

Some variants open on a real result from the client's case studies, without naming the customer unless approved.

```
{{firstName}},

If we could help you [outcome from a case study, for example cut unplanned downtime by about a third], would it be worth a conversation?

[Plain description of what the client does and how.]

[CTA]
```

Still close with a CTA even if the first line already asks a question, as long as the email keeps to one question. If the opener is a question, make the CTA a statement-style offer ("Happy to send a one-pager if that would be easier.").

### D. Outcome plus mechanism (three-part shape)

1. If we could [outcome], would it be worth a conversation?
2. We do it by [mechanism], so that [benefit].
3. If you'd be open to a brief intro, we can [what happens next].

### Other library frameworks to draw on
- Anonymized "similar company" case study.
- Done-for-you system plus result.
- Pilot or trial offer (only if the client has one and approves "free" wording).
- Trend, regulation or seasonal hook, when the research found a real event pushing buyers.

## 5. Spintax

- Add **light** spintax only after copy is locked. Never spin the meaning.
- Spin small wording pieces: openers, connectors, CTAs.
- **Instantly:** `{{option1|option2|option3}}` (no RANDOM keyword).
- **PlusVibe:** `{{random|option1|option2|option3}}`.
- **Smartlead:** `{option1|option2|option3}`. Confirm in the Smartlead preview before activating.
- Do not spintax a custom variable.

## 6. Review: one variant at a time

1. Show **exactly one variant**: the template with variables, then the same email filled in for a real lead, as plain text.
2. The student reacts (too punchy, wrong pain for this persona, lead with the outcome).
3. Revise, or move to the next variant.
4. Repeat until 10 to 15 variants are approved across at least two shapes.
5. Lock. Nothing changes after lock without approval.
6. Add light spintax.
7. Every correction becomes a rule in the client's copy notes (`04-copy/copy-notes.md`).
8. Send the locked set to the client for approval (Gate D), with 2 or 3 rendered examples on real leads.

Never ask for 15 variants and skim them. Never run copy on the full list or load it until it is locked.

## 7. Pre-send copy lint

```bash
python scripts/lint_copy.py --client <slug>
```

Reject any variant that has:
- An em dash.
- "quick call", "a few minutes", "short call", "quick chat".
- "Hey", "Hi" or "Hello" as the first word.
- More than one question.
- `{{companyName}}` or an unresolved variable.
- A variable with no matching column.
- A banned phrase from `client.yaml`.
- An invented number or customer name.

## 8. Gate D

The client approves the exact locked copy. Any edit after approval reopens Gate D.

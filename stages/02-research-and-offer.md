# Stage 2: Research and Offer

**CCS Client Fulfillment Engine.** How to research a B2B client's buyers, map competitors, and diagnose whether the client's offer can work on cold traffic before any copy is written.

Output files in `clients/<slug>/02-research/`: `buyer-pains.md`, `competitors.md`, `offer-diagnosis.md`.

---

## 1. Buyer pain research in the prospects' own words

Goal: a short list of pains, triggers and phrases that the client's prospects actually use, so copy sounds like the reader talks.

### Sources, in order of usefulness
1. The client's own sales calls, proposals and lost-deal notes (what prospects said they struggled with).
2. Prospect websites: about, services, industries, careers pages (what they say they care about).
3. Reviews of the client and of competitors (G2, Capterra, Google reviews, industry directories).
4. Forums, trade publications, association pages, Reddit and LinkedIn posts by people in the buyer role.
5. Job posts by prospects, only to learn language and priorities. Job posts and LinkedIn activity are targeting signals and never appear in the email.

### Method
1. Pick 3 to 5 buyer personas from `client.yaml` (for example plant manager, operations director, owner).
2. Collect 20 to 40 verbatim quotes or close paraphrases. Mark each as **quote** (exact) or **paraphrase**.
3. Tag each with persona, pain, trigger (the event that makes the pain urgent), and source URL.
4. Group into 3 to 6 pain themes per persona. Keep the right pain with the right persona; do not mix.
5. Pull out 10 to 20 phrases the buyers use for their own problems. These become copy vocabulary.

### Rules
- No invented quotes or stats. If a number cannot be sourced, leave it out.
- Quote means one contiguous span copied exactly, 3 to 15 words.
- Record the date of each source. Prefer sources from the last two years.

### `buyer-pains.md` format
```markdown
# Buyer pains: <Client Name>

## Persona: <title>
| Theme | Pain in their words | Trigger | Quote or paraphrase | Source |
|---|---|---|---|---|

## Buyer vocabulary
- ...

## Angles worth testing
1. <pain or trigger> -> <client outcome that answers it>
```

## 2. Competitor positioning

Goal: know what prospects already hear from alternatives, so the client's offer stands apart.

1. List 3 to 8 competitors or alternatives, including "do nothing" and "in-house".
2. For each: who they target, the promise on their homepage, pricing model if public, proof they show, and common complaints in reviews.
3. Note where the client is clearly different, in plain words a buyer would accept.
4. Turn differences into offer language only if the client can back them up.

### `competitors.md` format
```markdown
| Competitor / alternative | Targets | Homepage promise | Pricing model | Proof shown | Common complaints |
|---|---|---|---|---|---|

## Where <Client Name> is different
- ...

## Claims to avoid (everyone says them)
- ...
```

## 3. Cold-traffic offer diagnosis

Most weak cold campaigns come from a warm offer put in a cold channel, not from bad copy. Run this before writing copy.

### Warm offer vs cold traffic offer
- A **warm offer** converts only when the prospect already trusts the seller, understands the problem, and believes the seller can solve it.
- A **cold traffic offer** works on a stranger who does not have to trust the seller, understand the mechanism, or commit to a full engagement.

### The four tests
| Test | Passes when | Fails when |
|---|---|---|
| 1. Specific numeric outcome | A real number is attached (range or case-study anchor is fine) | "More leads", "grow revenue" |
| 2. Finite timeframe and scope | A defined end: 60 days, first 90 days, one project | "Ongoing partnership", "retainer" |
| 3. New money or opportunity | Produces something that does not exist yet: new customers, new revenue, recovered margin | Only optimizes something that exists, which assumes the prospect agrees there is a problem |
| 4. Safe to say yes | Low stakes for a stranger: pilot, audit, sample, assessment | 12-month commitment |

Test 3 fails most often.

### The language tell
- Cold verbs: generate, build, get, land, book, add, bring in, produce, deliver, win, recover.
- Warm verbs: optimize, improve, manage, streamline, enhance, scale, support, help with, handle.

### The reframe
Write the offer to the end business outcome. Put the service in the second line as the mechanism.

> Line 1: end business outcome with a number and a timeframe.
> Line 2: the mechanism, "by doing X".

Example for an automation integrator:

- Warm: "We design and integrate robotic production cells."
- Cold: "Add 15 to 25% more output on your existing lines in 6 months, by automating the two stations that slow the line down."

### Wedge vs back-end
- The **wedge** goes in the email. Its job is to get a reply, not to sell the full engagement. Examples: a paid or free assessment, a pilot cell, a sample run, a short audit, a one-pager.
- The **back-end** is sold on the call: the full project or ongoing contract.
- If the client has no wedge, help them build one before writing copy.

### Risk reversal ladder (strongest to weakest)
1. Pay on performance.
2. Money-back guarantee.
3. Free pilot or trial.
4. Paid pilot with an exit ramp.
5. Free deliverable up front.
6. "Even if you don't work with us" value on the call.

Mention risk reversal in the email only if it is real and the client approves the wording. Never write "free" unless the client asks for it.

### Offer score (optional, 1 to 4 each, total out of 16)
| Dial | Question |
|---|---|
| New money | Does it create net-new revenue or opportunity? |
| Done for you | Does the prospect feel they will not have to do the work? |
| Derisked | How strong is the guarantee, pricing or proof? |
| Low commitment | How small is the first yes, compared with similar offers? |

14 to 16 works on cold as is. 11 to 13 works with changes. 8 to 10 is borderline. Below 8 it is a warm-traffic offer.

## 4. `offer-diagnosis.md` format

```markdown
# Offer diagnosis: <Client Name>

## Current positioning (their words)
> ...

## Four tests
| Test | Result | Why |
|---|---|---|

## Reframed cold offer
- Line 1 (outcome):
- Line 2 (mechanism):

## Wedge
- ...

## Back-end
- ...

## Angles for copy (3 to 5)
1. ...

## Gate B
- Student approval:
- Client approval:
```

## 5. Gate B

The student reviews the diagnosis, then the client confirms the wedge offer, the outcome numbers and the angles. Numbers in the offer must be ones the client can stand behind.

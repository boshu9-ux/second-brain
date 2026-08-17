# Monitoring Design: What a Continuous Intelligence Layer Would Watch

**Companion to EXECUTIVE_BRIEF.md.** The brief answers the VP's question as of today. This
document describes the system that would answer it continuously.

---

## Design principle

The failure mode of a monitoring system is not missing an alert. It's firing so often that
people stop reading it.

The existing SQL rule in this data illustrates the opposite failure — it fired on 20
accounts over six months and caught 1 of 90 buyers, with 13 of the 20 having zero activity
of any kind. It was tuned to nothing in particular and measured nothing real.

So every monitor below is specified with its **expected alert volume** and its **routing
destination**. If a monitor would fire on hundreds of accounts a week, it does not go to a
human. That constraint is what separates a monitoring system from a list of rules.

---

## Two classes of output

**Alerts** interrupt someone. They must be rare, specific, and actionable.
**Program health metrics** are reviewed on a cadence. They must be stable and comparable.

Conflating these is why most internal dashboards go unread.

---

## The monitors

Volumes below are measured against the actual 6-month cohort (10,000 signups).

### M1 — Credit grant exceeded
**Fires when:** cumulative credit consumption exceeds the $200 grant.
**Volume:** 62 accounts over 6 months (~2.4/week).
**Routes to:** billing engineering, as a ticket.
**Why:** This surfaced in the data as an unexplained anomaly — spend runs up to exactly
$400.00, and 37 of the 62 never purchased. Either the cap isn't enforced, there's an
undocumented re-grant, or the field means something other than the dictionary states. A
monitor here answers the question permanently instead of rediscovering it each quarter.

### M2 — Expansion signal
**Fires when:** an account crosses $50 in cumulative credit spend.
**Volume:** 280 accounts over 6 months (~11/week).
**Converts at:** 22.5%.
**Routes to:** sales queue, prioritized.
**Why:** Conversion by spend tier steps sharply at this threshold — 6.0% below $50, 17.4%
in the $50–200 band, 40.3% above $200. Eleven accounts a week converting at 22.5% is a
queue a single rep can work.

### M3 — Qualified activation
**Fires when:** a company-domain account makes its first successful API call.
**Volume:** 409 accounts over 6 months (~16/week).
**Converts at:** 8.6%, versus 3.6% for free-email activators.
**Routes to:** sales queue, secondary priority.
**Why:** Email type predicts nothing about *whether* someone activates (business 18.30%,
personal 18.43% — effectively identical). It predicts what happens *after*. So the trigger
has to be activation, with domain type as the filter, not domain type on its own.

### M4 — Activation stall
**Fires when:** no successful API call within 48 hours of signup.
**Volume:** ~314/week.
**Routes to:** automated lifecycle email only. **Never to a human.**
**Why:** Among users who ever activate, 54% call the same day and 65% within one day. The
window is short. But this fires on 8,160 accounts across the cohort — routing that to a
person recreates the exact mistake the legacy SQL rule made. It is an automation trigger,
and the honest expectation is that most of these accounts are already gone.

### M5 — Unusual usage
**Fires when:** a business-domain account exceeds $150 in credits with no purchase and no
expansion in product usage.
**Volume:** 16 accounts over 6 months (~2.7/month).
**Routes to:** weekly human review, not an automated action.
**Why:** The largest non-purchasing spender in this cohort burned $374.53 over 32 days via
SDK from a domain that reads like a direct competitor. Several similar accounts sit near
the top of the non-purchasing spend list. This is a review queue, deliberately not an
enforcement action — see the caution below.

---

## What I am deliberately NOT monitoring

**Credit consumption as an abuse signal.** The intuitive rule — heavy spend on a personal
email domain — captures 600 accounts in this cohort that convert at **8.33%**, against
4.73% for activated users generally and 0.90% cohort-wide. It is the best-converting
segment in the dataset. A monitor that throttled or gated it would be spending revenue to
protect a budget line running at 2.6% utilization.

This is the single most important design decision in this document, and it's the one an
untested rules engine gets wrong.

---

## Program health metrics (weekly review, not alerts)

| Metric | Current | Watch for |
|---|---|---|
| Activation rate | 18.4% | Any movement at all — it's been flat 16.7–20.6% monthly |
| Credit utilization | 2.6% | Rising utilization means activation is working |
| Credits consumed by non-purchasers | 76.4% | Only meaningful alongside utilization |
| Spend concentration (top 100) | 46.6% | Deconcentration = broader adoption |
| Activated → paid conversion | 4.73% | The real conversion metric, not the 0.90% headline |

Monthly activation rate has not moved outside a four-point band across six months. That
stability is itself the finding: nothing we currently do affects activation, because we
aren't doing anything that touches the first 48 hours.

---

## The instrumentation gap

**Three of the five monitors above can run on today's data. The most important one cannot
run well.**

M1, M2, M3, and M5 are computable from the existing table. M4 — activation stall — can
technically fire, but it cannot tell you *why*, and "why" is the entire question. The
8,160 non-activators are statistically indistinguishable from activators on every field we
have: same email type distribution, same domains, flat across all six signup months.

The reason is that nothing between "account created" and "first API call" is recorded. To
diagnose an activation cliff you need the steps inside it.

**Minimum event set.** Append-only, one row per occurrence, every event carrying
`account_id` and `timestamp`:

| # | Event | Unlocks |
|---|---|---|
| 1 | `signup_created` (+ referrer, campaign, email_type, country) | Cohorting by acquisition source — currently impossible |
| 2 | `verification_email_sent` | Deliverability as a drop-off cause |
| 3 | `email_verified` | Whether the cliff is before the product at all |
| 4 | `first_dashboard_load` | Did they ever see the product |
| 5 | `api_key_generated` | The most likely single drop-off point |
| 6 | `docs_or_quickstart_opened` | Documentation as a friction source |
| 7 | `first_api_call_succeeded` | Current `first_api_call_date`, but timestamped |
| 8 | **`first_api_call_failed`** (+ error class) | **The highest-value missing event** |

Event 8 is the one I'd build first. If a meaningful share of the 8,160 attempted a call and
got an auth error, a malformed-request error, or a 4xx they couldn't interpret, that is
entirely invisible today and is likely the cheapest fix available to the company. Today we
cannot distinguish "never tried" from "tried and failed," and those demand opposite
responses.

**Sequencing.** Ship events 1, 5, 7, and 8 first — they bound the funnel and capture the
failure mode. The rest refine it.

---

## Scope note

Monitors M1, M2, M3, and M5 are implemented in `monitors.py` against the provided cohort,
which is enough to show alert volumes and routing are realistic. M4 is implemented but
deliberately routed to automation only. Nothing here needs a scheduler, a queue, or a
dashboard to be evaluated — the design decisions are what matter at this stage, and the
binding constraint on the real system is the instrumentation above, not the alerting code.

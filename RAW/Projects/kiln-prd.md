# Kiln — PRD & Build Roadmap

**Working codename:** Kiln (clay → kiln: the thing that fires clay into something hard)
**Document type:** Product requirements + phased build plan, written for handoff to an autonomous coding agent
**Version:** 0.2 — August 2026
**Status:** Pre-build. No code written.

*Changes from 0.1: interface inverted (brief-first, app-second); model router and eval harness promoted to first-class; ads activation module added; economics reframed around enrichment amortization rather than per-motion cost.*

---

## 0. How to use this document (agent handoff notes)

This PRD is written to be executed by an agent in Google Antigravity, not by a human reading it for inspiration. Structural conventions:

- **Section 4 (Architecture) and Section 5 (Data model) are binding.** Do not substitute frameworks, ORMs, or datastores. If a dependency is unavailable, stop and report rather than choosing an alternative.
- **Section 8 (Guardrails) is non-negotiable.** These are legal and account-safety constraints, not preferences. A milestone is not complete if it violates one.
- **Section 9 (Roadmap)** decomposes into milestones M0–M5. Each has explicit acceptance criteria written to be verifiable by running the code — CLI output, HTTP response, or browser check. Work one milestone at a time; do not scaffold ahead.
- Before starting, create `AGENTS.md` at repo root containing Sections 4, 5, and 8 verbatim. Re-read it at the start of every task.
- Anything marked **[DECIDE]** is an open question for the human. Do not resolve it yourself — surface it and continue with the stated default.

---

## 1. Problem

Clay won the GTM data category by making enrichment and workflow composable. It's genuinely the best tool in the space. It is also the wrong shape for a solopreneur, for four reasons that compound:

1. **Price floor.** Clay's March 2026 overhaul put the entry paid tier at $185/month (Launch, 2,500 Data Credits + 15,000 Actions), with Growth at $495/month. The free tier is 100 data credits and a 200-row table cap — a sandbox, not a working tier. A one-person business paying $185/month for prospecting infrastructure needs that to be a top-three line item to justify it.

2. **Time-to-first-value.** The consistent complaint across G2 and Reddit is the learning curve. Realistic time from signup to first enriched, usable row is two to four hours of workflow construction — and misconfigured columns burn credits while you learn. A solopreneur's scarcest input is unstructured attention, and Clay charges heavily in exactly that currency.

3. **Wrong volume assumption.** Clay is built for teams working thousands of rows. A solopreneur has 150–400 accounts they genuinely care about. At that size, the value isn't throughput — it's depth per account. Clay optimizes the axis this user doesn't need.

4. **The output is a table.** Clay hands you an enriched spreadsheet. It does not tell you what to do this morning. A team has an SDR to close that gap. A solopreneur does not, and the table quietly becomes another thing they feel guilty about not touching.

**Thesis:** the opportunity is not a cheaper Clay. It's a differently-shaped product that shares Clay's data plumbing but inverts its interface — from *a table you configure* to *a queue you work*.

---

## 2. Product

Kiln watches a small set of accounts and people for a small set of signals, researches each hit, and hands the user a short daily queue of people worth contacting, with a drafted opener and the evidence behind it.

**The core loop:**

```
define ICP + signals (once, in prose)
  → daily: detect signal hits
  → enrich contact + company  ─────────┐
  → agent researches, scores, drafts   │  the enriched contact graph
  → morning brief of 5–15 cards        │  is an asset, not a cost —
  → user approves / edits / skips      │  it activates twice
  → outcome recorded, feeds scoring    │
                                       └─→ ad audience sync (Section 7.5)
```

**Design commitments** (these are the product, deviating from them makes it a Clay clone):

- **Brief, not destination.** The primary surface is a daily email (later, optionally Slack) that the user can act on without leaving their inbox. The web app is where you go to change settings or audit history — it is not where the work happens. A solopreneur will not reliably open a fourth tab; they will reliably open their email. This inverts v0.1, where the queue UI was primary.
- **Queue, not table.** Whatever the surface, the unit is a card with one decision attached, not a row in a grid.
- **Prose in, prose out.** ICP and signals are defined in natural language and compiled to structured filters by an LLM. The user never builds a column.
- **Every card shows its evidence.** The signal that fired, the source URL, the timestamp, and the research the agent did. No unexplained scores.
- **Nothing sends itself.** The user approves each message. This is a product principle, not a v1 limitation — see Section 8.
- **Small numbers by default.** The brief is capped. If 60 signals fire, the user sees the top 12, not 60. Overwhelm is the failure mode this product exists to prevent.
- **Enrich once, activate many.** A contact is enriched a single time and reused across outbound, ads, and retargeting. Re-enrichment is a bug, not a refresh strategy. See Section 7.

---

## 3. Users and non-users

**Primary:** solo consultants, fractional operators, agency owners, indie SaaS founders. 1–3 people. Selling something with a considered purchase and a definable buyer. Comfortable with software, not necessarily technical. Currently prospecting manually or not at all.

**Secondary:** two-to-five-person sales teams at seed-stage startups who bounced off Clay.

**Explicit non-users:** anyone who needs >1,000 new contacts per month; agencies running outbound for clients (multi-workspace, different product); recruiters (different data shape, different signals).

**Non-goals for v1** — do not build these:

- CRM (integrate, don't replace)
- Email deliverability infrastructure — inbox warmup, domain rotation, SPF/DKIM tooling
- Bulk sequencing or multi-step cadences
- Team seats, roles, permissions
- A data marketplace. We buy from two or three vendors and hide them. Vendor breadth is Clay's moat and we are not contesting it.

---

## 4. Architecture (binding)

The system decomposes into four layers with hard boundaries. The reason for the hard boundaries is Section 8: the ingestion layer is the legally and operationally fragile one, and vendors in this space disappear. Proxycurl was doing $10M ARR when LinkedIn sued it in January 2025; it shut down entirely by July 2025. Any design where vendor calls are threaded through the application is a design that dies with its vendor.

### Layer 1 — Ingestion
Thin adapters over external data vendors. Each adapter implements a common interface and returns normalized internal types. **No vendor-specific field name may appear outside `kiln/ingest/adapters/`.** Swapping a vendor must be a single-file change.

```
kiln/ingest/
  base.py              # Protocol: SignalSource, PersonEnricher, CompanyEnricher
  normalize.py         # vendor dict -> internal Person / Company / SignalEvent
  adapters/
    apify_linkedin.py
    apify_jobs.py
    prospeo.py
    findymail.py
    rss_news.py
```

### Layer 2 — State
Postgres. Single source of truth. Owns identity resolution, deduplication, and the suppression list. Every entity is scoped by `workspace_id` from day one even though v0 is single-tenant — this makes M5 a deployment change rather than a rewrite.

### Layer 3 — Judgment
LLM calls: signal triage, ICP fit scoring, per-person research, draft generation. Stateless, cached by content hash, and **always writes its reasoning to the database alongside its output.** A score without a stored rationale is a bug.

Judgment is fronted by a **router** and backed by an **eval harness**, both first-class from M2:

```
kiln/judge/
  router.py            # task -> model, by tier and measured quality
  tiers.py             # bulk_triage | scoring | research | drafting
  prompts/             # versioned files, never inline strings
kiln/evals/
  cases/               # frozen fixtures: signal -> expected judgment
  run.py               # scores a (task, model) pair against cases
  report.py            # regression table across model candidates
```

The router maps each task tier to a model. Changing a mapping is a config edit, never a code edit. The eval harness is what makes that safe: no task may be moved to a cheaper model without an eval run showing it holds quality on the frozen cases. Run evals in CI.

This exists for two reasons. First, it lets quality track the frontier while cost tracks the floor — as cheap models improve, tasks migrate down the ladder and margin improves without shipping anything. Second, the accumulated user decisions in `judgment_feedback` (Section 5) are the substrate for eventually fine-tuning or distilling the drafting task specifically, which is the highest-token and most personal-voice-dependent step.

### Layer 4 — Surface
Primary: a scheduled **daily brief** — a rendered email with one card per person and one-click decision links (approve / skip / suppress), each a signed, single-use token. Secondary: a Next.js app for editing drafts, changing ICP and signals, and auditing history.

Build the brief first. It is cheaper to build, it is where the user already is, and it is the only surface that works before there is an authenticated web session.

### Stack

| Concern | Choice | Rationale |
|---|---|---|
| Language (backend) | Python 3.12 | Vendor SDKs, data work |
| API | FastAPI + Pydantic v2 | Typed contracts the agent can verify |
| DB | Postgres 16 | JSONB for raw vendor payloads; local Docker in v0, Supabase from M5 |
| Migrations | Alembic | — |
| Scheduling | APScheduler in-process, backed by a `jobs` table | Celery/Redis is overkill at this volume and adds a service to operate |
| LLM — research/drafting | Claude (Sonnet tier) via Anthropic API | Quality on judgment and writing |
| LLM — bulk triage | Gemini Flash tier | ~50× cheaper for high-volume classification |
| Frontend | Next.js 15 App Router, TypeScript, Tailwind, shadcn/ui | — |
| Auth | Local bypass in v0; Supabase Auth from M5 | Don't build auth before there are users |
| Deploy | Docker Compose local; single Fly.io app + Postgres from M5 | — |

**Deliberate omissions:** no Redis, no message queue, no vector DB, no microservices. Adding any of these requires human sign-off.

---

## 5. Data model (binding)

Abbreviated DDL. Every table carries `workspace_id UUID NOT NULL`, `created_at`, `updated_at`.

```sql
-- Who we're targeting, in prose and compiled form
icp_profile (
  id, workspace_id,
  description_raw    TEXT,        -- what the user typed
  compiled           JSONB,       -- LLM-extracted filters: titles, sizes, industries, geos
  compiled_at        TIMESTAMPTZ,
  disqualifiers      JSONB        -- hard excludes; checked before spend
)

company (
  id, workspace_id, domain UNIQUE, name, linkedin_url,
  size_band, industry, hq_country,
  raw JSONB                       -- vendor payload, untouched
)

person (
  id, workspace_id, company_id FK,
  full_name, title, seniority, linkedin_url UNIQUE,
  email, email_status,            -- verified | catch_all | guessed | not_found
  email_source, email_verified_at,
  personal_email, personal_email_source, personal_email_found_at,
  personal_email_sha256,          -- precomputed; ad platforms take hashes only
  phone, phone_source,
  data_origin       TEXT,         -- first_party | marketplace. Gates ad destinations.
  lawful_basis      TEXT,
  raw JSONB
)

-- The central table. Append-only event log; never mutate a fired signal.
signal_event (
  id, workspace_id,
  person_id FK NULL, company_id FK NULL,
  signal_type       TEXT,         -- job_posting | new_in_role | post_engagement |
                                  -- funding | headcount_jump | site_visit | news_mention
  fired_at          TIMESTAMPTZ,
  source            TEXT,
  source_url        TEXT,
  payload           JSONB,
  dedupe_key        TEXT,
  UNIQUE (workspace_id, dedupe_key)
)

-- LLM output, cached and auditable
research (
  id, workspace_id, person_id FK, signal_event_id FK,
  fit_score         INT,          -- 0-100
  fit_rationale     TEXT,         -- REQUIRED. Non-null constraint enforced.
  summary           TEXT,
  angle             TEXT,         -- the one sentence that matters
  model, prompt_hash, token_cost_usd NUMERIC
)

draft (
  id, workspace_id, person_id FK, research_id FK,
  channel           TEXT,         -- linkedin_connect | linkedin_dm | email
  body              TEXT,
  status            TEXT,         -- pending | approved | edited | skipped | sent
  edited_body       TEXT,
  decided_at        TIMESTAMPTZ
)

-- Suppression. Consulted before any draft is generated OR shown.
touch (
  id, workspace_id, person_id FK,
  channel, direction,             -- outbound | inbound
  occurred_at, outcome            -- no_reply | replied | positive | negative | unsubscribed
)

suppression (
  id, workspace_id,
  match_type        TEXT,         -- person | domain | email
  match_value       TEXT,
  reason            TEXT,         -- unsubscribed | customer | competitor | manual | gdpr_erasure
  UNIQUE (workspace_id, match_type, match_value)
)

-- Ad activation (Section 7.5)
ad_audience (
  id, workspace_id,
  name, purpose        TEXT,      -- target | exclude | lookalike_seed
  platform             TEXT,      -- meta | linkedin | google
  external_id          TEXT,
  member_count         INT,
  matched_count        INT,       -- what the platform reports back
  last_synced_at, sync_status, sync_error TEXT
)

ad_audience_member (
  id, workspace_id, ad_audience_id FK, person_id FK,
  hashed_email         TEXT,
  included             BOOL,
  UNIQUE (ad_audience_id, person_id)
)

-- Every user decision, as a labeled example. This is the compounding asset.
judgment_feedback (
  id, workspace_id,
  research_id FK NULL, draft_id FK NULL,
  action               TEXT,      -- approved | approved_with_edit | skipped | suppressed
  original_text        TEXT,
  final_text           TEXT,      -- differs only on approved_with_edit
  model, prompt_hash,             -- what produced the original
  eventual_outcome     TEXT       -- backfilled from touch, may be null for weeks
)

job_run (
  id, workspace_id, job_name, started_at, finished_at,
  status, items_in, items_out, cost_usd, error TEXT
)
```

**Invariants the code must enforce:**

- No `draft` row may exist for a person matching an active `suppression` row.
- No `draft` may be generated for a person with an outbound `touch` in the last 90 days. **[DECIDE]** — default 90, configurable per workspace.
- Every paid vendor call is preceded by a `disqualifiers` check. We do not pay to enrich someone we've already ruled out.
- **A person is never re-enriched.** Enrichment is idempotent on `person.id`; a second request returns cached data. Refresh is an explicit, rate-limited, separately-budgeted operation.
- `signal_event` and `judgment_feedback` are append-only. Corrections are new rows.
- Every user decision writes exactly one `judgment_feedback` row. A decision that doesn't produce a label is a lost training example and should fail loudly in dev.
- A person with `data_origin = 'marketplace'` may never be added to an `ad_audience` with `platform = 'google'`. See Section 8.

---

## 6. Signals (v1 scope)

Signal choice is the entire product. Commodity signals — funding rounds, generic job changes — are now delivered by AI scrapers to thousands of people simultaneously, so acting on them isn't proactive, it's crowded. Kiln ships two tiers:

**Tier 1 — first-party (build first, no vendor, no legal exposure, highest intent):**
- Engagement on the user's own LinkedIn posts (commenters, then reactors)
- Website visitors, via a script tag → company resolution **[DECIDE — deferred to M5]**
- Inbound email replies and newsletter engagement
- Profile views **[DECIDE — requires session access, see Section 8]**

**Tier 2 — third-party (M1+):**
- Job postings matching a role pattern at target accounts (cheapest reliable buying signal; ~$1 per 1,000 job results via Apify)
- New-in-role within 90 days at target accounts
- Headcount movement
- News/RSS mentions of target accounts

**Not in v1:** technographic change, G2/review-site intent, podcast appearances, competitor-mention monitoring.

---

## 7. Vendors and unit economics

Verified pricing as of August 2026. Re-verify before committing — this category moves.

| Layer | Vendor | Price |
|---|---|---|
| LinkedIn profile search (cookieless) | Apify `harvestapi` | $0.10 per search page (≤25 profiles); $4/1k full profiles |
| Profiles + email search | Apify `harvestapi` | $10/1k |
| Company employees | Apify `harvestapi` | $3/1k basic |
| Job postings | Apify | ~$1/1k results |
| Work email find (primary) | Prospeo | ~$0.01/verified email |
| Work email find (fallback) | Findymail | $49/1k; refunds credits if bounce rate >5% |
| Personal email + phone waterfall | FullEnrich | 1 credit work email, **3 personal**, 10 phone; charged only on hit; entry ~$29–69/mo |
| Personal email (alternate) | BetterContact | ~$0.10/verified contact, pay-per-result, entry ~$15/mo |
| LinkedIn actions | Unipile | €49/mo minimum, ~€5/connected account |

**Modelled COGS, one workspace, 400 contacts/month:**

| Item | Cost |
|---|---|
| Discovery + job signals | ~$5 |
| Work email enrichment (400 @ ~60% hit) | ~$8 |
| LLM triage (cheap tier, bulk) | ~$1 |
| LLM research + drafting (~120 qualified @ ~$0.03) | ~$4 |
| **Outbound-only subtotal** | **~$18** |
| Personal email enrichment, if ads module enabled | +$25–40 |
| Unipile, if automated sending included | +$55 |

**Two findings drive pricing.**

*First: Unipile breaks the entry tier.* Its €49/month floor is roughly triple the entire rest of the stack for one user. Bundling it forces a price around $99–129/month, which lands back in Clay's neighbourhood and forfeits the wedge. **Exclude automated LinkedIn sending from v1.** Ship approve-and-copy plus a browser extension that opens the profile with the draft on the clipboard. Revisit at M5 as a paid add-on, once the per-account cost amortizes across a user base rather than a user. This is also the safer product — see Section 8.

*Second, and more structural: the dominant variable cost here is data, not tokens.* Roughly $13 of the $18 is vendor spend; about $5 is inference. That inverts the usual AI-product cost shape, and it dictates where the margin engineering goes:

- **Cache at the entity level, not the request level.** A person enriched in March is enriched forever. The `person` row *is* the cache.
- **Never pay twice for the same fact.** The waterfall stops on first verified hit; the second vendor is never called.
- **Spend on judgment, economize on data.** Inference is the cheap half and the differentiating half. Do not degrade research quality to save four dollars.
- **Amortize across activations.** The strongest lever, and the reason Section 7.5 exists: the same enriched contact should produce outbound *and* ad reach *and* exclusion-list value. One enrichment cost, three uses. Margin improves by finding more uses for data you already bought, not by buying cheaper data.

**Pricing:**

| Tier | Price | Contacts | Includes |
|---|---|---|---|
| Free | $0 | 50 | Brief only |
| Solo | $39/mo | 250 | Outbound motion |
| Plus | $99/mo | 1,000 | + personal email enrichment + ads module |

The ads module sits at the higher tier for a reason that is a platform constraint rather than a packaging choice — see 7.5. Give away the interface; charge on the enriched graph.

---

## 7.5 Ad activation module (M5, gated on a hard constraint)

Clay shipped Clay Ads in February 2026. The mechanic: most people sign up for Meta and LinkedIn with personal email addresses, not work ones, so a CRM full of work emails matches poorly against ad platforms. Enriching to personal emails before upload lifts Meta match rates from around 30% to 65–70%; LinkedIn can reach ~95%. Clay reports taking its own LinkedIn CPL from $250 to $25 and hitting $10 CPL on Meta.

The strategic logic is sound and applies more forcefully to a solopreneur than to Clay's core customer: someone without an SDR team can't run high-volume outbound, but they *can* spend $200/month warming 400 specific people so that the twelve outbound messages they do send land on someone who already recognizes the name. The ad spend substitutes for the sales headcount they don't have.

Two distinct plays, and the second is underrated:

1. **Targeting.** Ads to your exact ICP list, running concurrently with outbound.
2. **Exclusion.** Suppress existing customers, open opportunities, and partners from all paid audiences. Clay's own framing is that manually maintained exclusion lists go stale within about 48 hours. For a solopreneur with a small ad budget, exclusion is where the money is actually saved, and it requires no personal-email enrichment at all.

### The constraint that gates this

Ad platforms have minimum audience sizes, and they are measured in *matched* members, after match rate and after targeting filters:

| Platform | Minimum | Notes |
|---|---|---|
| Meta | ~100 matched | Lowest floor; 30% match on work email, 65–70% on personal |
| LinkedIn | **300 matched** | Location is a required facet ANDed with everything else, and privacy opt-outs are filtered *after* the match count. A list showing 400 can resolve to 250 and stall. |
| Google | **1,000 matched** | Effectively unavailable to this user. Also first-party only — see below. |

Working backwards for a 250-contact Solo-tier user: at even a 90% personal-email hit rate and 95% LinkedIn match, that's ~215 matched, minus location filtering. **Below the LinkedIn floor.** Meta works; LinkedIn does not; Google is out entirely.

**This is why the ads module is a $99-tier feature.** It isn't packaging — it's that the feature does not function below roughly 400–500 contacts. It also means the module must change the ICP guidance it gives: a user who wants ads needs a deliberately *broader* ICP than one running outbound only, which is the opposite of the advice the rest of the product gives. Surface that tension in onboarding rather than letting users discover it as a failure.

Implementation notes: hash SHA-256 client-side before upload; store `personal_email_sha256` at enrichment time. Meta audiences build in ~24h, LinkedIn ~48h — the UI must set that expectation. LinkedIn drops matches after 90 days, so audiences need re-sync, not one-time upload. **[DECIDE]** — ship exclusion-only first? It needs no personal emails, no minimum-size math, and delivers immediate savings.

---

## 8. Guardrails (non-negotiable)

LinkedIn sued Proxycurl in January 2025; it settled and shut down by July 2025 under a permanent injunction requiring deletion of all improperly obtained data. The legal line the case drew is specific and we build to it.

Collecting publicly visible data does not violate the CFAA under *hiQ v. LinkedIn* (9th Cir. 2022), but it does breach LinkedIn's Terms of Service — which is a contract claim, and LinkedIn actively litigates it. The distinguishing fact in the Proxycurl complaint was the alleged use of hundreds of thousands of fake accounts simulating logged-in behaviour. Courts have generally protected collection of public data and have been far less tolerant of circumventing login barriers or impersonating users.

Therefore:

1. **Never create, operate, or instruct users to create fake LinkedIn accounts.** No exceptions, no configuration flag.
2. **Discovery uses cookieless cloud scrapers only.** The user's own LinkedIn session is never used for bulk collection. Their account is never in the blast radius.
3. **If session-based access is ever added (post-v1), it may only perform actions the user could perform themselves, at human pace, with limits enforced in our code** — not merely documented as recommendations. Vendors in this space explicitly do not enforce limits server-side; that responsibility is ours.
4. **No automated sending in v1.** Every outbound message is individually approved by the user.
5. **Suppression is checked before generation, not before send.** A draft the user shouldn't see should never exist.
6. **GDPR:** store lawful-basis and source-URL on every `person` row. Ship a working erasure endpoint before the first external user, not after.
7. **Prefer first-party signals wherever they'll do the job.** They carry no vendor risk, no ToS exposure, and stronger intent than anything purchasable.
8. **Rate limit and back off** on every vendor. Log spend per `job_run`. Hard monthly cost ceiling per workspace, enforced in code, that halts jobs rather than overspending.
9. **Google Customer Match accepts first-party data only.** Contacts whose sole origin is a data marketplace must be filtered out before upload, not merely warned about. Clay implements this filter on the user's behalf and we must too — hence `person.data_origin`. Google also gates Customer Match on account history and policy standing, so the destination may be unavailable regardless.
10. **Ad platforms receive SHA-256 hashes, never raw addresses.** Hash before transmission, always.
11. **Erasure propagates to ad audiences.** A GDPR deletion request must remove the person from every synced `ad_audience` on every platform, not just from our database. Build this into the erasure endpoint from the start; retrofitting it is painful.

---

## 9. Roadmap

Each milestone is independently demoable. Do not begin a milestone until the previous one's acceptance criteria pass.

### M0 — Skeleton and one signal end-to-end
*Goal: prove the loop with zero UI.*

Repo scaffold, Docker Compose (app + Postgres), Alembic migrations for the full Section 5 schema, config via env, structured logging, `job_run` tracking. One ingestion adapter: LinkedIn post engagement for a hardcoded set of the user's own post URLs. A CLI: `kiln ingest`, `kiln brief`. The brief writes a markdown file listing new signal hits.

**Acceptance:** `docker compose up` succeeds from a clean clone. `kiln ingest --source linkedin_posts` populates `person` and `signal_event`. Re-running it produces zero new rows (dedupe works). `kiln brief` writes a markdown file with ≥1 person and the signal that fired. `pytest` passes with adapters mocked — no network in tests.

### M1 — Enrichment and suppression
Email waterfall: Prospeo → Findymail, stopping on first verified result, never calling the second if the first succeeds. Disqualifier check before any paid call. Suppression tables and enforcement. Cost accounting per `job_run` and per workspace, with a hard ceiling.

**Acceptance:** a person on the suppression list is never enriched and never reaches `draft`. A person with an outbound `touch` 30 days ago is skipped. Waterfall does not call vendor B when vendor A returns verified. `kiln costs --month` reports spend by vendor. Ceiling breach halts the job and writes an error to `job_run`.

### M2 — Judgment layer, router, and evals
ICP compiler: prose → `icp_profile.compiled`. Bulk triage (cheap tier) → fit scoring with mandatory rationale (strong tier) → per-person research → draft generation. Content-hash caching so re-running is free. Prompts in versioned files under `kiln/judge/prompts/`, never inline.

Ship the router and eval harness *in this milestone*, not later. Retrofitting evals onto a judgment layer that already has users is how products get stuck on whatever model they launched with.

**Acceptance:** a plain-English ICP paragraph produces structured filters. Every `research` row has non-null `fit_rationale`. Re-running with unchanged inputs makes zero LLM calls. Drafts reference the specific signal — assert the `source_url`'s subject appears in the draft body. Drafts under 400 characters for LinkedIn channels. `kiln evals run --task drafting --model X` produces a scored report against ≥20 frozen cases. Swapping a task's model is a config change only; prove it by running the same eval against two models without touching code.

### M3 — The daily brief (primary surface)
Scheduled job renders and sends a daily email: capped card list, each with person, company, signal + source link + timestamp, fit score with rationale, research summary, the draft, and signed one-click decision links. Decisions land on a minimal endpoint that needs no login. Outcome logging (replied / positive / negative / no response), manual. Every decision writes `judgment_feedback`.

This is where v0.1 had the web app. The brief is cheaper, meets the user where they are, and works before auth exists.

**Acceptance:** brief renders correctly in Gmail and Apple Mail (inline CSS, no external JS). One-click approve from the email persists and returns a confirmation page. Decision tokens are single-use and expire. Every decision writes exactly one `judgment_feedback` row with `original_text` populated. Scheduled job runs unattended for 7 consecutive days. **Dogfood gate: the builder runs their own outbound entirely from the brief for 2 weeks without editing code to make it work.** Do not proceed until this passes.

### M4 — Web app and action layer
Next.js app for the things email can't do: editing drafts, changing ICP and signals, auditing history, managing suppression. Card stack with keyboard nav (`j`/`k`, `a` approve, `e` edit, `s` skip, `x` suppress). Browser extension that opens a profile with the draft ready. Fit scoring reads historical outcomes; `judgment_feedback.eventual_outcome` backfills from `touch`.

**Acceptance:** queue loads under 500ms with 500 people in DB. Every action persists and survives reload. Edited drafts write both `original_text` and `final_text` to `judgment_feedback`. Outcome data visibly shifts scoring on similar profiles — demonstrate with a before/after on a held-out set. Empty state is a real state, not a spinner.

### M5 — Multi-tenant, billing, ads
Supabase Auth, workspace isolation with row-level security, onboarding to first populated brief in under 10 minutes, Stripe billing, per-workspace cost ceilings, Fly.io deployment. Personal-email waterfall (FullEnrich). Ads module: exclusion lists first, then targeting audiences, Meta before LinkedIn (lower floor), Google gated behind the first-party check. Optional Unipile add-on. Website-visitor identification.

**Acceptance:** two workspaces cannot read each other's data — explicit RLS test suite. New signup reaches a populated brief in <10 minutes with no manual setup. Per-workspace spend enforced independently. Ad sync writes `matched_count` back from the platform and warns the user *before* upload when the projected match falls below the platform floor. A `marketplace`-origin person is rejected from a Google audience — assert with a test. Erasure removes a person from all synced platform audiences.

### M6 (post-launch, ongoing) — Cost curve
With `judgment_feedback` accumulating, run the eval suite monthly against current cheap-tier models and migrate tasks down the ladder as they clear the bar. Evaluate distilling or fine-tuning the drafting task on approved-and-edited pairs — this is the highest-token step and the one most dependent on matching an individual's voice, so it's both the biggest cost line and the least well served by a general model.

**Acceptance:** documented month-over-month reduction in inference cost per active workspace with no eval regression.

---

## 10. Success criteria

**M3 gate (the one that matters):** the builder runs their own outbound entirely from the daily brief for two weeks without touching the code to make it work, and prefers it to their previous manual process.

**Early product signals:** ≥40% of briefed cards receive a decision rather than being ignored — ignore rate is the real churn predictor. Median time from signal firing to decision under 48 hours. ≥70% of approved drafts sent with light editing rather than rewritten from scratch (this ratio is also the readiness signal for M6 fine-tuning: a high rewrite rate means there isn't yet a voice worth distilling). COGS per active workspace under $25/month on Solo, under $60 on Plus.

**Compounding signals (the ones that matter at 12 months):** inference cost per workspace declining month over month with flat or rising eval scores. `judgment_feedback` rows per active workspace — the labeled-example count is the asset, and a workspace generating few labels is a workspace about to churn.

---

## 11. Open questions

- **[DECIDE]** Codename and domain.
- **[DECIDE]** Touch cooldown default (proposed: 90 days).
- **[DECIDE]** Slack as a second brief surface. Arguably closer to the workflow than email for some users, and it supports real buttons rather than link tokens — but it's a second renderer to maintain. Proposal: email at M3, Slack only if users ask.
- **[DECIDE]** Is the browser extension in M4 or deferred? Highest-friction piece of M4 and the loop works without it.
- **[DECIDE]** Ads: exclusion-only first? Needs no personal emails and no minimum-size math, and saves money immediately.
- **[DECIDE]** Website-visitor identification is a strong first-party signal but carries its own privacy posture and a separate vendor. In or out of scope entirely?
- **[DECIDE]** Pricing tiers in Section 7 are untested. Consider usage-based as an alternative — though opaque credit pricing is one of the things users most dislike about Clay, so predictability may itself be the feature.
- **[RISK]** The ads module pulls ICP guidance toward breadth while the outbound motion pulls toward narrowness. If this tension can't be resolved cleanly in onboarding, ads may belong in a separate product rather than a tier.
- **[RISK]** Clay Ads exists and Clay will keep extending it. Do not compete on ad-platform breadth. The defensible position is the same one as everywhere else in this document: a solopreneur cannot operate Clay, and the ads module here is worth building only because it reuses enrichment already paid for.
- **[RISK]** Apify actor maintenance. Community actors break. Mitigation: two actors per signal type behind the adapter interface, health-checked daily.
- **[RISK]** Concentration on LinkedIn as a signal source. Mitigation: job postings and news signals in M1 are platform-independent and should be treated as first-class, not fallbacks.

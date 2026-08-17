# Trigger Lead Engine: API & Database Design (Production)
### Draft v2, grounded in confirmed data schemas from the July 21 demo feedback doc

---

## 0. Design goals: fast and error-free

Two architectural choices follow directly from that goal, worth stating up front since they shape everything below:

1. **No live third-party or state-government calls at request time.** State UCC data in particular is large (a single state's raw dataset has been reported running 600+ MB), inconsistent in format across states, and not designed for low-latency lookups. The right pattern is scheduled batch ingestion into our own indexed database, with the broker-facing API only ever reading from our own tables. USASpending has a real live API, but it still gets pulled on a schedule into our database rather than queried live per request, same reasoning: consistent latency, and one place to guard against a third-party outage or schema change breaking the live app.
2. **Raw data is staged separately from processed data.** Every ingestion source lands in a raw staging table first, then gets transformed into the normalized tables the app actually queries. If a mapping bug is found later (this already happened once: fixing something in Connecticut required going back to correct Colorado), we can reprocess from the raw stage without re-fetching from the source.

---

## 1. API Design

### 1.1 Data source inventory: confirmed vs. pending

| Signal | Status | Source |
|---|---|---|
| Government Contract Win(s) | **Confirmed schema** | USASpending.gov Award Search API (live third-party API) |
| MCA Liens / Non-MCA Liens (Active only for MVP) | **Confirmed schema**, 4 states live (CO, CT, CA, AZ), more states planned | State UCC filing systems, normalized upstream by our per-state ingestion scripts into a shared flattened format before reaching our backend |
| SBA Maturity | Pending, no confirmed field mapping yet | Likely SBA public loan disclosure data |
| Building Permit | Pending | County/city permit offices, jurisdiction-by-jurisdiction |
| FMCSA / DOT Authority | Pending | FMCSA SAFER / Licensing and Insurance system |
| Import / Export Activity | Pending | CBP/Census trade data or a bill-of-lading aggregator |
| Franchise Registration | Pending | State franchise regulators (roughly 14 states require it, including CA and NY) |

Lien termination tracking is a nice-to-have moved to fast-follow, not MVP. MVP tracks active liens only; the earlier Active/Terminated split (and its UI tabs) is removed for now. The `status` column stays in the schema below for when termination tracking is picked back up, it just won't be populated for MVP.

`non_mca_liens` is expected to split into 3 additional sub-signals; the exact breakdown is pending confirmation from the data team. Treat the single `non_mca_liens` type below as provisional.

An important structural note that changes the DB design from earlier drafts: since **UCC liens and MCA liens share the exact same fields**, the difference being only which lienholder they're filed against (MCA vs. non-MCA is a derived classification on the *lender name*, not a different data source), these should live in **one table** with an `is_mca` column, not separate tables. This also matches how the source data actually works: MCA and non-MCA liens are confirmed to be structurally "the same as" each other, filtered by a lender-name classification step.

Also confirmed (this changes what we show, not just how we store it):
- **No lien amount field exists** for UCC or MCA lien data, for either. Only collateral description is available, and only for the states where the underlying data actually captures it.
- **State or Territory** is present in the data but is primarily a filter field, not a display field, since the business's own state is already shown elsewhere.

### 1.2 Application-facing APIs (broker + admin UI)

#### `GET /api/v1/feed`
Broker's filtered, paginated feed.

**Query params**: `industry`, `state`, `loan_size_band`, `signal_type`, `deal_status`, `sort_by`, `page`, `page_size`

There is no default "newest signal" sort. `sort_by` accepts exactly two values:
- `gov_contract_date`: sort by the government contract's creation date, newest first.
- `lien_lapse_date`: sort by lapse date, soonest-to-today first. When a business has more than one active lien (MCA and/or non-MCA), use the earliest lapse date among them.

Businesses lacking the field relevant to the selected sort go last, not excluded. Which value `sort_by` defaults to on first load is an open product decision, not yet specified.

Every result in `businesses` is guaranteed to have `hasContactInfo = true` (Section 1.3); businesses with no findable phone or email are filtered out at the query level, never returned by this endpoint at all.

**Response:**
```json
{
  "total_count": 47,
  "new_count": 6,
  "page": 1,
  "page_size": 3,
  "results": [
    {
      "business_id": "b_1a2b3c",
      "masked_name": "******** Steel Fabrication",
      "city": "Rockford",
      "state": "IL",
      "industry": "Manufacturing",
      "is_new": true,
      "loan_estimate": "$250k – $500k",
      "reveal_count": 2,
      "signals": [
        {"type": "government_contract_win", "label": "Government Contract Win(s)"},
        {"type": "mca_liens", "label": "MCA Liens"},
        {"type": "non_mca_liens", "label": "Non-MCA Liens"}
      ]
    }
  ]
}
```
`masked_name` is derived from whichever of `name` / `owner_name` is available (at least one always is, see Section 2). `total_count` and `new_count` directly satisfy the P1 "Total New business count & All business count" item from the feedback doc.

#### `GET /api/v1/businesses/{id}/signals`
Full signal detail for the expanded "View signal details" panel. Called when a broker clicks that toggle on a specific business, not bundled into `/feed`, since pulling every lien's full field set for every business on every page load would be wasted work for businesses nobody expands.

**Response (abridged):**
```json
{
  "government_contract_win": [
    {"award_id": "W912DY26C0043", "award_amount": 1850000, "awarding_agency": "Dept. of Defense", "start_date": "2026-07-02", "end_date": "2027-07-01", "award_description": "...", "recipient_name": "...", "product_service_code": "5340", "state_or_territory": "IL"}
  ],
  "mca_liens": [
    { "filing_id": "...", "lapse_date": "2026-08-01", "lender_org": "Kapitus LLC", "collateral_1": null, "collateral_2": null, "data_field_3": 1.2, "data_field_4": 1.4 }
  ],
  "non_mca_liens": [
    { "filing_id": "...", "lapse_date": "2026-09-15", "lender_org": "Equipment Finance Partners", "collateral_1": null, "collateral_2": null, "data_field_3": 0.6, "data_field_4": 0.8 }
  ],
  "debtor": {
    "debtor_org": "Meridian Steel Fabrication LLC",
    "debtor_name": "Marcus Doyle",
    "debtor_address_1": "1400 Kestrel Rd",
    "debtor_address_2": "Rockford, IL 61109"
  }
}
```
Liens are active-only for MVP, no `terminated` array, lien termination tracking is fast-follow (Section 1.1). `data_field_3`/`data_field_4` are the per-lien loan estimate min/max derived from NAICS code plus a formula (see the loan estimate methodology section); names are placeholders pending confirmation. `collateral_1`/`collateral_2` are `null` here deliberately, the front end should omit these fields entirely from display when null rather than show an empty box, since most states don't capture this data.

#### `POST /api/v1/businesses/{id}/reveal`
Idempotent per broker (enforced by the `(broker_id, business_id)` unique constraint on `reveals`).

Contact info is not read from a pre-populated column. This endpoint checks `business_contact_lookups` first (Section 2); if a cached phone/email already exists from an earlier feed-eligibility check or a prior broker's reveal, it's returned immediately at no additional cost. If not cached (shouldn't normally happen, since feed-eligibility already requires a successful lookup, but handled defensively), it calls the contact lookup micro-app live, caches the result, and returns it. Either way the response looks the same to the client.

**Response:**
```json
{
  "business_name": "Meridian Steel Fabrication LLC",
  "owner_name": "Marcus Doyle",
  "address": "1400 Kestrel Rd, Rockford, IL 61109",
  "phone": "(312) 555-0148",
  "email": "ops@meridiansteel.com",
  "reveal_count": 3
}
```
`business_name` and `owner_name` are both nullable; at least one is guaranteed non-null (Section 2). The front end shows whichever is present, both if both exist.

#### `PATCH /api/v1/reveals/{id}/status`
```json
{ "status": "contacted" }
```
Enforced server-side to be visible only to the broker who owns that `reveals` row, never surfaced in any other broker's response or the shared reveal count, per the explicit P0 requirement that deal status is private per user.

#### `GET /api/v1/admin/reveals`
**Query params**: `broker_id` (optional), `page`

Simple list, no aggregation needed for MVP, matches the thin admin view already built.

#### `POST /api/v1/auth/login`
```json
{ "username": "a.chen", "password": "..." }
```
Broker accounts are admin-created; there's no self-serve signup for MVP. Returns a session token on success.

#### `POST /api/v1/auth/reset-password`
```json
{ "username": "a.chen", "new_password": "..." }
```
Lets a broker set a new password, either from within an authenticated session or via a reset-token flow (exact flow, e.g. email-based token vs. admin-issued temporary password, is an implementation detail to confirm, not specified by the feedback beyond "reset capability required").

---

### 1.3 Ingestion APIs (third-party and internal data contracts, not required for MVP application build)

These aren't APIs the broker-facing app calls; they're how data gets into our database in the first place. Included here for completeness and to document the data contracts, but nothing in this subsection is MVP application-layer work.


#### USASpending Award Search API (live third-party API)

Real public endpoint: `POST https://api.usaspending.gov/api/v2/search/spending_by_award/`

**Example request (simplified):**
```json
{
  "filters": {
    "award_type_codes": ["A", "B", "C", "D"],
    "time_period": [{"start_date": "2026-01-01", "end_date": "2026-07-27"}]
  },
  "fields": [
    "Award ID", "Recipient Name", "Award Amount", "Awarding Agency",
    "Funding Agency", "Start Date", "End Date", "Description",
    "Product/Service Code", "Recipient Location"
  ],
  "page": 1,
  "limit": 100
}
```

**Field mapping (confirmed, from the demo feedback doc):**

| USASpending field | Internal field (`gov_contract_wins` table) |
|---|---|
| Award ID | `award_id` |
| Start Date | `start_date` |
| End Date | `end_date` |
| Award Amount | `award_amount` |
| Recipient Name | `recipient_name` |
| Recipient Address (Recipient Location) | `recipient_address` |
| Awarding Agency | `awarding_agency` |
| Funding Agency | `funding_agency` |
| Description | `award_description` |
| Product/Service Code | `product_service_code` |
| Recipient Location -> state | `state_or_territory` |

`award_id` is the natural key for idempotent upserts, if USASpending re-sends the same award (e.g., a modification), we update the existing row rather than duplicate it.

#### State UCC filing data (internal contract with our ingestion pipeline)

This is **not** a single third-party API. Each state's raw source differs (Colorado, Connecticut, California, and Arizona each use different government/vendor systems with completely different field names), and our data pipeline normalizes them before they ever reach our backend. The practical integration point is a **data export contract**: the pipeline delivers flattened records using the agreed internal field names below, on a schedule (batch file or internal API, to be confirmed with the data team, but either way, batch, not live-per-request).

**Confirmed field mapping (active liens; terminated liens are the same shape, with `filing_date`/`termination_date` replacing `most_recent_filing_date`/`lapse_date`):**

| Internal field (`ucc_liens` table) | Source (raw, varies by state) |
|---|---|
| `state_or_territory` | Not in raw data, tagged by which state's feed it came from |
| `filing_id` | CO: `fileid` · CT: `id_lien_flng_nbr` · CA: `ucc1_num` (active) / `ucc3_num` (terminated) · AZ: `id` |
| `filing_date` | CO: `filingdate` · CT: `dt_accept` · CA: `filing_date` · AZ: `filed_on_iso` |
| `lapse_date` (active only) | CO: `lapsedate` · CT: `dt_lapse` · CA: `lapse_date` · AZ: `expires_date_iso` |
| `termination_date` (terminated only) | Not yet confirmed for any of the 4 states, pending confirmation |
| `debtor_org` | CO: `organizationname` · CT: `debtor_nm_bus` · CA: `org_name` · AZ: `debtor_name` |
| `debtor_name` | CO: `lastname/firstname/middlename/suffix` · CT: `debtor_nm_last/suff/pref/first/mid` · CA: `first_name last_name middle_name suffix` |
| `debtor_address_1` | CO: `address1/address2` · CT: `debtor_ad_str1/str2/city/state/zip` · CA: `addr1/addr2/addr3` · AZ: `debtor_address` |
| `debtor_address_2` | CO: `city/state/country/zipcode/zipcode4` · CA: `city state postal_code` |
| `lender_org` | CO: `organizationname` · CT: `sec_party_nm_bus` · CA: `org_name` · AZ: `secured_party_block` |
| `lender_address` | CO: `address1/address2/city/state/country/zipcode/zipcode4` · CT: `sec_party_ad_str1/str2/city/state/zip` · CA: `addr1/addr2/addr3 city state postal_code` |
| `collateral_1` | CO: `collateraldescription` · CT/CA/AZ: not available |
| `collateral_2` | CO: `additionalcollateraldescription` · CT/CA/AZ: not available |

Note collateral is only populated for Colorado today. `collateral_1`/`collateral_2` should be nullable, and the front end should hide the collateral fields entirely for records from states where it's not captured, rather than showing an empty field (this is the P2 item from the feedback doc).

**MCA classification** happens as a processing step after ingestion, not at the source: a lender-name-matching pass against a maintained `mca_lenders` lookup table sets `is_mca` on each row. MCA lien data is inherently sparse (MCA lenders rarely file liens, and almost never stack multiple MCA liens on one business, since no MCA lender wants a secondary lien position), so this classification step will produce mostly `is_mca = false` rows, and that's expected, not a bug.

#### Pending signal sources (SBA, Building Permit, FMCSA, Import/Export, Franchise Registration)

None of these have a confirmed field mapping yet. Rather than build five rigid tables against guesses, these should land in one flexible table (`signals_flexible`, see Section 2) with a JSON detail column until each schema is confirmed, at which point it gets promoted to its own normalized table the same way UCC and USASpending already have been. This avoids a schema migration every time a mapping guess turns out wrong.

#### Industry enrichment (local LLM)

Some raw records arrive with no industry value. For these, a local LLM infers the missing industry from the business's NAICS code and company name. This runs as a batch enrichment step during ingestion, before a business ever reaches the feed, not as a live call in the request path, consistent with the "fast and error-free" goals in Section 0.

#### Business contact lookup (internal micro-app, POC in progress)

Unlike every other integration in this section, this one is **not** a batch ingestion step, it runs live, at reveal time. A micro-app is in progress (POC stage) that looks up a business's phone number via the Google Places API and its email by scraping the website Google Places returns. Cost is $0.032 per lookup, affordable at current scale.

We are deliberately not pre-building a contact database ahead of time, running this lookup for every ingested business regardless of broker interest would be far more expensive than looking it up only for businesses a broker actually reveals.

This creates one real tension worth resolving explicitly: the MVP requirement to hide businesses with no findable contact info from the feed (Section 1.2) means we need to know contact-info availability *before* a broker ever clicks reveal, which pushes this lookup earlier than "reveal time" for at least a first pass. The proposed resolution: run the lookup once, as each business is being considered for the feed (not for the entire historical backlog at once, only for businesses actually entering rotation), cache the result (`business_contact_lookups` table, Section 2), and have both the feed-eligibility check and the later reveal action read from that same cache. This means the $0.032 cost is paid once per business, not once per feed-check plus again per reveal, and not once per broker who reveals the same business.

## 2. Database schema

### `businesses`
| Column | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `name` | text, nullable | at least one of `name` / `owner_name` is always present, enforced by a CHECK constraint (`name IS NOT NULL OR owner_name IS NOT NULL`); neither is guaranteed alone |
| `owner_name` | text, nullable | same guarantee as above |
| `city` | text | |
| `state` | text | |
| `address` | text | full street address, only shown post-reveal |
| `industry` | text | backfilled by the local LLM enrichment step (Section 1.3) when missing from the raw source |
| `loan_estimate_low` | numeric, nullable | see the loan estimate methodology section |
| `loan_estimate_high` | numeric, nullable | |
| `created_at` / `updated_at` | timestamptz | |

**Entity matching (MVP limitation):** there's currently no fuzzy matching across data sources. Two ingested records merge into one business only on an **exact** name match; anything less than exact (e.g., a trailing "LLC") stays as separate, unmerged business records. Building real entity-resolution logic is out of scope for the August 15 MVP target.

### `gov_contract_wins`
| Column | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `business_id` | FK -> businesses | |
| `award_id` | text, **unique** | natural key from USASpending, used for idempotent upsert |
| `award_amount` | numeric | |
| `awarding_agency` | text | |
| `funding_agency` | text | |
| `start_date` / `end_date` | date | |
| `award_description` | text | |
| `product_service_code` | text | |
| `recipient_name` | text | |
| `recipient_address` | text | |
| `state_or_territory` | text | |
| `ingested_at` | timestamptz | |

### `raw_ucc_filings` (staging)
| Column | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `source_state` | text | CO / CT / CA / AZ |
| `raw_payload` | JSONB | untouched record as delivered |
| `source_filing_id` | text | the state's own raw ID field, before renaming |
| `ingested_at` | timestamptz | |
| `processed_at` | timestamptz, nullable | |
| `processing_status` | enum('pending','processed','error') | |
| `processing_error` | text, nullable | |

### `ucc_liens` (normalized, serves both MCA and non-MCA)
| Column | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `business_id` | FK -> businesses | |
| `raw_filing_id` | FK -> raw_ucc_filings | traceability back to source |
| `filing_id` | text | the natural key per state (see mapping table above) |
| `state_or_territory` | text | |
| `status` | enum('active','terminated') | **only 'active' populated for MVP**; termination tracking is fast-follow (Section 1.1), column kept for that future work |
| `is_mca` | boolean | set by the classification step, not the source data |
| `filing_date` | date | most recent filing date |
| `lapse_date` | date | drives the "Liens" sort mode (Section 1.2): soonest lapse date first, taking the minimum across a business's liens when there's more than one |
| `termination_date` | date, nullable | not populated for MVP |
| `debtor_org` | text | |
| `debtor_name` | text | |
| `debtor_address_1` | text | |
| `debtor_address_2` | text | |
| `lender_org` | text | |
| `lender_address` | text | |
| `collateral_1` | text, nullable | only populated for states where the source has it |
| `collateral_2` | text, nullable | |
| `data_field_3` | numeric, nullable | per-lien loan estimate, min. Derived from NAICS code plus a formula, in $0.1MM increments. Name is a placeholder pending confirmation; precision may need 4 to 6 digits depending on final min/max bounds. |
| `data_field_4` | numeric, nullable | per-lien loan estimate, max. Same notes as `data_field_3`. |
| `ingested_at` / `updated_at` | timestamptz | |

**Unique constraint**: `(source_state, filing_id)`, this is what makes ingestion idempotent, re-running a state's feed updates existing rows instead of duplicating them.

### `mca_lenders` (classification lookup)
| Column | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `lender_name_normalized` | text | |
| `aliases` | JSONB array | name variants, LLC shells |
| `active` | boolean | |
| `added_at` | timestamptz | |

### `business_contact_lookups` (cache for the contact lookup micro-app)
| Column | Type | Notes |
|---|---|---|
| `business_id` | FK -> businesses, unique | one cached result per business |
| `phone` | text, nullable | from Google Places API |
| `email` | text, nullable | from scraping the website Google Places returns |
| `lookup_cost` | numeric | $0.032 per lookup at current pricing |
| `fetched_at` | timestamptz | |
| `lookup_status` | enum('found','not_found','error') | drives the feed-visibility rule: businesses with no found phone or email are excluded from `/api/v1/feed` entirely |

This table is what both the feed-eligibility check and the reveal action read from, so the lookup is paid for once per business, not once per broker who reveals it and not separately for the feed check versus the reveal.

### `signals_flexible` (pending-schema signals: SBA, Building Permit, FMCSA, Import/Export, Franchise Registration)
| Column | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `business_id` | FK -> businesses | |
| `signal_type` | enum('sba_maturity','building_permit','fmcsa_dot_authority','import_export_activity','franchise_registration') | |
| `detected_at` | timestamptz | |
| `source` | text | |
| `is_active` | boolean | |
| `detail` | JSONB | provisional field bag until schema is confirmed and promoted to its own table |
| `ingested_at` | timestamptz | |

### `brokers`
| Column | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `name` | text | |
| `email` | text, unique | |
| `username` | text, unique | admin-generated, no self-serve signup for MVP |
| `password_hash` | text | never store plaintext |
| `must_reset_password` | boolean | can be set true by an admin to force a reset on next login |
| `saved_filters` | JSONB | industry, state, loan size band, signal type |
| `last_seen_at` | timestamptz | drives "new since last visit" |
| `created_at` | timestamptz | |

### `password_reset_tokens`
| Column | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `broker_id` | FK -> brokers | |
| `token` | text, unique | |
| `expires_at` | timestamptz | |
| `used_at` | timestamptz, nullable | |

### `reveals`
| Column | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `broker_id` | FK -> brokers | |
| `business_id` | FK -> businesses | |
| `revealed_at` | timestamptz | |
| `outcome_status` | enum('contacted','responded','qualified','funded','dead'), nullable | **visible only to the broker who set it**, per the P0 item in the feedback doc, never exposed to other brokers or in any shared view |

**Unique constraint**: `(broker_id, business_id)`, enforces idempotent reveal at the DB level.

### `reveal_signal_snapshots`
| Column | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `reveal_id` | FK -> reveals | |
| `signal_source_table` | text | `gov_contract_wins` / `ucc_liens` / `signals_flexible` |
| `signal_source_id` | UUID | |
| `snapshot` | JSONB | full copy of the signal's fields at reveal time |

A JSONB snapshot avoids needing a fragile polymorphic foreign key across three different signal tables, and protects the analytics use case even if a signal's source table changes shape later (e.g., when a pending signal gets promoted to its own normalized table).

### `feed_impressions`
| Column | Type | Notes |
|---|---|---|
| `broker_id` | FK -> brokers | |
| `business_id` | FK -> businesses | |
| `first_seen_at` | timestamptz | |

**Unique constraint**: `(broker_id, business_id)`.

### `reveal_context`
| Column | Type | Notes |
|---|---|---|
| `reveal_id` | FK -> reveals | |
| `filter_industry` / `filter_state` / `filter_loan_size_band` / `filter_signal_type` | text | the broker's active filters at reveal time |

---

## 3. ER diagram

```mermaid
erDiagram
    businesses ||--o{ gov_contract_wins : has
    businesses ||--o{ ucc_liens : has
    businesses ||--o{ signals_flexible : has
    businesses ||--o{ reveals : "revealed via"
    businesses ||--o{ feed_impressions : "shown in"
    businesses ||--o| business_contact_lookups : "cached contact for"

    raw_ucc_filings ||--o| ucc_liens : "processed into"
    mca_lenders ||--o{ ucc_liens : classifies

    brokers ||--o{ reveals : makes
    brokers ||--o{ feed_impressions : sees
    brokers ||--o{ reveal_context : "filters at reveal"
    brokers ||--o{ password_reset_tokens : requests

    reveals ||--o{ reveal_signal_snapshots : captures
    reveals ||--o| reveal_context : "logged with"

    businesses {
        uuid id PK
        text name
        text owner_name
        text city
        text state
        text address
        text industry
        numeric loan_estimate_low
        numeric loan_estimate_high
    }

    gov_contract_wins {
        uuid id PK
        uuid business_id FK
        text award_id UK
        numeric award_amount
        text awarding_agency
        date start_date
        date end_date
    }

    ucc_liens {
        uuid id PK
        uuid business_id FK
        uuid raw_filing_id FK
        text filing_id
        text state_or_territory
        text status
        boolean is_mca
        date filing_date
        date lapse_date
        date termination_date
        text collateral_1
        text collateral_2
        numeric data_field_3
        numeric data_field_4
    }

    raw_ucc_filings {
        uuid id PK
        text source_state
        jsonb raw_payload
        text processing_status
    }

    mca_lenders {
        uuid id PK
        text lender_name_normalized
        jsonb aliases
    }

    business_contact_lookups {
        uuid business_id FK
        text phone
        text email
        numeric lookup_cost
        text lookup_status
    }

    signals_flexible {
        uuid id PK
        uuid business_id FK
        text signal_type
        jsonb detail
    }

    brokers {
        uuid id PK
        text name
        text email UK
        text username UK
        text password_hash
        jsonb saved_filters
        timestamptz last_seen_at
    }

    password_reset_tokens {
        uuid id PK
        uuid broker_id FK
        text token UK
        timestamptz expires_at
    }

    reveals {
        uuid id PK
        uuid broker_id FK
        uuid business_id FK
        timestamptz revealed_at
        text outcome_status
    }

    reveal_signal_snapshots {
        uuid id PK
        uuid reveal_id FK
        text signal_source_table
        uuid signal_source_id
        jsonb snapshot
    }

    feed_impressions {
        uuid broker_id FK
        uuid business_id FK
        timestamptz first_seen_at
    }

    reveal_context {
        uuid reveal_id FK
        text filter_industry
        text filter_state
        text filter_loan_size_band
        text filter_signal_type
    }
```

---

## 4. Indexing strategy

| Table | Index | Why |
|---|---|---|
| `businesses` | `(state, industry)` | the two most common feed filter columns, combined index avoids a full scan when both are set |
| `businesses` | `(loan_estimate_low, loan_estimate_high)` | supports the loan-size-band filter |
| `gov_contract_wins` | unique on `award_id` | idempotent upsert |
| `gov_contract_wins` | `business_id` | joins back to feed queries |
| `ucc_liens` | unique on `(source_state, filing_id)` | idempotent upsert |
| `ucc_liens` | `(business_id, is_mca)` | serves the MCA/Non-MCA split the front end queries; `status` dropped from this index for now since MVP only ever populates `'active'`, revisit once termination tracking ships |
| `ucc_liens` | `(business_id, lapse_date)` | serves the "Liens" sort mode: finding a business's soonest lapse date across its liens |
| `raw_ucc_filings` | `(source_state, processing_status)` | lets the ingestion job quickly find unprocessed or errored records per state without scanning the whole staging table |
| `signals_flexible` | `(business_id, signal_type)` | |
| `gov_contract_wins` | `(business_id, start_date)` | serves the "Government contract wins" sort mode |
| `business_contact_lookups` | unique on `business_id` | one cached lookup per business, and the lookup this index serves gates both feed visibility and the reveal action |
| `reveals` | unique on `(broker_id, business_id)` | idempotency, doubles as the lookup index for "has this broker revealed this business" |
| `reveals` | `business_id` | supports the global reveal-count aggregation (`count(distinct broker_id)`) |
| `feed_impressions` | unique on `(broker_id, business_id)` | idempotency for first-seen tracking |
| `brokers` | unique on `email` | |
| `brokers` | unique on `username` | login lookup |
| `password_reset_tokens` | unique on `token` | |

---

## 5. Reliability notes tied to "fast and error-free"

- **All ingestion is idempotent by natural key** (`award_id`, `(source_state, filing_id)`, `(broker_id, business_id)`), so re-running a job after a partial failure never creates duplicates, it's always safe to retry.
- **Raw-then-processed staging** for UCC data specifically means a bug found in one state's mapping (as already happened once between Colorado and Connecticut) can be fixed and reprocessed from `raw_ucc_filings` without re-fetching from the source, faster recovery, no dependency on the state government's site being available again at the exact moment you need to fix a bug.
- **No live third-party calls on the request path.** The broker-facing API only ever reads from our own indexed Postgres tables. This is what actually makes the product "fast," latency is bounded by our own database, not by USASpending's API or a state UCC portal's uptime.
- **`processing_status` and `processing_error` columns on `raw_ucc_filings`** give ingestion jobs a built-in retry/dead-letter mechanism: failed records are visible and reprocessable, not silently dropped.
- **Deal status privacy is enforced at the API layer, not just the UI**: `outcome_status` should only ever be returned in a response scoped to the requesting broker's own `broker_id`, never joined into any other broker's feed or the aggregate reveal count.

---

## 6. Loan estimate methodology (`loan_estimate_low` / `loan_estimate_high`)

Per-signal best-guess formulas, each tied to a field we actually have rather than an arbitrary number. This is the pre-seed step the feedback doc calls for; broker-corrected real loan amounts collected over time should eventually train a proper estimation model to replace these heuristics.

| Signal | Field used | Logic | Formula |
|---|---|---|---|
| **Government Contract Win(s)** | `award_amount`, contract duration (`start_date`→`end_date`) | Businesses often need working capital to bridge payroll/materials before the government pays out (net-30/60/90 terms). Estimate ~2–3 months of the contract's monthly run rate. | `monthly_value = award_amount / duration_months`; range = `2× to 3× monthly_value` |
| **SBA Maturity** | `original_loan_amount` | Businesses refinancing a maturing SBA loan typically need a similar or somewhat larger amount, since they've grown since the original loan. | `1.0× to 1.3× original_loan_amount` |
| **Building Permit** | `permit_value` | Businesses rarely finance 100% of a build-out with debt; a meaningful chunk is self-funded equity. | `0.5× to 0.8× permit_value` |
| **Franchise Registration** | `min_investment`, `max_investment` | This is the one signal where the field is basically the answer already. Franchisees typically finance 70–80% of total investment, rest is equity. | `0.7× min_investment to 0.8× max_investment` |
| **Import/Export Activity** | `shipment_value` (90-day) | Trade finance need is usually sized to cover inventory float, roughly 1–2 months of goods in transit before they're sold. | monthly = `shipment_value / 3`; range = `1× to 2× monthly` |
| **FMCSA/DOT Authority Granted** | none numeric yet | No dollar field exists here. New authority usually signals fleet expansion, and equipment financing for trucks runs in a fairly standard band regardless of company specifics. | flat default band, e.g. `$75k–$250k`, until a fleet-size field is ever added |
| **MCA Liens / Non-MCA Liens** | `naics_code` (business-level) | **Superseded by a confirmed approach** (this replaces the earlier flat-band heuristic): generate a loan estimate per lien from its NAICS code plus a formula, in $0.1MM increments. Stored per lien as `data_field_3` (min) and `data_field_4` (max) on `ucc_liens`, field names and exact precision (likely 4 to 6 digits) still pending confirmation with the data team. This produces a real, NAICS-grounded estimate rather than the earlier lien-count-based severity proxy. | Formula itself (mapping NAICS code to a min/max range) is pending confirmation from the data team; once confirmed, apply per lien. When a business has multiple liens, use the widest range across them, same rule as combining across signal types below. |

**When multiple signals are active on one business** (the common case), the business-level range should be the **widest single-signal range** (highest low, highest high across all active signals), not a sum across signals, summing would double-count the same underlying capital need seen from multiple angles.

**Future enhancement, not v1: property-value-based lien estimation.** It's tempting to estimate a max loan from a lien's collateral by pulling the pledged property's assessed value and applying a typical commercial LTV, this is a legitimate technique, but doesn't apply broadly here: UCC filings (which is what our lien signals are) are the mechanism for *personal property* collateral (inventory, equipment, receivables), not real estate, which files as a mortgage/deed of trust in a completely separate county system we don't ingest. The collateral descriptions we actually see ("All accounts receivable and inventory," "CNC fabrication equipment") confirm this, they're essentially never real property. This approach would need: (1) a new county assessor data integration, (2) a text-classification step on `collateral_1`/`collateral_2` to detect the rare cases where collateral is actually real property, and (3) would still only apply to Colorado today, the only state with populated collateral fields. Worth a P2/P3 backlog item, not part of the core loan-estimate mechanism.

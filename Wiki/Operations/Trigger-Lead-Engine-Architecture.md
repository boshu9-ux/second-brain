---
title: Trigger Lead Engine Architecture
type: sop
created: 2026-08-16
updated: 2026-08-16
owner: Data Engineering
status: verified
tags: [architecture, leads, database]
sources:
  - "[[RAW/Projects/Trigger_Lead_Engine_API_and_DB_Design.md]]"
stale_after: 60d
---

# Trigger Lead Engine Architecture

Technical system design for high-throughput real estate signal ingestion and automated scoring.

## System Architecture
- **Ingestion Workers**: Microservices monitoring municipal permit filings, tax delinquency registries, and zoning board agendas.
- **Relational Core**: PostgreSQL database storing normalized parcels, ownership entities, and signal events.
- **Scoring Pipeline**: Rules engine matching parcel traits against buyer thesis parameters.

## Related Concepts
- [[sop-deal-lead-evaluation]]
- [[Outbound Lead Generation]]
- [[Pipeline-Monitoring-Design]]

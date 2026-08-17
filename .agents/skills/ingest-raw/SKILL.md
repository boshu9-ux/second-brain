---
name: ingest-raw
description: Ingest internal operational data and SOPs from RAW/ into Wiki/
---

# Prompt A: Ingest Internal Workflows (RAW/)

Use this skill when adding new company workflows, team notes, or updating baseline documentation.

## Task
Ingest RAW Operational Data

## Instructions
1. Read the specified file in `RAW/` without modifying it.
2. Extract the core steps, tooling dependencies, owner roles, and known failure points.
3. Update or create the corresponding high-level map in `Wiki/` (e.g., `Wiki/Operations/Onboarding-Map.md`).
4. Cross-link any mentioned tools or internal methodologies with existing Wiki concepts using `[[Wiki-Links]]`.
5. Update `Wiki/Index.md` if a new high-level map or topic is added.
6. Report a 3-bullet summary of what was indexed.

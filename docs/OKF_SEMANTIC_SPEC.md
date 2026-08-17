# Open Knowledge Format (OKF) & Enterprise Semantic Architecture Specification

This document defines the formal integration of **Google's Open Knowledge Format (OKF)**, **Ontological Grounding**, **Context Graphs**, the **Semantic Layer**, and **Graph-Aware Model Context Protocol (MCP)** within the 3-Drawer Second Brain system.

---

## 1. The 5-Layer Stack Architecture

```mermaid
graph TD
    subgraph Layer1 ["1. Authoring Substrate (Google OKF / Obsidian)"]
        MD["Markdown Entity Files (.md)"]
        YAML["Structured YAML Frontmatter"]
        LINKS["[[Wiki-Links]] / Typed Edges"]
    end

    subgraph Layer2 ["2. Ontological Grounding (Schema Enforcement)"]
        SCHEMA["ontology/schema.json"]
        SHACL["Structural Constraints & Required Attributes"]
        LINT["CI/CD Link & Schema Linter"]
    end

    subgraph Layer3 ["3. Knowledge Graph Topology"]
        KG["Relational In-Memory / Triplestore Index"]
        MULTI["Multi-Hop Path Discovery"]
    end

    subgraph Layer4 ["4. Operational Context & Semantic Layer"]
        METRICS["MetricFlow / dbt Definitions"]
        TEL["Active Telemetry & Data Freshness (stale_after)"]
        LOG["Decision Traces (log.md / ADRs)"]
    end

    subgraph Layer5 ["5. Runtime Transport & MCP"]
        MCP["Model Context Protocol Endpoints"]
        AGENT["Autonomous AI Agent Window (Zero-Hallucination)"]
    end

    Layer1 --> Layer2
    Layer2 --> Layer3
    Layer3 --> Layer4
    Layer4 --> Layer5
```

---

## 2. Google Open Knowledge Format (OKF) Standards

Every knowledge asset in `Wiki/` is a node represented as a `.md` file with standardized YAML frontmatter.

### Frontmatter Schema Specification

```yaml
---
id: concept-outbound-lead-gen
title: Outbound Lead Generation
type: concept # [concept, framework, sop, metric, policy, data_asset, decision_trace, index]
created: YYYY-MM-DD
updated: YYYY-MM-DD
owner: Knowledge Operations # Team or Role responsible for accuracy
status: verified # [draft, in_review, verified, deprecated, distilled]
tags: [sales, outbound, growth]
sources:
  - "[[Clippings/01-i-cracked-consistent-outbound-transcript.md]]"
stale_after: 90d # Freshness SLA
upstream: []
downstream:
  - "[[Wiki/Operations/sop-deal-lead-evaluation.md]]"
---
```

---

## 3. Ontological Entity Taxonomy

| Type | Directory Location | Primary Purpose | Required Attributes |
| :--- | :--- | :--- | :--- |
| `concept` | `Wiki/Concepts/` | Atomic conceptual definition | `title`, `type`, `created`, `owner`, `sources` |
| `framework` | `Wiki/Frameworks/` | Multi-step mental model or architecture | `title`, `type`, `created`, `owner`, `sources` |
| `sop` | `Wiki/Operations/` | Operational procedure & workflow | `title`, `type`, `created`, `owner`, `sources` |
| `metric` | `Wiki/Metrics/` | Definitional metric in the Semantic Layer | `title`, `type`, `calculation`, `owner`, `stale_after` |
| `policy` | `Wiki/Policies/` | Governance rule or legal requirement | `title`, `type`, `created`, `owner` |
| `data_asset` | `Wiki/Data-Assets/`| Warehouse table, dataset, or schema | `title`, `type`, `schema_location`, `owner` |
| `decision_trace`| `Wiki/Decisions/` | Architecture Decision Record / `log.md` | `title`, `type`, `decided_date`, `approvers` |

---

## 4. Operational Context Graph & Decision Traces

A static knowledge graph answers **"What is connected to what?"**  
The **Context Graph** answers **"Is this operational truth right now, and why was this decided?"**

- **Data Freshness (`stale_after`)**: If an agent references a metric or SOP past its freshness window, the context graph alerts the agent to re-verify.
- **Decision Lineage (`log.md` / `Wiki/Decisions/`)**: Captures historical rationale, trade-offs, and approvals for every breaking change.
- **Lineage Edges (`upstream` / `downstream`)**: Tracks data flow from raw warehouse assets to operational SOPs.

---

## 5. Web Frontend & MCP Integration

The web application [`second_brain_explorer.html`](file:///c:/Users/BXEC/personal_projects/second_brain/second_brain_explorer.html) and Antigravity MCP tools interact seamlessly:
1. **Interactive Reader**: Real-time rendering with `[[Wiki-Link]]` resolution.
2. **Interactive Canvas Graph**: Force-directed layout dynamically color-coded by ontological type.
3. **Agent Ops Workbench**: Direct UI buttons for `Ingest RAW`, `Ingest Clippings`, `Gap Analysis`, and `Ontology Audit`.

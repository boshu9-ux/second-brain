---
title: Context Graph & Semantic Layer
type: concept
created: 2026-08-16
updated: 2026-08-16
owner: Data Engineering
status: verified
tags: [ontology, graphs, okf, semantic-layer]
sources:
  - "[[Wiki/Index.md]]"
stale_after: 90d
---

# Context Graph & Semantic Layer

A Context Graph pairs a static relational knowledge graph with active operational telemetry, decision history, and data lineage.

## The 5-Layer Stack
1. **Authoring Substrate**: Plain Markdown files with YAML frontmatter (**Google OKF**).
2. **Ontological Grounding**: Schema validation enforcing entity types (`concept`, `sop`, `metric`, `framework`).
3. **Knowledge Graph**: Materialized node and edge topology across directories.
4. **Context Graph Layer**: Active freshness flags (`stale_after`), citations, and `log.md` decision traces.
5. **Runtime Transport**: Model Context Protocol (**MCP**) graph traversal tools.

## Related Concepts
- [[3-Drawer Knowledge Model]]
- [[Claude Skills Architecture]]

---
title: Kiln Outbound Intelligence Agent Codebase Map
type: data_asset
created: 2026-08-16
updated: 2026-08-16
owner: AI Engineering
status: verified
tags: [repo, codebase, ai-agents, outbound, python]
sources:
  - "[[Wiki/Frameworks/Kiln-Agent-Architecture.md]]"
repo_path: "C:/Users/BXEC/personal_projects/kiln"
stale_after: 60d
---

# 🤖 Kiln Outbound Intelligence Agent Codebase

Operational map and architecture reference for the **Kiln** autonomous outbound agent repository.

## 🛠️ Repository Metadata
- **Local Path**: `C:\Users\BXEC\personal_projects\kiln`
- **Primary Stack**: Python, LangGraph / State Machine, Playwright, Anthropic API
- **Purpose**: Autonomous signal-driven outbound targeting and lead qualification for solopreneurs.

## 📁 Key Architecture & Modules
- `/src/agent/`: Core loop controller implementing `observe -> orient -> decide -> act`.
- `/src/tools/`: Web scrapers, company signal extractors, and email draft generators.
- `/src/memory/`: Rolling context summarizer and SQLite state persistence.

## 🔗 Related Second Brain Context
- [[Kiln Autonomous Agent Architecture]]
- [[AI Engineering & Agent Architecture Map of Content]]
- [[Outbound Lead Generation]]
- [[Claude Skills Architecture]]

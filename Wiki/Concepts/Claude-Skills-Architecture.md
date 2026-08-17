---
title: Claude Skills Architecture
type: concept
created: 2026-08-16
updated: 2026-08-16
owner: AI Architecture
status: verified
tags: [ai, agents, skills, anthropic]
sources:
  - "[[Clippings/Transcripts/8-claude-skills-local-businesses-transcript.md]]"
stale_after: 90d
---

# Claude Skills Architecture

A skill is a self-contained folder containing instructions, scripts, and references that equip an autonomous AI agent with domain expertise.

## Architectural Principles
- **Progressive Disclosure**: Only skill names and descriptions are injected into the agent's initial context window. The complete `SKILL.md` body is loaded only when the agent decides to trigger it.
- **Atomic Tool Bundles**: Each skill encapsulates targeted scripts, reference documents, and step-by-step procedures.
- **Hierarchical Priority**: Workspace customizations override global configurations.

## Related Concepts
- [[Context Graph & Semantic Layer]]
- [[Voice AI Loop & State Machine]]
- [[Kiln-Agent-Architecture]]

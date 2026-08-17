---
name: ingest-clippings
description: Ingest and distill external articles and web clips from Clippings/ into atomic Wiki/ notes
---

# Prompt B: Ingest External Articles (Clippings/)

Use after saving articles with the Obsidian Clipper extension.

## Task
Ingest External Clipping

## Instructions
1. Analyze the specified clipping in `Clippings/` for novel ideas, frameworks, and actionable tactics.
2. Identify which concepts deserve a dedicated atomic note vs. updating existing notes in `Wiki/`.
3. For each new concept:
   - Create a file in `Wiki/` (under `Wiki/Concepts/` or `Wiki/Frameworks/`) using proper YAML frontmatter and `[[Wiki-Links]]`.
   - Provide a concise explanation, direct takeaways, and reference back to the clipping in `sources`.
4. Update `Wiki/Index.md` (or relevant MOC / Map of Content) to include the new concept.
5. Add a processed tag (`status: distilled`) to the clipping's frontmatter (or move it to `Archive/` if requested).
6. Report a summary of created or updated notes.

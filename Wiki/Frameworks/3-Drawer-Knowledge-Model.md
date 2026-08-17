---
title: 3-Drawer Knowledge Model
type: framework
created: 2026-08-16
updated: 2026-08-16
owner: Knowledge Operations
status: verified
tags: [framework, pkm, second-brain]
sources:
  - "[[Wiki/Index.md]]"
stale_after: 180d
---

# 3-Drawer Knowledge Model

The 3-Drawer Model organizes enterprise and personal knowledge into strict functional boundaries:

```
second-brain/
├── RAW/        (Drawer 1: Immutable Ground Truth)
├── Clippings/  (Drawer 2: Unprocessed External Influx)
├── Wiki/       (Drawer 3: Modular Synthesized Knowledge)
└── Archive/    (Fully distilled historical files)
```

## Drawer Rules
1. **RAW/ is Immutable**: Represents existing company SOPs and baseline state. Never overwritten without explicit review.
2. **Clippings/ is Fleeting**: External articles and transcripts saved for analysis. Marked with `status: distilled` upon indexing.
3. **Wiki/ is Living**: Atomic notes cross-linked with `[[Wiki-Links]]`.

## Related Concepts
- [[Context Graph & Semantic Layer]]
- [[Outbound Lead Generation]]

# 🧠 3-Drawer Second Brain & OKF Knowledge Engine

An automated, open-standard **Second Brain** and **Context Graph** repository built on the **3-Drawer Knowledge Architecture**, **Google's Open Knowledge Format (OKF)**, and **Antigravity AI Agent Skills**.

---

## 🌟 Features

- 🗄️ **The 3-Drawer Architecture**:
  - `RAW/` (Drawer 1: Immutable Ground Truth) — Baseline internal procedures, project specs, and operational data.
  - `Clippings/` (Drawer 2: Unprocessed External Influx) — Articles, newsletters, and video transcripts captured for distillation.
  - `Wiki/` (Drawer 3: Synthesized Living Knowledge Base) — Modular, atomic notes interconnected with `[[Wiki-Links]]`.
  - `Archive/` — Fully distilled and historical reference material.
- 📐 **Google Open Knowledge Format (OKF) & Ontological Grounding**: Standardized YAML frontmatter enforcing semantic entity types (`concept`, `framework`, `sop`, `metric`, `data_asset`) with freshness SLAs (`stale_after`).
- 🌐 **Interactive Web Explorer & Force-Directed Context Graph (`second_brain_explorer.html`)**: Single-page web UI featuring real-time Markdown rendering, bi-directional backlinks, radial constellation graph visualization, and an Agent Operations Workbench.
- 🤖 **Antigravity AI Agent Workflows**: Built-in skills (`ingest-raw`, `ingest-clippings`, `gap-analysis`) for autonomous distillation and strategic cross-examination.
- 🩺 **Automated Vault Health Validator (`scripts/validate_vault.py`)**: Instant auditing of link integrity, schema shapes, and context graph metrics.

---

## 🚀 Quick Start

### 1. Run the Web Application
No build step or Node.js required. Start a local server:

```bash
python -m http.server 8000
```

Open your browser to **`http://localhost:8000/second_brain_explorer.html`**.

---

### 2. Validate Vault Health & Links
Run the Python ontology linter to ensure 100% schema compliance and check for broken `[[Wiki-Links]]`:

```bash
python scripts/validate_vault.py
```

---

### 3. Rebuild Live Graph Cache
If you add or edit Markdown notes, regenerate the standalone dataset cache:

```bash
python scripts/build_vault_data.py
```

---

## 🤖 Antigravity AI Agent Skills

This vault includes automated workspace skills under `.agents/skills/`:

| Skill | Purpose | Command / Prompt |
| :--- | :--- | :--- |
| **`ingest-raw`** | Ingests internal operational notes and generates OKF-compliant SOPs in `Wiki/Operations/`. | `prompts/ingest-raw.md` |
| **`ingest-clippings`** | Distills external research and transcripts into atomic concepts in `Wiki/Concepts/`. | `prompts/ingest-clippings.md` |
| **`gap-analysis`** | Cross-examines RAW ground truth against Wiki best practices to identify strategic friction. | `prompts/gap-analysis.md` |

---

## 📁 Repository Structure

```
second-brain/
├── .agentrules                # Global AI Knowledge Operations Agent instructions
├── .agents/skills/            # Antigravity autonomous agent skills
├── docs/                      # OKF Semantic Specification & architecture docs
├── ontology/schema.json       # JSON Schema defining frontmatter shapes
├── prompts/                   # Ready-to-run prompt templates for agent operations
├── scripts/
│   ├── build_vault_data.py    # Compiles active notes into browser dataset
│   └── validate_vault.py      # Schema linter & context graph validator
├── RAW/                       # Drawer 1: Baseline SOPs & Specs
├── Clippings/                 # Drawer 2: Transcripts & External Articles
├── Wiki/                      # Drawer 3: Modular Atomic Concepts & Frameworks
│   ├── Index.md               # Central Map of Content (Master MOC)
│   ├── Concepts/              # Atomic concept notes & Domain MOCs
│   ├── Frameworks/            # System designs & mental models
│   └── Operations/            # Standard operating procedures & repo maps
├── Archive/                   # Historical and distilled files
└── second_brain_explorer.html # Interactive web explorer & Context Graph UI
```

---

## 📜 License
MIT License. Free to use, adapt, and build upon.

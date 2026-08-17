#!/usr/bin/env python3
"""
OKF & Ontology Vault Linter and Context Graph Validator.
Validates YAML frontmatter, link integrity, and reports graph connectivity metrics.
"""

import os
import re
import sys
import json
from pathlib import Path

# Ensure UTF-8 stdout encoding on Windows
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

VAULT_ROOT = Path(__file__).resolve().parent.parent
TARGET_DRAWERS = {"Wiki", "RAW", "Clippings", "Archive"}

def normalize_key(name):
    """Normalize note name for flexible Obsidian wiki-link matching."""
    return re.sub(r"[\s\-_]+", " ", name.lower()).strip()

def parse_frontmatter(content):
    if not content.startswith("---"):
        return {}, content
    parts = content.split("---", 2)
    if len(parts) < 3:
        return {}, content
    
    yaml_text = parts[1]
    body = parts[2]
    
    meta = {}
    for line in yaml_text.strip().split("\n"):
        if ":" in line:
            key, val = line.split(":", 1)
            key = key.strip()
            val = val.strip()
            if val.startswith("[") and val.endswith("]"):
                val = [item.strip().strip("'\"") for item in val[1:-1].split(",") if item.strip()]
            meta[key] = val
    return meta, body

def validate_vault():
    print(f"[INFO] Validating Second Brain Vault at: {VAULT_ROOT}")
    
    md_files = list(VAULT_ROOT.rglob("*.md"))
    # Only evaluate files inside the 3-drawers
    vault_notes = [
        f for f in md_files 
        if any(drawer in f.parts for drawer in TARGET_DRAWERS) and not f.name.startswith(".")
    ]
    
    print(f"[INFO] Found {len(vault_notes)} Markdown notes in active drawers.")
    
    titles_map = {}
    links_graph = {}
    errors = []
    warnings = []
    
    # 1. Index titles and relative paths
    for note_path in vault_notes:
        rel_path = note_path.relative_to(VAULT_ROOT).as_posix()
        try:
            content = note_path.read_text(encoding="utf-8")
        except Exception as e:
            errors.append(f"Could not read {rel_path}: {e}")
            continue
            
        meta, body = parse_frontmatter(content)
        title = meta.get("title")
        if not title:
            h1 = re.search(r"^#\s+(.+)$", body, re.MULTILINE)
            title = h1.group(1).strip() if h1 else note_path.stem
            
        norm_title = normalize_key(title)
        norm_stem = normalize_key(note_path.stem)
        norm_rel = normalize_key(rel_path.replace(".md", ""))
        
        titles_map[norm_title] = rel_path
        titles_map[norm_stem] = rel_path
        titles_map[norm_rel] = rel_path
        
        # Check required OKF fields for Wiki notes
        if "Wiki" in note_path.parts:
            if "type" not in meta:
                warnings.append(f"[{rel_path}] Missing 'type' in frontmatter.")
            if "owner" not in meta:
                warnings.append(f"[{rel_path}] Missing 'owner' in frontmatter.")
                
        # Find links
        links = re.findall(r"\[\[(.*?)\]\]", content)
        clean_links = [l.split("|")[0].strip().replace(".md", "") for l in links]
        links_graph[rel_path] = clean_links

    # 2. Check for broken links
    broken_links = []
    total_edges = 0
    for rel_path, links in links_graph.items():
        for link in links:
            if link.startswith("..."):
                continue
            total_edges += 1
            norm_link = normalize_key(link)
            if norm_link not in titles_map and not any(norm_link in k for k in titles_map):
                broken_links.append((rel_path, link))

    print("\n" + "="*55)
    print(" VAULT HEALTH & CONTEXT GRAPH METRICS")
    print("="*55)
    print(f" * Total Active Nodes: {len(vault_notes)}")
    print(f" * Total Semantic Edges: {total_edges}")
    print(f" * Unresolved / Pending Links: {len(broken_links)}")
    print(f" * Schema Warnings: {len(warnings)}")
    print(f" * Critical Errors: {len(errors)}")
    
    if broken_links:
        print("\n[PENDING / EXTERNAL CITATIONS]")
        for src, link in broken_links[:8]:
            print(f"  - [{src}] -> [[{link}]]")
        if len(broken_links) > 8:
            print(f"  ... and {len(broken_links) - 8} more.")
            
    if not errors and not warnings and not broken_links:
        print("\n[SUCCESS] Vault is 100% OKF-compliant with zero broken links!")

if __name__ == "__main__":
    validate_vault()

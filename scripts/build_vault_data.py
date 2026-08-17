import os
import json
import re
from pathlib import Path

VAULT_ROOT = Path("c:/Users/BXEC/personal_projects/second_brain")
TARGET_DIRS = ["Wiki", "RAW", "Clippings", "Archive"]

def parse_frontmatter(content):
    meta = {}
    body = content
    if content.startswith("---"):
        parts = content.split("---", 2)
        if len(parts) >= 3:
            yaml_text = parts[1]
            body = parts[2]
            for line in yaml_text.strip().split("\n"):
                if ":" in line:
                    k, v = line.split(":", 1)
                    k = k.strip()
                    v = v.strip()
                    if v.startswith("[") and v.endswith("]"):
                        v = [item.strip().strip("'\"") for item in v[1:-1].split(",") if item.strip()]
                    meta[k] = v
    return meta, body

vault_data = {}

for target_dir in TARGET_DIRS:
    dir_path = VAULT_ROOT / target_dir
    if not dir_path.exists():
        continue
    for file_path in dir_path.rglob("*"):
        if file_path.is_file() and file_path.suffix in [".md", ".txt", ".html", ".pdf", ".docx", ".xlsx", ".csv", ".pptx", ".svg", ".png"]:
            if file_path.name.startswith("."):
                continue
            rel_path = file_path.relative_to(VAULT_ROOT).as_posix()
            
            content = ""
            title = file_path.stem
            note_type = "note"
            owner = "Knowledge Operations"
            created = "2026-08-16"
            tags = [target_dir.lower()]
            sources = []
            
            if file_path.suffix in [".md", ".txt"]:
                try:
                    raw_text = file_path.read_text(encoding="utf-8", errors="ignore")
                    meta, body = parse_frontmatter(raw_text)
                    content = raw_text
                    
                    title = meta.get("title")
                    if not title:
                        h1 = re.search(r"^#\s+(.+)$", body, re.MULTILINE)
                        title = h1.group(1).strip() if h1 else file_path.stem
                        
                    note_type = meta.get("type", "concept" if "Wiki/Concepts" in rel_path else ("sop" if "SOP" in rel_path else ("framework" if "Framework" in rel_path else "note")))
                    owner = meta.get("owner", "Knowledge Operations")
                    created = meta.get("created", "2026-08-16")
                    tags = meta.get("tags", [target_dir.lower(), note_type])
                    if isinstance(tags, str):
                        tags = [tags]
                    sources = meta.get("sources", [])
                except Exception as e:
                    content = f"Error reading file: {e}"
            else:
                # Binary / Media / Document file
                content = f"---\ntags: [{target_dir.lower()}, binary, asset]\ntype: data_asset\ncreated: 2026-08-16\nowner: Knowledge Operations\n---\n\n# {file_path.name}\n\n*Binary / Stored Asset: `{rel_path}`*\n\nFile Size: `{file_path.stat().st_size:,} bytes`"
                note_type = "data_asset"
                tags = [target_dir.lower(), "binary", file_path.suffix.replace(".", "")]
            
            category = target_dir
            if note_type == "note" and category == "RAW":
                note_type = "sop" if "sop" in rel_path.lower() else "data_asset"
            elif note_type == "note" and category == "Clippings":
                note_type = "clipping"
                
            vault_data[rel_path] = {
                "title": title,
                "category": category,
                "type": note_type,
                "created": created,
                "owner": owner,
                "tags": tags if isinstance(tags, list) else [str(tags)],
                "sources": sources if isinstance(sources, list) else [str(sources)],
                "content": content
            }

print(f"Compiled {len(vault_data)} total files from vault into vault_data.")

# Write vault_data.js for standalone inclusion
out_js = f"window.VAULT_DATA = {json.dumps(vault_data, indent=2)};\n"
(VAULT_ROOT / "vault_data.js").write_text(out_js, encoding="utf-8")
print("Saved to vault_data.js")

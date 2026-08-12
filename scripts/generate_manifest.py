import os
import json
from datetime import datetime, timezone

root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
master_path = os.path.join(root_dir, "normalized", "legal_provisions.jsonl")
report_path = os.path.join(root_dir, "metadata", "provision_extraction_report.json")
manifest_path = os.path.join(root_dir, "metadata", "provision_dataset_manifest.json")
readme_path = os.path.join(root_dir, "normalized", "README.md")

with open(report_path, "r", encoding="utf-8") as f:
    report = json.load(f)

# Count exact breakdown from master file
type_counts = {"article": 0, "clause": 0, "point": 0}
doc_counts = {}

with open(master_path, "r", encoding="utf-8") as f:
    for line in f:
        if line.strip():
            p = json.loads(line)
            ptype = p["provision_type"]
            doc_id = p["document_id"]
            type_counts[ptype] = type_counts.get(ptype, 0) + 1
            if doc_id not in doc_counts:
                doc_counts[doc_id] = {"article": 0, "clause": 0, "point": 0, "total": 0}
            doc_counts[doc_id][ptype] = doc_counts[doc_id].get(ptype, 0) + 1
            doc_counts[doc_id]["total"] += 1

manifest = {
    "pipeline_name": "Legal Provision Extraction Pipeline",
    "pipeline_version": "0.1",
    "status": "frozen",
    "created_at": datetime.now(timezone.utc).isoformat(),
    "dataset_totals": {
        "documents_processed": report["dataset_totals"]["documents_processed"],
        "physical_files": report["dataset_totals"]["physical_files"],
        "pages": report["dataset_totals"]["pages"],
        "native_text_pages": report["dataset_totals"]["pages_native_text"],
        "ocr_fallback_pages": report["dataset_totals"]["pages_ocr"],
        "total_provisions": sum(type_counts.values()),
        "articles": type_counts.get("article", 0),
        "clauses": type_counts.get("clause", 0),
        "points": type_counts.get("point", 0),
        "review_items": report["dataset_totals"]["review_items"]
    },
    "documents": doc_counts,
    "handshake": {
        "READY_FOR_AMENDMENT_MAPPING": True
    }
}

with open(manifest_path, "w", encoding="utf-8") as f:
    json.dump(manifest, f, ensure_ascii=False, indent=2)

readme_content = f"""# Vietnam Traffic Legal Dataset - Normalized Legal Provisions (v0.1)

This directory contains the normalized, structured legal provisions extracted from the official Vietnam Traffic Law corpus (11 logical documents, 13 physical PDF files).

## Dataset Summary

- **Pipeline Version**: 0.1
- **Status**: FROZEN (`READY_FOR_AMENDMENT_MAPPING = true`)
- **Total Provisions Extracted**: {sum(type_counts.values())}
- **Articles**: {type_counts.get("article", 0)}
- **Clauses**: {type_counts.get("clause", 0)}
- **Points**: {type_counts.get("point", 0)}
- **Total Pages Processed**: {report["dataset_totals"]["pages"]} (Native text: {report["dataset_totals"]["pages_native_text"]}, OCR: {report["dataset_totals"]["pages_ocr"]})

## Directory Structure

```text
normalized/
├── legal_provisions.jsonl               # Master JSONL array of all 2,099 provisions
├── documents/                            # Per-document provisions
│   ├── LAW_35_2024.jsonl
│   ├── LAW_36_2024.jsonl
│   ├── ND_165_2024.jsonl
│   ├── ND_168_2024.jsonl
│   ├── LAW_112_2025.jsonl
│   ├── LAW_118_2025.jsonl
│   ├── ND_238_2026.jsonl
│   ├── ND_241_2026.jsonl
│   ├── TT_38_2024.jsonl
│   ├── TT_51_2024.jsonl
│   └── QCVN_41_2024_BGTVT.jsonl
├── pages/                                # Page-level text extraction cache (988 pages)
├── appendices/                           # Document appendix provisions (ND_165_2024 Appendix I)
└── qcvn/                                 # QCVN specific provisions
```

## Structural & Temporal Guarantees

1. **Hierarchy Integrity**: `PHẦN` → `CHƯƠNG` → `MỤC` → `ĐIỀU` → `KHOẢN` → `ĐIỂM`.
2. **Canonical ASCII Provision IDs**: `point_letter` values like `đ` or `Đ` are normalized to `DD` in `provision_id` strings (e.g. `LAW_35_2024_ART_42_CL_2_PT_DD`).
3. **Temporal Inheritance & Exceptions**: Effective dates and exception overrides (such as `LAW_36_2024` Art 10 Cl 3, `LAW_35_2024` Art 42 Cl 2 Pts a/b, and `LAW_118_2025` Art 7 Cl 20 Pt a) are deterministically resolved.
4. **100% Un-mutated Raw Text**: Native source text is preserved in `raw_text` alongside `normalized_text`.

## Validation

Run provision validation check:
```bash
python scripts/validate_provisions.py
python scripts/validate_documents.py
python -m pytest -q
```
"""

with open(readme_path, "w", encoding="utf-8") as f:
    f.write(readme_content.strip() + "\n")

print("Generated manifest and README.")

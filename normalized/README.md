# Vietnam Traffic Legal Dataset - Normalized Legal Provisions (v0.1)

This directory contains the normalized, structured legal provisions extracted from the official Vietnam Traffic Law corpus (11 logical documents, 13 physical PDF files).

## Dataset Summary

- **Pipeline Version**: 0.1
- **Status**: FROZEN (`READY_FOR_AMENDMENT_MAPPING = true`)
- **Total Provisions Extracted**: 2099
- **Articles**: 201
- **Clauses**: 979
- **Points**: 918
- **Total Pages Processed**: 988 (Native text: 960, OCR: 28)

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

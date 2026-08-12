# Vietnam Traffic Legal Dataset - Normalized Outputs

This directory contains deterministic structured outputs generated from the official PDF corpus by `scripts/extract_provisions.py`.

## Dataset semantics

- `legal_provisions.jsonl` contains only canonical outer `article`, `clause`, and `point` records for laws, decrees, and circulars.
- `documents/*.jsonl` contains the same canonical legal records split by logical document. Their provision IDs must reconcile exactly with the master file.
- `qcvn/*.jsonl` contains QCVN technical Articles and appendices. These nodes are intentionally excluded from the legal-provision master count.
- `appendices/*.jsonl` contains document appendix records that do not use an Article/Clause/Point hierarchy.
- `pages/*.jsonl` preserves page-level raw text, normalized text, extraction method, source-file sequence, and parser-cache versions.

The generated counts and readiness decision are recorded in:

- `metadata/provision_extraction_report.json`
- `metadata/provision_dataset_manifest.json`
- `metadata/provision_reconciliation_report.json`

Do not edit generated JSON or JSONL artifacts manually. Regenerate and verify them with:

```bash
python scripts/extract_provisions.py --all
python scripts/reconcile_provision_outputs.py
python scripts/validate_provisions.py
python scripts/validate_documents.py
python -m pytest -q
```

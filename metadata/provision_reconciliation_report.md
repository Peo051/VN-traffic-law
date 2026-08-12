# Provision Extraction Reconciliation Report

Initial Git HEAD: `ee3dd12fde504d2685e6c562083a144c7267364d`

## Count Reconciliation

| metric | old report | actual before | corrected after |
|---|---:|---:|---:|
| legal provisions | 2099 | 2098 | 4737 |
| articles | 201 | 201 | 432 |
| clauses | 979 | 979 | 1921 |
| points | 918 | 918 | 2384 |
| QCVN nodes | n/a | 1 | 97 |
| appendix nodes | n/a | 1 | 1 |

## Mismatches Found

- LAW_112_2025 had zero canonical outer Articles
- ND_238_2026 had zero canonical outer Articles
- ND_241_2026 had zero canonical outer Articles
- dataset manifest appendix_nodes=None, actual=1
- dataset manifest legal_provision_records=None, actual=2098
- dataset manifest other_legal_nodes=None, actual=1
- dataset manifest qcvn_nodes=None, actual=1
- dataset manifest review_items_error=None, actual=0
- dataset manifest review_items_info=None, actual=0
- dataset manifest review_items_total=None, actual=350
- dataset manifest review_items_warning=None, actual=350
- dataset manifest total_structured_records=None, actual=2100
- extraction report appendix_nodes=None, actual=1
- extraction report legal_provision_records=None, actual=2098
- extraction report other_legal_nodes=None, actual=1
- extraction report qcvn_nodes=None, actual=1
- extraction report review_items_error=None, actual=0
- extraction report review_items_info=None, actual=0
- extraction report review_items_total=None, actual=350
- extraction report review_items_warning=None, actual=350
- extraction report total_structured_records=None, actual=2100
- master and per-document canonical provision ID sets differ
- per-document outputs contain 27 duplicate provision IDs

## Corrections

- Separated canonical legal provisions from QCVN and document appendix nodes.
- Rebuilt report and manifest totals directly from canonical JSONL artifacts.
- Added targeted OCR cache refresh for scanned legal source pages.
- Made Article selection sequential and quote-aware to exclude amendment payload headings.
- Added explicit review severity summaries and readiness policy enforcement.
- Added master/per-document, duplicate-ID, report, manifest, and legal-anchor validation.

## Per-document Final Table

| document_id | pages | articles | clauses | points | other_legal_nodes | total_legal_provisions | qcvn_nodes | appendix_nodes | review_info | review_warning | review_error |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| LAW_35_2024 | 69 | 86 | 388 | 383 | 0 | 857 | 0 | 0 | 0 | 0 | 0 |
| LAW_36_2024 | 82 | 89 | 440 | 443 | 0 | 972 | 0 | 0 | 0 | 1 | 0 |
| TT_38_2024 | 7 | 12 | 32 | 11 | 0 | 55 | 0 | 0 | 0 | 0 | 0 |
| TT_51_2024 | 1 | 2 | 2 | 0 | 0 | 4 | 0 | 0 | 0 | 0 | 0 |
| QCVN_41_2024_BGTVT | 403 | 0 | 0 | 0 | 0 | 0 | 97 | 0 | 0 | 0 | 0 |
| ND_165_2024 | 144 | 70 | 269 | 408 | 0 | 747 | 0 | 1 | 147 | 1 | 0 |
| ND_168_2024 | 111 | 55 | 308 | 708 | 0 | 1071 | 0 | 0 | 118 | 0 | 0 |
| LAW_112_2025 | 52 | 58 | 266 | 289 | 0 | 613 | 0 | 0 | 55 | 0 | 0 |
| LAW_118_2025 | 28 | 11 | 100 | 80 | 0 | 191 | 0 | 0 | 35 | 0 | 0 |
| ND_238_2026 | 14 | 21 | 45 | 9 | 0 | 75 | 0 | 0 | 14 | 0 | 0 |
| ND_241_2026 | 77 | 28 | 71 | 53 | 0 | 152 | 0 | 0 | 87 | 0 | 0 |

## Status

`RECONCILIATION = PASS`

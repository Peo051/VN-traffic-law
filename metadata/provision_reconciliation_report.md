# Provision Extraction Reconciliation Report

Initial Git HEAD: `3f734233d74b02c9c3826805b2ea4023981df7e9`

## Count Reconciliation

| metric | old report | actual before | corrected after |
|---|---:|---:|---:|
| legal provisions | 4737 | 4737 | 4960 |
| articles | 432 | 432 | 432 |
| clauses | 1921 | 1921 | 1963 |
| points | 2384 | 2384 | 2565 |
| QCVN nodes | 97 | 97 | 97 |
| appendix nodes | 1 | 1 | 1 |

## Mismatches Found

- LAW_118 Article 8 outer clause hierarchy was [1, 6, 7, 8, 9, 10] instead of source-verified [1, 2, 3, 4, 5, 6, 7, 8, 9, 10].

## Corrections

- Separated canonical legal provisions from QCVN and document appendix nodes.
- Rebuilt report and manifest totals directly from canonical JSONL artifacts.
- Added targeted OCR cache refresh for scanned legal source pages.
- Made Article selection sequential and quote-aware to exclude amendment payload headings.
- Added explicit review severity summaries and readiness policy enforcement.
- Added master/per-document, duplicate-ID, report, manifest, and legal-anchor validation.
- Separated quoted target hierarchy from outer amendment hierarchy when OCR omitted quote boundaries.
- Restored source-backed LAW_118 Article 8 outer Clauses 2 through 6 through generic parsing.
- Added amendment-document structural audit and exact LAW_118 Article 8 regression invariants.

## LAW_118 Article 8 Structural Correction

- Before outer clauses: `[1, 6, 7, 8, 9, 10]`
- Corrected outer clauses: `[1, 2, 3, 4, 5, 6, 7, 8, 9, 10]`
- Missing after correction: `[]`
- Duplicate after correction: `[]`
- Root cause: OCR omitted an opening amendment-payload quote, so its inner Clause 6 was promoted and later genuine outer clauses were rejected as out of order.
- Parser fix: Combined amendment payload-introduction context, quote-closure lookahead, operation-heading detection, and expected sequence recovery.
- Quoted structures ignored: `{'quoted_article_heading_ignored': 24, 'quoted_clause_heading_ignored': 160, 'quoted_point_heading_ignored': 282}`

## Per-document Final Table

| document_id | pages | articles | clauses | points | other_legal_nodes | total_legal_provisions | qcvn_nodes | appendix_nodes | review_info | review_warning | review_error |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| LAW_35_2024 | 69 | 86 | 388 | 383 | 0 | 857 | 0 | 0 | 0 | 0 | 0 |
| LAW_36_2024 | 82 | 89 | 440 | 443 | 0 | 972 | 0 | 0 | 0 | 1 | 0 |
| TT_38_2024 | 7 | 12 | 32 | 11 | 0 | 55 | 0 | 0 | 0 | 0 | 0 |
| TT_51_2024 | 1 | 2 | 2 | 0 | 0 | 4 | 0 | 0 | 0 | 0 | 0 |
| QCVN_41_2024_BGTVT | 403 | 0 | 0 | 0 | 0 | 0 | 97 | 0 | 0 | 0 | 0 |
| ND_165_2024 | 144 | 70 | 276 | 458 | 0 | 804 | 0 | 1 | 240 | 1 | 0 |
| ND_168_2024 | 111 | 55 | 327 | 861 | 0 | 1243 | 0 | 0 | 326 | 0 | 0 |
| LAW_112_2025 | 52 | 58 | 266 | 294 | 0 | 618 | 0 | 0 | 80 | 0 | 0 |
| LAW_118_2025 | 28 | 11 | 123 | 80 | 0 | 214 | 0 | 0 | 234 | 0 | 0 |
| ND_238_2026 | 14 | 21 | 47 | 8 | 0 | 76 | 0 | 0 | 128 | 0 | 0 |
| ND_241_2026 | 77 | 28 | 62 | 27 | 0 | 117 | 0 | 0 | 286 | 0 | 0 |

## Status

`RECONCILIATION = PASS`

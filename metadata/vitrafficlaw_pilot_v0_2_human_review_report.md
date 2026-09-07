# 1. Import Summary

Initial SHA: c441ecd
Final SHA: 086e1f3
R01 records: 25
R02 records: 25
R01 SHA expected: 96b85b9fdfed80abf2e32fc21afbd9aef4d1425c1631870a0685748fc56265f0
R01 SHA actual: 96b85b9fdfed80abf2e32fc21afbd9aef4d1425c1631870a0685748fc56265f0
R02 SHA expected: f610c7e1760bb490e7a61a91a44d36a23c43e0cd6b22796b856c5f9baef0c1d5
R02 SHA actual: f610c7e1760bb490e7a61a91a44d36a23c43e0cd6b22796b856c5f9baef0c1d5

# 2. Case Alignment

Shared: 25
R01 only: 0
R02 only: 0
Scenario/event-date identity: True / True

# 3. Guideline Freeze

R01 v0.2: 25/25
R02 v0.2: 25/25

# 4. Raw Integrity

Byte-preservation: PASS
Raw modifications: 0 expected
Imported raw files: 8

# 5. Diagnostic Status Agreement

Exact: 21/25
Percent: 84.0%
Cohen kappa: 0.772727
Disagreement IDs: HR2_0016, HR2_0019, HR2_0022, HR2_0025

# 6. Violation Agreement

Exact violation-set agreement: 22/25 (88.0%)
Violation-count agreement: 25/25 (100.0%)
Jaccard/F1: 1.0 / 1.0

# 7. Scenario Quality

Exact agreement: 21/25 (84.0%)
Generation defects R01: HR2_0004, HR2_0005, HR2_0006, HR2_0021
Generation defects R02: HR2_0004, HR2_0005, HR2_0006, HR2_0021
Consensus defects: True
IDs: HR2_0004, HR2_0005, HR2_0006, HR2_0021

# 8. Temporal Agreement

Exact: 0/0 (0.0%); R01 reported 25, R02 reported 0
Note: R02 first-pass schema omitted temporal_applicability; no temporal value was inferred.

# 9. Citation Agreement

Normative: 20/25 (80.0%), mean Jaccard 0.913333
Sanction: 24/25 (96.0%), mean Jaccard 0.973333

# 10. Fine Agreement

Exact: 21/25 (84.0%)
Conditional: 4 cases
Unresolved: 0 cases

# 11. License Points

Exact: 18/25 (72.0%)
null-vs-zero disagreements: HR2_0007, HR2_0013, HR2_0017, HR2_0018, HR2_0020, HR2_0023, HR2_0024

# 12. Guideline Issues

Categories: OPEN_WORLD_POSITIVE_LICENSE_SCOPE, scenario_contains_direct_legal_conclusion, scenario_contains_evaluative_meta_text, scenario_materiality_claim_conflicts_with_temporal_law
Affected cases: {"OPEN_WORLD_POSITIVE_LICENSE_SCOPE": ["HR2_0013", "HR2_0016", "HR2_0019", "HR2_0020", "HR2_0022", "HR2_0025"], "scenario_contains_direct_legal_conclusion": ["HR2_0006"], "scenario_contains_evaluative_meta_text": ["HR2_0004", "HR2_0005", "HR2_0021"], "scenario_materiality_claim_conflicts_with_temporal_law": ["HR2_0004"]}

# 13. Legal Source Review Candidates

Cases: HR2_0007, HR2_0008, HR2_0009, HR2_0012, HR2_0017, HR2_0020, HR2_0023, HR2_0024
Reasons: {"HR2_0007": ["R01:conditional_or_unknown_fine", "R02:conditional_or_unknown_fine", "substantive_normative_citation_difference"], "HR2_0008": ["R01:needs_source_check", "R02:needs_source_check"], "HR2_0009": ["R01:needs_source_check", "R02:needs_source_check"], "HR2_0012": ["substantive_normative_citation_difference", "substantive_sanction_citation_difference"], "HR2_0017": ["R01:conditional_or_unknown_fine", "R02:conditional_or_unknown_fine", "substantive_normative_citation_difference"], "HR2_0020": ["substantive_normative_citation_difference"], "HR2_0023": ["R01:conditional_or_unknown_fine", "substantive_normative_citation_difference", "substantive_sanction_citation_difference"], "HR2_0024": ["R01:conditional_or_unknown_fine", "R02:conditional_or_unknown_fine", "substantive_normative_citation_difference"]}

# 14. Human Gold

0

# 15. Benchmark Regression

Canonical cases: 950
Canonical modifications: 0
Raw Pilot v0.1: pass

# 16. Tests

Exact pytest result: 244 passed in 134.18s (0:02:14)

# 17. Git

Commit: data: add ViTrafficLaw Pilot v0.2 human reviews (45783a7); hardening follow-ups: 31a0738, a39a650, 086e1f3
Final SHA: 086e1f3
Push: PASS
Working tree: clean

# 18. Status

PILOT_V0_2_RAW_REVIEW_COMPLETED = true
PILOT_V0_2_STATUS = diagnostic_completed_pending_methodology_correction
READY_FOR_FULL_HUMAN_REVIEW = false
HUMAN_GOLD = 0
FINAL_BENCHMARK_FROZEN = false

NEXT_PHASE = PHASE_7_3D_METHODOLOGY_CORRECTION

DO NOT ADJUDICATE.
DO NOT MODIFY BENCHMARK CASES.
DO NOT START FULL HUMAN REVIEW.
DO NOT START PHASE 8.

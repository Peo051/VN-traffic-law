# R01 Pilot v0.2 — Independent First-Pass Review Summary

## 1. Scope and blinding

This review used only:
- `R01(2).jsonl`;
- the legal/source corpus supplied in the same task.

It did not use R02, `internal/pilot_case_mapping.json`, Source Gold, Rule Engine output, expected labels, split, target_concept, or annotations from another reviewer.

All 25 records retain `guideline_version = 0.2`.

## 2. Strongest methodological objections before accepting the pilot design

1. **R01/R02 isolation must be contextual, not only file-based.** After a reviewer/agent has completed R01, that same context has seen R01 annotations. R02 therefore must be reviewed in a separate isolated reviewer context/session if the requirement is truly symmetric blindness.
2. **Several scenarios contain answer-like or evaluator-like text.** `HR2_0004`, `HR2_0005`, `HR2_0006`, and `HR2_0021` are marked `generation_defect` because the scenario itself contains a materiality judgment or direct legal conclusion. This can bias a reviewer even when all hidden benchmark files remain unavailable.
3. **Open-world review can surface violations outside the apparent theme of a scenario.** Example: `HR2_0001` and `HR2_0021` independently support “xe mô tô đi vào đường cao tốc,” regardless of the other fact pattern. A benchmark that later compares only one hidden target concept may incorrectly treat a legally defensible open-world review as disagreement.
4. **Temporal legal updates are outcome-determinative.** Luật 118/2025 changes the effective date of Luật 36/2024 Article 10(3) to **2026-07-01**. Therefore child-restraint scenarios before that date cannot be reviewed using the original 2026-01-01 date.
5. **A filename is not a freeze guarantee.** A first-pass artifact should be accompanied by a hash and corpus/source manifest. This review therefore emits a SHA-256 and freeze manifest.

## 3. First-pass counts

| Status | Cases |
|---|---:|
| violation | 10 |
| multiple_violations | 2 |
| no_violation | 6 |
| insufficient_facts | 7 |
| **Total** | **25** |

Supported violation instances: **14** across **12** cases.

### Scenario quality

| scenario_quality_status | Cases |
|---|---:|
| reviewable | 10 |
| ambiguous_but_reviewable | 11 |
| generation_defect | 4 |

Generation-defect IDs: `HR2_0004`, `HR2_0005`, `HR2_0006`, `HR2_0021`.

Cases requiring an external/source classification check: `HR2_0008`, `HR2_0009`.

## 4. Outcome-determinative legal findings

### Child-restraint effective date

Luật 36/2024 Article 10(3) originally stated an effective date of 2026-01-01, but Luật 118/2025 Article 7 Clause 20 Point a amended Article 88(2) to **2026-07-01**; Article 11 Clause 2 makes that amendment itself effective from 2026-01-01.

Consequences in R01:
- `HR2_0003` (2026-03-10): no child-restraint violation at that date.
- `HR2_0004` (2026-03-01): no child-restraint violation at that date; the scenario's claim that missing age/height/seat facts are material to the legal outcome is therefore defective.
- `HR2_0006` (2025-03-12): no child-restraint violation; the embedded legal conclusion is correct but leaks the answer-like outcome.
- `HR2_0015` (2026-02-14): rule not yet effective; the stated conduct is also compliant if considered hypothetically.
- `HR2_0014` (2026-10-05): rule is effective and the stated rear-seat + safety-device facts are compliant.

Nghị định 238/2026 is effective 2026-08-15 and changes the child sanctions in Nghị định 168/2024: no-device conduct becomes a warning (subject to the stated passenger-transport exception), while point m Clause 3 Article 6 retains the front-row conduct.

### Expressway issues discovered independently

- `HR2_0001`: motorcycle on the explicitly named expressway supports a separate violation; 4–6 million VND, 6 GPLX points. The vague “dangerous situation; did not reduce speed” is not enough by itself to establish an additional Article 12(3) violation.
- `HR2_0012`: two supported violations — motorcycle on expressway and breath alcohol 0.35 mg/l.
- `HR2_0021`: despite missing alcohol measurement, motorcycle-on-expressway remains independently supported. The whole case must therefore not be collapsed to `insufficient_facts`.

### Emergency-lane cases

`HR2_0008` and `HR2_0009` do not state that the relevant road segment is a **đường cao tốc**. The located normative/sanction provisions concern the emergency lane/shoulder **of an expressway**. The route name alone was not treated as proof of legal road classification; both cases are therefore `insufficient_facts`, `needs_source_check = true`.

### Positive driver-license cases

`HR2_0016`, `HR2_0019`, `HR2_0022`, and `HR2_0025` expose a guideline-scope ambiguity. Article 56(1) requires a license to be valid, have remaining points, and be appropriate for the vehicle. This first pass uses a conservative open-world interpretation:
- “has a license” alone is insufficient;
- “has + still valid” is still insufficient to establish remaining points and proper class.

These rows record `open_world_scope_for_positive_license_cases_needs_clarification` rather than silently resolving the guideline ambiguity.

## 5. Key case-level counterarguments

- `HR2_0004`: missing child facts look material, but they are not outcome-determinative before 2026-07-01.
- `HR2_0007`, `HR2_0017`, `HR2_0024`: violation is clear, but exact motorcycle fine cannot be selected without engine displacement/power (or three-wheel classification).
- `HR2_0008`, `HR2_0009`: “làn dừng khẩn cấp” does not itself prove an expressway for the cited sanction.
- `HR2_0011`: speed +16 km/h and hand-held phone use are two independently supported violations.
- `HR2_0012`: alcohol and expressway entry are two independently supported violations.
- `HR2_0020`: alcohol >0.4 mg/l on a moped is supported; no point deduction is listed for that violation, while the decree text provides GPLX deprivation 22–24 months. Because a moped driver is exempt from the GPLX requirement under Article 56(4), applicability of license deprivation depends on whether the person actually has a license.
- `HR2_0023`: “GPLX không còn hiệu lực” supports a violation, but exact car fine is conditional because Nghị định 168 distinguishes expiration under one year from expiration of one year or more / other no-longer-effective situations.

## 6. Freeze

First-pass SHA-256:

`96b85b9fdfed80abf2e32fc21afbd9aef4d1425c1631870a0685748fc56265f0`

The first-pass file was made read-only in the working environment after hashing. Any later correction should be written as a new revision file, e.g. `R01_pilot_v0.2_revision_01.jsonl`; the first-pass should remain unchanged.

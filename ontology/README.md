# Traffic Violation Ontology v0.1

This directory contains a compact, source-grounded semantic layer between raw scenario facts and future dated legal rules. A violation concept describes **what behavior or situation is present**; it is not an Article/Clause/Point alias and does not decide a fine, license-point deduction, suspension period, or final legal consequence.

## Scope

Version 0.1 focuses on common car, motorcycle, and moped behavior: speed, signals, signs, lanes and direction, overtaking, maneuvers, stopping and parking, right-of-way, pedestrian duties, alcohol and prohibited substances, device use, safety equipment, driver/vehicle documents, and basic vehicle condition.

The canonical concept IDs are semantic and date-independent. Legal grounding references stable `provision_id` values. The temporal resolver supplies the dated provision version when Phase 6 evaluates a scenario.

## Files

- `violation_concepts.jsonl`: verified canonical behavior concepts.
- `violation_families.json`: controlled high-level families.
- `fact_types.json`: normalized facts, types, units, enums, null policy, and normalization notes.
- `actor_types.json`: road-user actor taxonomy.
- `vehicle_types.json`: focused vehicle hierarchy.
- `context_types.json`: centralized context enums.

## Fact and abstention model

Every concept declares required, optional, and conditional facts; candidate and determination minima; positive and near-miss signatures; and facts whose absence requires abstention. Boolean `false` is a known negative value, while `null` means unknown or missing.

The explicit ontology reference date is `2026-08-15`, the maximum effective date among current local amendment events. It is used only to audit legal-grounding availability and does not enter concept identity.

## Phase boundary

Phase 5 intentionally contains no fine ranges, penalty tiers, license-point deductions, administrative measures, or executable rule-engine decisions. Phase 6 will combine these stable concepts and normalized facts with dated legal and penalty rules.

## Build and validate

```text
python scripts/build_violation_ontology.py --all --reference-date 2026-08-15
python scripts/validate_violation_ontology.py
python scripts/audit_violation_ontology.py
```

Filtered `--family` builds are diagnostic. Canonical publication uses `--all`.

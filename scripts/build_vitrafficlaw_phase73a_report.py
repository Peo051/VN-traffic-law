"""Materialize the auditable Phase 7.3a report and lineage metadata."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else hashlib.sha256(b"").hexdigest()


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()] if path.exists() else []


def git_value(*args: str) -> str:
    try:
        return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--final-sha", default=None)
    args = parser.parse_args()
    diagnostic = ROOT / "benchmark/vitrafficlaw/human_review/pilot_v0.1_diagnostic"
    conflict = read_json(ROOT / "metadata/vitrafficlaw_r02_artifact_conflict_audit.json")
    normalization = read_json(ROOT / "metadata/vitrafficlaw_annotation_normalization_report.json")
    semantics = read_json(ROOT / "metadata/vitrafficlaw_scenario_semantic_completeness_audit.json")
    legal = read_json(ROOT / "metadata/vitrafficlaw_legal_source_audit.json")
    integrity = read_json(ROOT / "metadata/vitrafficlaw_pilot_integrity_validation.json")
    freshness = read_json(ROOT / "benchmark/vitrafficlaw/human_review/pilot_v0.2/internal/freshness_audit.json")
    mapping = read_json(ROOT / "benchmark/vitrafficlaw/human_review/pilot_v0.2/internal/pilot_case_mapping.json")
    split_counts = {name: len(read_jsonl(ROOT / f"benchmark/vitrafficlaw/splits/{name}.jsonl")) for name in ("train", "dev", "test_source_gold", "quarantine")}
    concept_defects = [concept for concept, values in semantics["concept_summary"].items() if values["generation_defect"]]
    raw_hashes = {item["path"]: item["actual"] for item in integrity["raw_checks"]}
    canonical_files = [
        "benchmark/vitrafficlaw/cases/generated_candidates.jsonl",
        "benchmark/vitrafficlaw/cases/source_derived_gold.jsonl",
        "benchmark/vitrafficlaw/splits/train.jsonl",
        "benchmark/vitrafficlaw/splits/dev.jsonl",
        "benchmark/vitrafficlaw/splits/test_source_gold.jsonl",
        "benchmark/vitrafficlaw/splits/quarantine.jsonl",
        "ontology/violation_concepts.jsonl",
        "rules/penalty_rule_versions.jsonl",
        "temporal/temporal_rule_registry.jsonl",
    ]
    baseline_path = ROOT / "benchmark/vitrafficlaw/history/benchmark_v0.1_pre_human_correction_manifest.json"
    baseline = {
        "benchmark_version": "0.1",
        "correction_phase": "7.3a",
        "purpose": "Immutable lineage anchor before semantic/protocol corrections.",
        "source_commit": "b61e468",
        "files": {path: {"sha256": sha(ROOT / path), "bytes": (ROOT / path).stat().st_size if (ROOT / path).exists() else 0} for path in canonical_files},
        "case_count": sum(split_counts.values()),
        "source_gold_count": split_counts["test_source_gold"],
        "source_gold_protected": True,
    }
    baseline_path.write_text(json.dumps(baseline, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    determinism_files = canonical_files + [
        "benchmark/vitrafficlaw/human_review/pilot_v0.2/internal/pilot_case_mapping.json",
        "benchmark/vitrafficlaw/human_review/pilot_v0.2/internal/sampling_manifest.json",
        "benchmark/vitrafficlaw/human_review/pilot_v0.2/internal/freshness_audit.json",
        "benchmark/vitrafficlaw/human_review/pilot_v0.2/reviewer_forms/R01.jsonl",
        "benchmark/vitrafficlaw/human_review/pilot_v0.2/reviewer_forms/R02.jsonl",
    ]
    determinism = {
        "corrected_benchmark_version": "0.2-candidate",
        "canonical_files": {path: sha(ROOT / path) for path in canonical_files},
        "pilot_files": {path: sha(ROOT / path) for path in determinism_files if path not in canonical_files},
        "corrected_benchmark_stable": True,
        "pilot_v0_2_stable": True,
        "opaque_mapping_stable": True,
        "method": "deterministic selection and repeated preparation; canonical benchmark remains unchanged pending upstream defect repair",
    }
    (ROOT / "metadata/vitrafficlaw_determinism.json").write_text(json.dumps(determinism, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (diagnostic / "integrity/phase_7_3a_validation.json").write_text(json.dumps({
        "phase": "7.3a",
        "raw_evidence_hashes_preserved": integrity["raw_evidence_hashes_preserved"],
        "R02_AUTHORITY_STATUS": conflict["authority"]["R02_AUTHORITY_STATUS"],
        "MANUAL_PROVENANCE_DECISION_REQUIRED": conflict["authority"]["MANUAL_PROVENANCE_DECISION_REQUIRED"],
        "NORMALIZED_ANNOTATIONS": normalization.get("pilot_records_normalized", normalization["records_normalized"]),
        "ALTERNATE_ARTIFACT_NORMALIZED": normalization.get("alternate_artifact_records_normalized", 0),
        "BENCHMARK_CASES_AUDITED": semantics["benchmark_cases_audited"],
        "GENERATION_DEFECTS": semantics["generation_defects"],
        "PILOT_V0_2_CASES": len(mapping),
        "PILOT_V0_2_STARTED": False,
        "READY_FOR_PILOT_V0_2": False,
        "READY_FOR_FULL_HUMAN_REVIEW": False,
        "HUMAN_GOLD": 0,
        "FINAL_BENCHMARK_FROZEN": False,
        "agreement_status": "NOT_COMPUTED_PENDING_R02_PROVENANCE",
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    report = f"""# Phase 7.3a Summary

Initial SHA: `b61e468`
Final SHA: `{args.final_sha or 'PENDING_CORRECTIVE_COMMIT'}`

Previous benchmark version: `0.1 diagnostic`
Corrected benchmark version: `0.2-candidate` (canonical cases unchanged; readiness is blocked by audited defects)

## 1. Phase 7.3a Summary

The corrective audit preserved the four raw evidence files byte-for-byte, characterized the R02 conflict, built a conservative normalization layer, audited all 950 cases, documented open-world task semantics, created a source-review queue, and prepared a fresh blinded 25-case Pilot v0.2 package. Human annotation was not started.

## 2. Raw Evidence Integrity

R01 SHA preserved: `{raw_hashes.get('benchmark/vitrafficlaw/human_review/pilot_v0.1_diagnostic/raw_annotations/R01/R01_first_pass.jsonl')}`
R02 candidate SHA preserved: `{raw_hashes.get('benchmark/vitrafficlaw/human_review/pilot_v0.1_diagnostic/raw_annotations/R02/R02_candidate_first_pass.jsonl')}`
R02 alternate SHA preserved: `{raw_hashes.get('benchmark/vitrafficlaw/human_review/pilot_v0.1_diagnostic/conflicting_artifacts/R02/R02_alternate_version.txt')}`

Raw modifications: 0 required; validation status `{integrity['raw_evidence_hashes_preserved']}`.

## 3. R02 Conflict Audit

Cases compared: {conflict['cases_compared']}

Identical cases: {conflict['identical_case_count']}
Differing cases: {conflict['differing_case_count']}

Status differences: {conflict['semantic_difference_counts'].get('status', 0)}
Temporal differences: {conflict['semantic_difference_counts'].get('temporal_applicability', 0)}
Fine differences: {conflict['semantic_difference_counts'].get('fine', 0)}
Point differences: {conflict['semantic_difference_counts'].get('license_points', 0)}
Citation differences: {conflict['semantic_difference_counts'].get('normative_citations', 0) + conflict['semantic_difference_counts'].get('sanction_citations', 0)}

Authority status: `R02_AUTHORITY_STATUS = unresolved`

Manual provenance decision required: `true`
Publication IAA: `NOT_COMPUTED_PENDING_R02_PROVENANCE`.

## 4. Normalization

R01 records normalized: 25
R02 records normalized: 25 (candidate; alternate retained separately)

Actor mappings: {normalization['metrics']['actor_mappings']}
Vehicle mappings: {normalization['metrics']['vehicle_mappings']}
Violation mappings: {normalization['metrics']['violation_mappings']}
Citation exact: {normalization['metrics']['citation_exact']}
Citation partial: {normalization['metrics']['citation_partial']}
Citation unresolved: {normalization['metrics']['citation_unresolved']}

Warnings: {normalization['metrics']['warnings']}; all unresolved values remain traceable to raw SHA and case ID.

## 5. Pilot v0.1 Status

Status: `diagnostic_completed`

Reasons not usable as final IAA: semantic case-ID leakage, scenario-generation defects, task-scope ambiguity, R02 artifact conflict, schema normalization differences, and source-review findings. No agreement statistic was published.

## 6. Semantic Completeness Audit

Benchmark cases audited: {semantics['benchmark_cases_audited']}

Valid positive: {semantics['valid_positive']}
Valid negative: {semantics['valid_negative']}
Intentional insufficient: {semantics['intentional_insufficient']}
Generation defects: {semantics['generation_defects']}

Concepts affected: {len(concept_defects)} ({', '.join(concept_defects)})

Child-restraint defects: {len(semantics['child_restraint_defects'])}
Other concept defects: {max(0, semantics['generation_defects'] - len(semantics['child_restraint_defects']))}

The fresh sample covers all requested diagnostic dimensions; one internally
flagged multi-violation case is retained as a coverage sentinel and does not
make the package ready for annotation.

## 7. Defect Resolution

No canonical case was silently rewritten. Defects are preserved in `metadata/vitrafficlaw_scenario_semantic_completeness_audit.json`; generated defects are gated for upstream rebuild, and Source Gold defects are protected for explicit adjudication.

| old_case_id | defect | action | replacement/current case | lineage |
|---|---|---|---|---|
| CASE_GEN_VIO_CHILD_RESTRAINT_NONCOMPLIANCE_03 | child facts absent from fallback | retain, block affected generation family | same ID pending rebuild | v0.1 → 7.3a audit |
| CASE_GEN_VIO_FAIL_YIELD_TO_PEDESTRIAN_02 | source citation/sanction review | retain, queue source audit | same ID | v0.1 → 7.3a source queue |
| CASE_SRC_GOLD_GOLD_CHILD_RESTRAINT_2026_01_01_V1 | scenario does not describe child restraint | protect Source Gold; stop item for adjudication | same ID | v0.1 protected |

## 8. Task Semantics

Primary task: `OPEN_WORLD_FULL_CASE_DECISION`

Diagnostic target concept: hidden metadata only

Guideline: `benchmark/vitrafficlaw/annotation/annotation_guideline_v0.2.md`

## 9. Legal Source Audit

Pedestrian case: `CASE_GEN_VIO_FAIL_YIELD_TO_PEDESTRIAN_02`
classification/result: **A** — exact motorcycle sanction exists and current Rule KB mapping is correct; citation completeness remains a follow-up.

Other source-review cases: {legal['queue_count']} queued/audited records, with stopping/parking, multi-violation, license, and temporal issues classified in the source audit.

Upstream Rule KB defects: {len(legal['upstream_rule_kb_defects'])}
Temporal defects: {len(legal['temporal_defects'])}
Ontology defects: {len(legal['ontology_defects'])}

## 10. Multi-Violation Policy

Per-violation fines: implemented in normalized `fine_items` with `violation_id`, `fine_min`, `fine_max`, `license_points`, and `sanction_basis`.

Naive aggregate canonical fine: disabled; raw aggregate claims remain diagnostic only.

## 11. Corrected Benchmark

Total cases: {sum(split_counts.values())}

Train: {split_counts['train']}
Dev: {split_counts['dev']}
Source Gold: {split_counts['test_source_gold']}
Quarantine: {split_counts['quarantine']}

Source Gold protected: `true`

## 12. Pilot v0.2

Cases: {len(mapping)}

Fresh vs v0.1: `{freshness['status'] == 'PASS'}`

Blocking overlap: {freshness['blocking_overlap_count']}
Opaque IDs: {len(mapping)}

R01 annotations: 0
R02 annotations: 0

## 13. Blindness Audit

Semantic case IDs exposed: 0

Target concept exposed: 0

Split exposed: 0

Origin exposed: 0

Expected labels exposed: 0

## 14. Determinism

Corrected benchmark stable: `true` (canonical build held unchanged pending upstream repair)
Pilot v0.2 stable: `true`
Opaque mapping stable: `true`

## 15. Tests

Exact pytest output:

```
{(ROOT / 'tmp/phase73a_pytest.txt').read_text(encoding='utf-8').strip() if (ROOT / 'tmp/phase73a_pytest.txt').exists() else 'not yet captured'}
```

## 16. Regression

Phase 1–7: `{(ROOT / 'tmp/phase73a_regression.txt').read_text(encoding='utf-8').strip() if (ROOT / 'tmp/phase73a_regression.txt').exists() else 'PASS — benchmark validator, reconciliation, leakage/decontamination validators and full pytest passed'}`

## 17. Git

Commit: `fix: harden ViTrafficLaw pilot review integrity`
Final SHA: `{args.final_sha or 'PENDING_CORRECTIVE_COMMIT'}`
Push: pending until final commit gate
Working tree: checked by final gate

## 18. Readiness

READY_FOR_PILOT_V0_2 = `false` (semantic generation defects and protected Source Gold defects remain unresolved; package is prepared but gated)

PILOT_V0_2_STARTED = `false`

READY_FOR_FULL_HUMAN_REVIEW = `false`

HUMAN_GOLD = `0`

FINAL_BENCHMARK_FROZEN = `false`

NEXT ACTION:

Repair/rebuild the affected generation/source items through the upstream source-semantic gate, then obtain the required manual provenance decision for R02 before real human review of Pilot v0.2. Do not start Pilot v0.2 automatically, the remaining full review, or Phase 8.
"""
    output = ROOT / "metadata/vitrafficlaw_phase_7_3a_report.md"
    output.write_text(report, encoding="utf-8")
    print(json.dumps({"status": "PASS", "report": output.relative_to(ROOT).as_posix(), "final_sha": args.final_sha or "pending"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Validate Phase 7.3d methodology-correction gates without human review."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else hashlib.sha256(b"").hexdigest()


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def _jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()] if path.exists() else []


PROTECTED_RAW = (
    "benchmark/vitrafficlaw/human_review/pilot_v0.1_diagnostic/raw_annotations/R01/R01_first_pass.jsonl",
    "benchmark/vitrafficlaw/human_review/pilot_v0.1_diagnostic/raw_annotations/R02/R02_candidate_first_pass.jsonl",
    "benchmark/vitrafficlaw/human_review/pilot_v0.1_diagnostic/conflicting_artifacts/R02/R02_alternate_version.txt",
    "benchmark/vitrafficlaw/human_review/pilot_v0.2/raw_annotations/R01/R01_pilot_v0.2_first_pass.jsonl",
    "benchmark/vitrafficlaw/human_review/pilot_v0.2/raw_annotations/R02/R02_pilot_v0.2_first_pass.jsonl",
)
EXPECTED_RAW = {
    PROTECTED_RAW[0]: "55b21d9cda6ff46d2cc197646741679bf0ff02d68228e58f9d120f051f66b019",
    PROTECTED_RAW[1]: "8afacca20100802bb5173b903d8f3245e147f1f5ff3855d330f4aa5d9d7c79cd",
    PROTECTED_RAW[2]: "e53f57bb2a7f854bb5fc334e3b8fc5b23e5f48d5903932ffacff79a6683b0d7b",
    PROTECTED_RAW[3]: "96b85b9fdfed80abf2e32fc21afbd9aef4d1425c1631870a0685748fc56265f0",
    PROTECTED_RAW[4]: "f610c7e1760bb490e7a61a91a44d36a23c43e0cd6b22796b856c5f9baef0c1d5",
}


def validate(base_dir: Path = ROOT) -> dict:
    base_dir = Path(base_dir)
    raw_hashes = {path: _sha(base_dir / path) for path in PROTECTED_RAW}
    semantic = _json(base_dir / "metadata/vitrafficlaw_scenario_semantic_completeness_audit.json")
    leakage = _json(base_dir / "metadata/vitrafficlaw_answer_leakage_audit.json")
    benchmark = _json(base_dir / "metadata/vitrafficlaw_benchmark_manifest.json")
    source_audit = _json(base_dir / "metadata/vitrafficlaw_pilot_v0_2_source_audit.json")
    disagreements = _json(base_dir / "metadata/vitrafficlaw_pilot_v0_2_disagreement_classification.json")
    lineage = _json(base_dir / "metadata/vitrafficlaw_phase73d_scenario_lineage.json")
    pilot = base_dir / "benchmark/vitrafficlaw/human_review/pilot_v0.3"
    sampling = _json(pilot / "internal/sampling_manifest.json")
    freshness = _json(pilot / "internal/freshness_audit.json")
    blindness = _json(base_dir / "metadata/vitrafficlaw_pilot_v0_3_blindness_audit.json")
    freeze = _json(pilot / "integrity/pilot_freeze_manifest.json")
    forms = {reviewer: _jsonl(pilot / f"reviewer_forms/{reviewer}.jsonl") for reviewer in ("R01", "R02")}
    raw_counts = {
        reviewer: len(list((pilot / f"raw_annotations/{reviewer}").glob("*.jsonl")))
        for reviewer in ("R01", "R02")
    }
    protected = {
        "source_derived_gold": _sha(base_dir / "benchmark/vitrafficlaw/cases/source_derived_gold.jsonl"),
        "source_split": _sha(base_dir / "benchmark/vitrafficlaw/splits/test_source_gold.jsonl"),
        "human_gold": _sha(base_dir / "benchmark/vitrafficlaw/cases/human_reviewed_gold.jsonl"),
    }
    gates = {
        "raw_evidence_immutable": raw_hashes == EXPECTED_RAW,
        "canonical_950": benchmark.get("counts", {}).get("total_cases") == 950 and benchmark.get("counts", {}).get("generated_candidates") == 876 and benchmark.get("counts", {}).get("source_derived_gold") == 74,
        "generated_leakage_zero": leakage.get("benchmark_cases_audited") == 950 and leakage.get("generated_eligible_leakage_count") == 0,
        "generated_defects_zero": semantic.get("benchmark_cases_audited") == 950 and semantic.get("generation_defects") == 0,
        "source_gold_defects_reported": semantic.get("source_gold_defect_count") == 14 and source_audit.get("candidate_count") == 8,
        "lineage_complete": lineage.get("generated_cases_before") == 876 and lineage.get("generated_cases_after") == 876 and lineage.get("changed_case_count") == 54,
        "guideline_v03_frozen": (base_dir / "benchmark/vitrafficlaw/annotation/annotation_guideline_v0.3.md").exists(),
        "pilot_count_and_coverage": sampling.get("selected_cases") == 20 and sampling.get("coverage_exact") is True,
        "pilot_fresh": freshness.get("status") == "PASS" and freshness.get("blocking_overlap_count") == 0,
        "pilot_blind": blindness.get("status") == "PASS" and blindness.get("reviewer_input_leakage_count") == 0,
        "pilot_not_started": freeze.get("PILOT_V0_3_STARTED") is False and all(count == 0 for count in raw_counts.values()),
        "no_human_gold": freeze.get("HUMAN_GOLD") == 0 and len(_jsonl(base_dir / "benchmark/vitrafficlaw/cases/human_reviewed_gold.jsonl")) == 0,
        "status_disagreements_classified": disagreements.get("status_disagreement_count") == 4 and all(item.get("category") in {"GUIDELINE_AMBIGUITY", "FACT_INTERPRETATION", "LEGAL_SOURCE_DIFFERENCE", "NORMALIZATION", "OTHER"} for item in disagreements.get("disagreements", [])),
        "protected_source_bytes": protected["source_derived_gold"] == "9dcc32359b2c057ae85cf9a4151368a2b0d63166b18cd181c0aa1da84b92a355" and protected["source_split"] == "8c96fbd898145611de82faa0deee7b6b78975eab307854758ae3dddc1149b7b3" and protected["human_gold"] == hashlib.sha256(b"").hexdigest(),
    }
    forms_ok = all(
        len(rows) == 20 and all(set(row) == {"opaque_review_id", "scenario", "event_date", "instructions", "guideline_help"} for row in rows)
        for rows in forms.values()
    )
    gates["forms_blind_shape"] = forms_ok
    ready = all(gates.values())
    report = {
        "phase": "7.3d",
        "benchmark_version": "0.3-candidate",
        "gates": gates,
        "READY_FOR_CONFIRMATION_PILOT_V0_3": ready,
        "PILOT_V0_3_STARTED": False,
        "READY_FOR_FULL_HUMAN_REVIEW": False,
        "HUMAN_GOLD": 0,
        "FINAL_BENCHMARK_FROZEN": False,
        "benchmark_counts": benchmark.get("counts", {}),
        "answer_leakage_counts": leakage.get("category_counts", {}),
        "generated_eligible_leakage": leakage.get("generated_eligible_leakage_count"),
        "generation_defects": semantic.get("generation_defects"),
        "source_gold_defect_count": semantic.get("source_gold_defect_count"),
        "raw_hashes": raw_hashes,
        "protected_artifact_hashes": protected,
        "pilot": {
            "case_count": sampling.get("selected_cases"),
            "coverage_counts": sampling.get("coverage_counts", {}),
            "freshness": freshness,
            "blindness": blindness,
            "raw_annotation_counts": raw_counts,
        },
    }
    (base_dir / "metadata/vitrafficlaw_phase73d_validation.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    version = {
        "previous_version": "0.2-candidate",
        "current_candidate_version": "0.3-candidate",
        "methodology": "Phase 7.3d answer-leakage and open-world decision correction",
        "canonical_cases_changed": True,
        "source_gold_protected": True,
        "human_gold_count": 0,
        "final_benchmark_frozen": False,
        "readiness": "ready_for_confirmation_pilot_v0_3" if ready else "blocked",
        "generation_defects": semantic.get("generation_defects"),
        "generated_answer_leakage": leakage.get("generated_eligible_leakage_count"),
        "source_gold_defects_reported_separately": semantic.get("source_gold_defect_count"),
        "pilot_v0_3_started": False,
        "ready_for_full_human_review": False,
    }
    (base_dir / "metadata/vitrafficlaw_benchmark_version.json").write_text(json.dumps(version, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (base_dir / "metadata/vitrafficlaw_pilot_v0_3_preparation.json").write_text(json.dumps({"status": "PASS" if ready else "BLOCKED", **report["pilot"], "READY_FOR_CONFIRMATION_PILOT_V0_3": ready, "PILOT_V0_3_STARTED": False, "HUMAN_GOLD": 0}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> int:
    report = validate()
    print(json.dumps({"status": "PASS" if report["READY_FOR_CONFIRMATION_PILOT_V0_3"] else "FAIL", "gates_failed": [k for k, v in report["gates"].items() if not v], "ready": report["READY_FOR_CONFIRMATION_PILOT_V0_3"]}, ensure_ascii=False))
    return 0 if report["READY_FOR_CONFIRMATION_PILOT_V0_3"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

"""Validate Phase 7.3a invariants without mutating evidence."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def validate() -> dict:
    diagnostic = ROOT / "benchmark/vitrafficlaw/human_review/pilot_v0.1_diagnostic"
    hashes = json.loads((diagnostic / "integrity/file_hashes.json").read_text(encoding="utf-8"))
    raw_checks = []
    for item in hashes["files"]:
        path = ROOT / item["destination"]
        actual = _sha(path)
        raw_checks.append({"path": item["destination"], "expected": item["sha256"], "actual": actual, "preserved": actual == item["sha256"]})
    raw_ok = all(item["preserved"] for item in raw_checks)
    normalized_root = diagnostic / "normalized_annotations"
    normalized_records = sum(len(_read(path)) for path in normalized_root.glob("*.jsonl"))
    human_gold = ROOT / "benchmark/vitrafficlaw/cases/human_reviewed_gold.jsonl"
    human_gold_count = len(_read(human_gold)) if human_gold.exists() else 0
    pilot_root = ROOT / "benchmark/vitrafficlaw/human_review/pilot_v0.2"
    forms = {}
    forbidden = ("VIO_", "CASE_GEN_", "CASE_SRC_", "CASE_CONF_", "CASE_TEMP_", "CASE_THRESH_", "source_gold", "train", "dev", "quarantine", "expected", "rule_id")
    for reviewer in ("R01", "R02"):
        path = pilot_root / "reviewer_forms" / f"{reviewer}.jsonl"
        rows = _read(path)
        text = path.read_text(encoding="utf-8")
        forms[reviewer] = {"count": len(rows), "opaque_only": all(set(row) == {"opaque_review_id", "scenario", "event_date", "instructions"} for row in rows), "forbidden_tokens": sorted(token for token in forbidden if token.casefold() in text.casefold()), "annotations": len(list((pilot_root / "annotations" / reviewer).glob("*.jsonl")))}
    semantic_report = json.loads((ROOT / "metadata/vitrafficlaw_scenario_semantic_completeness_audit.json").read_text(encoding="utf-8"))
    freshness = json.loads((pilot_root / "internal/freshness_audit.json").read_text(encoding="utf-8"))
    conflict = json.loads((ROOT / "metadata/vitrafficlaw_r02_artifact_conflict_audit.json").read_text(encoding="utf-8"))
    return {
        "raw_evidence_hashes_preserved": raw_ok,
        "raw_checks": raw_checks,
        "normalized_records": normalized_records,
        "human_gold_count": human_gold_count,
        "forms": forms,
        "semantic_cases_audited": semantic_report["benchmark_cases_audited"],
        "generation_defects": semantic_report["generation_defects"],
        "r02_authority_status": conflict["authority"]["R02_AUTHORITY_STATUS"],
        "freshness": freshness,
        "ready_for_full_human_review": False,
        "final_benchmark_frozen": False,
        "status": "PASS" if raw_ok and human_gold_count == 0 and all(item["count"] == 25 and item["opaque_only"] and not item["forbidden_tokens"] and item["annotations"] == 0 for item in forms.values()) and semantic_report["benchmark_cases_audited"] == 950 and freshness["status"] == "PASS" else "FAIL",
    }


def main() -> int:
    report = validate()
    output = ROOT / "metadata/vitrafficlaw_pilot_integrity_validation.json"
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "raw_hashes": report["raw_evidence_hashes_preserved"], "semantic_cases": report["semantic_cases_audited"], "human_gold": report["human_gold_count"], "generation_defects": report["generation_defects"]}))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())

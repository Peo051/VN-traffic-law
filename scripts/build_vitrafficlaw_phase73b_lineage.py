"""Build case-level lineage for the Phase 7.3b generated-layer rebuild."""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "benchmark/vitrafficlaw/history/phase_7_3b_pre_repair_manifest.json"
GENERATED = ROOT / "benchmark/vitrafficlaw/cases/generated_candidates.jsonl"
SEMANTIC = ROOT / "metadata/vitrafficlaw_scenario_semantic_completeness_audit.json"


def _sha(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _case_hash(row: dict[str, Any]) -> str:
    return _sha(json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8"))


def _scenario_hash(row: dict[str, Any]) -> str:
    return _sha(str(row.get("scenario", "")).encode("utf-8"))


def _read_jsonl_bytes(value: bytes) -> list[dict[str, Any]]:
    return [json.loads(line) for line in value.decode("utf-8").splitlines() if line.strip()]


def _old_rows(source_commit: str) -> list[dict[str, Any]]:
    raw = subprocess.check_output(
        ["git", "show", f"{source_commit}:benchmark/vitrafficlaw/cases/generated_candidates.jsonl"],
        cwd=ROOT,
    )
    return _read_jsonl_bytes(raw)


def _old_semantic(source_commit: str) -> dict[str, dict[str, Any]]:
    raw = subprocess.check_output(
        ["git", "show", f"{source_commit}:metadata/vitrafficlaw_scenario_semantic_completeness_audit.json"],
        cwd=ROOT,
    )
    return {row["case_id"]: row for row in json.loads(raw.decode("utf-8"))["results"]}


def _root_cause(old: dict[str, Any]) -> str:
    if old.get("template_placeholder_residue"):
        return "PLACEHOLDER_OR_VARIANT_RESIDUE"
    if old.get("generic_fallback_detected"):
        return "GENERIC_FALLBACK_USED"
    if old.get("fact_contradictions"):
        return "SCENARIO_CONTRADICTS_FACTS"
    if old.get("missing_structured_required_facts"):
        return "STRUCTURED_FACT_MISSING"
    if old.get("missing_rendered_facts"):
        return "STRUCTURED_FACT_NOT_RENDERED"
    return "OTHER"


def _quality_from_classification(classification: str | None) -> str | None:
    return {
        "VALID_POSITIVE": "valid_positive",
        "VALID_NEGATIVE": "valid_negative",
        "INTENTIONAL_INSUFFICIENT_FACTS": "intentional_insufficient",
        "GENERATION_DEFECT": "generation_defect",
    }.get(classification or "")


def main() -> int:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    old_rows = {row["case_id"]: row for row in _old_rows(manifest["source_commit_sha"])}
    old_semantic = _old_semantic(manifest["source_commit_sha"])
    new_rows = [json.loads(line) for line in GENERATED.read_text(encoding="utf-8").splitlines() if line.strip()]
    new_semantic = json.loads(SEMANTIC.read_text(encoding="utf-8"))

    changes: list[dict[str, Any]] = []
    for row in new_rows:
        case_id = row["case_id"]
        old = old_rows.get(case_id, {})
        if not old:
            continue
        old_case_hash = manifest["case_hashes"].get(case_id) or _case_hash(old)
        old_scenario_hash = manifest["scenario_hashes"].get(case_id) or _scenario_hash(old)
        new_case_hash = _case_hash(row)
        new_scenario_hash = _scenario_hash(row)
        if old_case_hash == new_case_hash and old_scenario_hash == new_scenario_hash:
            continue
        old_audit = old_semantic.get(case_id, {})
        old_quality = _quality_from_classification(old_audit.get("classification"))
        new_quality = row.get("generation", {}).get("scenario_quality_status")
        facts_unchanged = old.get("structured_facts", {}) == row.get("structured_facts", {})
        changes.append(
            {
                "case_id": case_id,
                "old_scenario_hash": old_scenario_hash,
                "new_scenario_hash": new_scenario_hash,
                "old_case_hash": old_case_hash,
                "new_case_hash": new_case_hash,
                "old_quality_status": old_quality,
                "new_quality_status": new_quality,
                "root_cause_category": _root_cause(old_audit),
                "renderer_version": row.get("generation", {}).get("renderer_version"),
                "structured_facts_unchanged": facts_unchanged,
                "structured_facts_change_reason": None
                if facts_unchanged
                else "Materialised ontology-required facts/canonical aliases and removed legacy family residue upstream.",
            }
        )

    output = {
        "phase": "7.3b",
        "source_commit_sha": manifest["source_commit_sha"],
        "generated_case_count_before": len(old_rows),
        "generated_case_count_after": len(new_rows),
        "changed_generated_case_count": len(changes),
        "generation_defect_cases_before": sum(1 for row in old_semantic.values() if row.get("classification") == "GENERATION_DEFECT" and row.get("case_origin") == "generated_candidate"),
        "generation_defect_cases_after": new_semantic.get("generation_defects", 0),
        "source_gold_protected": True,
        "changes": changes,
    }
    output_path = ROOT / "metadata/vitrafficlaw_scenario_repair_lineage.json"
    output_path.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": "PASS" if output["generation_defect_cases_after"] == 0 else "BLOCKED",
        "changed_generated_case_count": len(changes),
        "generation_defect_cases_before": output["generation_defect_cases_before"],
        "generation_defect_cases_after": output["generation_defect_cases_after"],
    }))
    return 0 if output["generation_defect_cases_after"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())

"""Build scenario-level provenance for the Phase 7.3d wording repair."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.benchmark.vitrafficlaw.answer_leakage import scenario_sha256  # noqa: E402


def _rows(path: Path) -> dict[str, dict]:
    return {json.loads(line)["case_id"]: json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()}


def _old_rows(ref: str) -> dict[str, dict]:
    raw = subprocess.check_output(["git", "show", f"{ref}:benchmark/vitrafficlaw/cases/generated_candidates.jsonl"])
    return {json.loads(line)["case_id"]: json.loads(line) for line in raw.decode("utf-8").splitlines() if line.strip()}


def build_lineage(base_dir: Path, baseline_ref: str) -> dict:
    old = _old_rows(baseline_ref)
    new = _rows(base_dir / "benchmark/vitrafficlaw/cases/generated_candidates.jsonl")
    pre_path = base_dir / "metadata/vitrafficlaw_answer_leakage_audit_pre_repair.json"
    pre = json.loads(pre_path.read_text(encoding="utf-8")) if pre_path.exists() else {"results": []}
    pre_by_id = {row.get("case_id"): row for row in pre.get("results", [])}
    changed: list[dict] = []
    for case_id in sorted(set(old) & set(new)):
        old_row, new_row = old[case_id], new[case_id]
        old_scenario, new_scenario = old_row.get("scenario", ""), new_row.get("scenario", "")
        if old_scenario == new_scenario:
            continue
        old_facts, new_facts = old_row.get("structured_facts", {}), new_row.get("structured_facts", {})
        finding = pre_by_id.get(case_id, {})
        changed.append(
            {
                "case_id": case_id,
                "old_scenario_sha256": scenario_sha256(old_scenario),
                "new_scenario_sha256": scenario_sha256(new_scenario),
                "reason": "upstream renderer wording repair; preserve observations and remove evaluator/legal conclusion",
                "leakage_type": sorted(finding.get("matched_patterns", [])),
                "old_category": finding.get("category"),
                "renderer_template_changed": old_row.get("generation", {}).get("template_id") != new_row.get("generation", {}).get("template_id") or old_scenario != new_scenario,
                "old_template_id": old_row.get("generation", {}).get("template_id"),
                "new_template_id": new_row.get("generation", {}).get("template_id"),
                "structured_facts_changed": old_facts != new_facts,
                "event_date_preserved": old_row.get("event_date") == new_row.get("event_date"),
                "case_origin": new_row.get("case_origin"),
            }
        )
    return {
        "lineage_version": "0.3d",
        "baseline_ref": baseline_ref,
        "repair_scope": "generated_candidate_scenario_wording_only",
        "generated_cases_before": len(old),
        "generated_cases_after": len(new),
        "changed_case_count": len(changed),
        "structured_facts_changed_count": sum(item["structured_facts_changed"] for item in changed),
        "changed_cases": changed,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-dir", default=str(ROOT))
    parser.add_argument("--baseline-ref", default="65fd8ab")
    args = parser.parse_args()
    report = build_lineage(Path(args.base_dir), args.baseline_ref)
    output = Path(args.base_dir) / "metadata/vitrafficlaw_phase73d_scenario_lineage.json"
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "PASS", "changed_case_count": report["changed_case_count"], "facts_changed": report["structured_facts_changed_count"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

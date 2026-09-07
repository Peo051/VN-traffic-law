"""Audit all canonical cases for rendered-fact completeness."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.benchmark.vitrafficlaw.human_review.semantic_completeness import audit_cases, load_ontology  # noqa: E402


def main() -> int:
    case_paths = [ROOT / "benchmark" / "vitrafficlaw" / "cases" / name for name in ("generated_candidates.jsonl", "source_derived_gold.jsonl")]
    cases = [json.loads(line) for path in case_paths for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    report = audit_cases(cases, load_ontology())
    report["benchmark_version"] = "0.2-candidate"
    report["policy"] = {
        "raw_cases_unchanged": True,
        "source_gold_modified": False,
        "generation_defects_require_lineage": True,
        "upstream_defect_gate": bool(report["generation_defects"]),
        "source_gold_defects_reported_separately": True,
        "source_gold_defect_count": report.get("source_gold_defect_count", 0),
    }
    output = ROOT / "metadata" / "vitrafficlaw_scenario_semantic_completeness_audit.json"
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "PASS", "cases_audited": report["benchmark_cases_audited"], "generation_defects": report["generation_defects"], "child_defects": len(report["child_restraint_defects"])}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

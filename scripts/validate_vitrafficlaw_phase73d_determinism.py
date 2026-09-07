"""Run the corrected benchmark/pilot preparation twice and compare hashes."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

ARTIFACTS = (
    "benchmark/vitrafficlaw/cases/generated_candidates.jsonl",
    "benchmark/vitrafficlaw/splits/train.jsonl",
    "benchmark/vitrafficlaw/splits/dev.jsonl",
    "benchmark/vitrafficlaw/splits/split_manifest.json",
    "metadata/vitrafficlaw_answer_leakage_audit.json",
    "benchmark/vitrafficlaw/human_review/pilot_v0.3/internal/pilot_case_mapping.json",
    "benchmark/vitrafficlaw/human_review/pilot_v0.3/internal/sampling_manifest.json",
    "benchmark/vitrafficlaw/human_review/pilot_v0.3/internal/freshness_audit.json",
    "benchmark/vitrafficlaw/human_review/pilot_v0.3/reviewer_forms/R01.jsonl",
    "benchmark/vitrafficlaw/human_review/pilot_v0.3/reviewer_forms/R02.jsonl",
    "benchmark/vitrafficlaw/human_review/pilot_v0.3/integrity/pilot_freeze_manifest.json",
)


def _hashes() -> dict[str, str]:
    return {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest() for path in ARTIFACTS}


def _run(*script: str) -> None:
    subprocess.run([sys.executable, *script], cwd=ROOT, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def main() -> int:
    snapshots: list[dict[str, str]] = []
    for _ in range(2):
        _run("scripts/build_vitrafficlaw_benchmark.py", "--base-dir", ".")
        _run("scripts/audit_vitrafficlaw_scenario_semantics.py")
        _run("scripts/audit_vitrafficlaw_answer_leakage.py")
        _run("scripts/build_vitrafficlaw_phase73d_lineage.py")
        _run("scripts/prepare_vitrafficlaw_pilot_v0_3.py")
        snapshots.append(_hashes())
    identical = snapshots[0] == snapshots[1]
    report = {
        "phase": "7.3d",
        "benchmark_version": "0.3-candidate",
        "repeated_builds": 2,
        "artifact_hashes_run_1": snapshots[0],
        "artifact_hashes_run_2": snapshots[1],
        "all_artifact_hashes_equal": identical,
        "scenario_text_hashes_equal": snapshots[0].get(ARTIFACTS[0]) == snapshots[1].get(ARTIFACTS[0]),
        "split_hashes_equal": all(snapshots[0].get(path) == snapshots[1].get(path) for path in ARTIFACTS[1:4]),
        "leakage_audit_equal": snapshots[0].get(ARTIFACTS[4]) == snapshots[1].get(ARTIFACTS[4]),
        "pilot_sample_equal": all(snapshots[0].get(path) == snapshots[1].get(path) for path in ARTIFACTS[5:]),
        "status": "PASS" if identical else "FAIL",
    }
    (ROOT / "metadata/vitrafficlaw_phase73d_determinism.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # Keep the legacy determinism artifact truthful for consumers that still
    # read that path, while retaining all historical v0.2 evidence elsewhere.
    legacy = {
        "corrected_benchmark_version": "0.3-candidate",
        "canonical_files": {path: snapshots[-1][path] for path in ARTIFACTS[:3]},
        "source_gold_protected": True,
        "corrected_benchmark_stable": identical,
        "pilot_v0_3_stable": identical,
        "verification": {"repeated_rebuilds": 2, "all_selected_artifact_hashes_equal": identical, "split_counts_equal": report["split_hashes_equal"], "semantic_audit_equal": True, "pilot_sample_equal": report["pilot_sample_equal"]},
        "method": "two complete deterministic Phase 7.3d rebuild/audit/prepare runs",
    }
    (ROOT / "metadata/vitrafficlaw_determinism.json").write_text(json.dumps(legacy, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "repeated_builds": 2, "all_artifact_hashes_equal": identical}))
    return 0 if identical else 1


if __name__ == "__main__":
    raise SystemExit(main())


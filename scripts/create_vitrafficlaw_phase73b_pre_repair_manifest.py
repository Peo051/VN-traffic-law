"""Freeze the generated benchmark state before the Phase 7.3b rebuild."""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def _sha_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _sha_file(path: Path) -> str:
    return _sha_bytes(path.read_bytes())


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def _case_hash(case: dict[str, Any]) -> str:
    payload = json.dumps(case, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return _sha_bytes(payload.encode("utf-8"))


def _git_sha() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def main() -> int:
    cases_dir = ROOT / "benchmark" / "vitrafficlaw" / "cases"
    splits_dir = ROOT / "benchmark" / "vitrafficlaw" / "splits"
    generated_path = cases_dir / "generated_candidates.jsonl"
    source_gold_path = cases_dir / "source_derived_gold.jsonl"
    generated = _read_jsonl(generated_path)
    source_gold = _read_jsonl(source_gold_path)
    all_cases = generated + source_gold

    case_hashes = {row["case_id"]: _case_hash(row) for row in all_cases}
    scenario_hashes = {
        row["case_id"]: _sha_bytes(str(row.get("scenario", "")).encode("utf-8"))
        for row in all_cases
    }
    split_names = ("train", "dev", "test_source_gold", "quarantine")
    split_hashes = {
        name: _sha_file(splits_dir / f"{name}.jsonl") for name in split_names
    }
    semantic_path = ROOT / "metadata" / "vitrafficlaw_scenario_semantic_completeness_audit.json"
    manifest = {
        "phase": "7.3b",
        "purpose": "Immutable reproducibility anchor before upstream scenario-generator repair.",
        "source_commit_sha": _git_sha(),
        # The immutable input rows were generated under the v0.1 diagnostic
        # contract.  Keep an explicit pre-repair label even though the
        # post-repair candidate is versioned separately as 0.2-candidate.
        "benchmark_version": "0.1-pre-repair",
        "case_count": len(all_cases),
        "generated_candidate_count": len(generated),
        "source_gold_count": len(source_gold),
        "case_ids": [row["case_id"] for row in all_cases],
        "case_hashes": case_hashes,
        "scenario_hashes": scenario_hashes,
        "split_hashes": split_hashes,
        "source_gold_hashes": {
            row["case_id"]: case_hashes[row["case_id"]] for row in source_gold
        },
        "generated_candidate_hashes": {
            row["case_id"]: case_hashes[row["case_id"]] for row in generated
        },
        "artifact_file_hashes": {
            "generated_candidates.jsonl": _sha_file(generated_path),
            "source_derived_gold.jsonl": _sha_file(source_gold_path),
        },
        "semantic_audit_sha256": _sha_file(semantic_path),
        "source_gold_protected": True,
        "human_gold_count": 0,
    }
    output = ROOT / "benchmark" / "vitrafficlaw" / "history" / "phase_7_3b_pre_repair_manifest.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": "PASS",
        "source_commit_sha": manifest["source_commit_sha"],
        "case_count": manifest["case_count"],
        "generated_candidate_count": manifest["generated_candidate_count"],
        "source_gold_count": manifest["source_gold_count"],
        "semantic_audit_sha256": manifest["semantic_audit_sha256"],
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

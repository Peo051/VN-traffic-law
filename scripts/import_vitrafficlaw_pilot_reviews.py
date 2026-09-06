"""Import and freeze raw ViTrafficLawBench pilot review evidence.

The importer intentionally treats reviewer files as evidence, not as labels.
It copies bytes without parsing/re-serializing them and refuses to overwrite a
different artifact at an existing destination.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parents[1]
PILOT_VERSION = "0.1-diagnostic"
GUIDELINE_VERSION = "0.1"
EXPECTED_RECORD_COUNT = 25
DIAGNOSTIC_ROOT = ROOT / "benchmark" / "vitrafficlaw" / "human_review" / "pilot_v0.1_diagnostic"


class RawEvidenceConflict(RuntimeError):
    """Raised when an import would overwrite different raw evidence."""


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def parse_jsonl_bytes(data: bytes, *, path: Path) -> tuple[list[dict[str, Any]], list[str]]:
    rows: list[dict[str, Any]] = []
    errors: list[str] = []
    for line_number, line in enumerate(data.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append(f"{path.name}: line {line_number}: {exc.msg}")
            continue
        if not isinstance(value, dict):
            errors.append(f"{path.name}: line {line_number}: record is not an object")
            continue
        rows.append(value)
    return rows, errors


def validate_review_jsonl(path: Path, *, reviewer_label: str) -> dict[str, Any]:
    data = path.read_bytes()
    rows, parse_errors = parse_jsonl_bytes(data, path=path)
    ids = [row.get("review_case_id") for row in rows]
    duplicate_ids = sorted({case_id for case_id in ids if ids.count(case_id) > 1})
    missing_ids = sum(case_id is None for case_id in ids)
    return {
        "label": reviewer_label,
        "source_filename": path.name,
        "non_empty": bool(data.strip()),
        "parse_ok": not parse_errors,
        "parse_errors": parse_errors,
        "record_count": len(rows),
        "unique_case_id_count": len(set(ids)),
        "duplicate_case_ids": duplicate_ids,
        "missing_case_id_count": missing_ids,
        "case_ids": ids,
        "reviewer_ids_present": sorted({row.get("reviewer_id") for row in rows if row.get("reviewer_id") is not None}),
    }


def _copy_bytes(source: Path, destination: Path) -> dict[str, Any]:
    source_bytes = source.read_bytes()
    source_hash = sha256_bytes(source_bytes)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        destination_hash = sha256_file(destination)
        if destination_hash != source_hash:
            raise RawEvidenceConflict(f"RAW_EVIDENCE_CONFLICT: {destination}")
        status = "already_imported"
    else:
        destination.write_bytes(source_bytes)
        status = "imported"
    destination_bytes = destination.read_bytes()
    destination_hash = sha256_bytes(destination_bytes)
    if source_hash != destination_hash:
        raise RawEvidenceConflict(f"RAW_EVIDENCE_HASH_MISMATCH: {destination}")
    return {
        "source_filename": source.name,
        "destination": destination.as_posix(),
        "bytes": len(source_bytes),
        "sha256": source_hash,
        "line_count": len(source_bytes.splitlines()),
        "status": status,
        "hash_preserved": True,
    }


def _ensure_empty_file(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_bytes() != b"":
        raise RawEvidenceConflict(f"existing adjudication file is not empty: {path}")
    if not path.exists():
        path.write_bytes(b"")


def _relative(path: Path, repo_root: Path) -> str:
    return path.relative_to(repo_root).as_posix()


def _repository_commit(repo_root: Path) -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo_root, text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def _human_gold_snapshot(repo_root: Path) -> dict[str, Any]:
    path = repo_root / "benchmark" / "vitrafficlaw" / "cases" / "human_reviewed_gold.jsonl"
    data = path.read_bytes() if path.exists() else b""
    rows, errors = parse_jsonl_bytes(data, path=path)
    return {"path": _relative(path, repo_root), "exists": path.exists(), "bytes": len(data), "sha256": sha256_bytes(data), "record_count": len(rows), "parse_errors": errors}


def _canonical_paths(repo_root: Path) -> set[str]:
    paths = [
        repo_root / "benchmark" / "vitrafficlaw" / "cases" / name
        for name in ("generated_candidates.jsonl", "source_derived_gold.jsonl", "human_reviewed_gold.jsonl")
    ]
    paths.extend(repo_root / "benchmark" / "vitrafficlaw" / "splits" / f"{name}.jsonl" for name in ("train", "dev", "test_source_gold", "quarantine"))
    paths.extend(repo_root / name for name in ("rules", "ontology", "temporal"))
    return {_relative(path, repo_root) for path in paths}


def _canonical_changes(repo_root: Path) -> list[str]:
    roots = _canonical_paths(repo_root)
    changed = _git_changed_paths(repo_root)
    return sorted(
        path for path in changed
        if any(path == root or path.startswith(root.rstrip("/") + "/") for root in roots)
    )


def _git_changed_paths(repo_root: Path) -> set[str]:
    changed: set[str] = set()
    for args in (("diff", "--name-only"), ("diff", "--cached", "--name-only")):
        try:
            output = subprocess.check_output(["git", *args], cwd=repo_root, text=True)
        except (OSError, subprocess.CalledProcessError):
            continue
        changed.update(line.strip().replace("\\", "/") for line in output.splitlines() if line.strip())
    return changed


def _write_readme(path: Path) -> None:
    path.write_text(
        "# ViTrafficLawBench pilot v0.1-diagnostic raw evidence\n\n"
        "This directory freezes the first diagnostic human-review evidence import.\n\n"
        "R01 and R02 each supplied 25 structured records for the same pilot case\n"
        "IDs. The pilot uncovered methodological issues; the raw files are\n"
        "preserved byte-for-byte and are not normalized,\n"
        "compared for agreement, adjudicated, or promoted to Human Gold in this\n"
        "phase. R02 has a candidate JSONL file and a separate alternate artifact;\n"
        "its authoritative version remains unresolved.\n\n"
        "Known blockers are documented in `integrity/pilot_integrity_report.md`:\n"
        "case-ID semantic leakage, semantically incomplete scenarios, schema\n"
        "normalization, task-scope ambiguity, and legal-source review. The next\n"
        "phase is Phase 7.3a pilot integrity correction. Phase 8 has not started.\n",
        encoding="utf-8",
    )


def import_reviews(
    *,
    r01_jsonl: Path,
    r01_summary: Path,
    r02_jsonl: Path,
    r02_alternate: Path,
    repo_root: Path = ROOT,
) -> dict[str, Any]:
    sources = (r01_jsonl, r01_summary, r02_jsonl, r02_alternate)
    missing = [str(path) for path in sources if not path.exists() or not path.is_file()]
    if missing:
        raise FileNotFoundError("missing input file(s): " + ", ".join(missing))

    r01_validation = validate_review_jsonl(r01_jsonl, reviewer_label="R01")
    r02_validation = validate_review_jsonl(r02_jsonl, reviewer_label="R02_candidate")
    r02_alternate_validation = validate_review_jsonl(r02_alternate, reviewer_label="R02_alternate")
    for validation in (r01_validation, r02_validation):
        if not validation["non_empty"] or not validation["parse_ok"]:
            raise ValueError(f"{validation['label']} JSONL is empty or invalid: {validation['parse_errors']}")
        if validation["record_count"] != EXPECTED_RECORD_COUNT:
            raise ValueError(f"{validation['label']} requires 25 records, found {validation['record_count']}")
        if validation["unique_case_id_count"] != EXPECTED_RECORD_COUNT or validation["duplicate_case_ids"] or validation["missing_case_id_count"]:
            raise ValueError(f"{validation['label']} has duplicate or missing case IDs")

    r01_ids = set(r01_validation["case_ids"])
    r02_ids = set(r02_validation["case_ids"])
    shared = sorted(r01_ids & r02_ids)
    r01_only = sorted(r01_ids - r02_ids)
    r02_only = sorted(r02_ids - r01_ids)
    alignment = not r01_only and not r02_only and len(shared) == EXPECTED_RECORD_COUNT

    human_gold_before = _human_gold_snapshot(repo_root)
    changed_canonical_before = _canonical_changes(repo_root)
    output_root = repo_root / "benchmark" / "vitrafficlaw" / "human_review" / "pilot_v0.1_diagnostic"
    raw_r01 = output_root / "raw_annotations" / "R01"
    raw_r02 = output_root / "raw_annotations" / "R02"
    conflicting_r02 = output_root / "conflicting_artifacts" / "R02"
    normalized = output_root / "normalized_annotations"
    adjudication = output_root / "adjudication"
    integrity = output_root / "integrity"
    for path in (normalized, adjudication, integrity):
        path.mkdir(parents=True, exist_ok=True)
    (normalized / ".gitkeep").touch(exist_ok=True)
    _ensure_empty_file(adjudication / "adjudication_queue.jsonl")
    _ensure_empty_file(adjudication / "adjudication_decisions.jsonl")

    imported_files = [
        {**_copy_bytes(r01_jsonl, raw_r01 / "R01_first_pass.jsonl"), "role": "R01_first_pass"},
        {**_copy_bytes(r01_summary, raw_r01 / "R01_review_summary.md"), "role": "R01_summary"},
        {**_copy_bytes(r02_jsonl, raw_r02 / "R02_candidate_first_pass.jsonl"), "role": "R02_candidate_first_pass"},
        {**_copy_bytes(r02_alternate, conflicting_r02 / "R02_alternate_version.txt"), "role": "R02_alternate"},
    ]
    for item in imported_files:
        item["destination"] = _relative(repo_root / item["destination"], repo_root) if not Path(item["destination"]).is_absolute() else _relative(Path(item["destination"]), repo_root)

    human_gold_after = _human_gold_snapshot(repo_root)
    changed_canonical_after = _canonical_changes(repo_root)
    source_commit = _repository_commit(repo_root)
    annotation_manifest = {
        "pilot_version": PILOT_VERSION,
        "guideline_version": GUIDELINE_VERSION,
        "repository_source_commit": source_commit,
        "raw_annotations": {
            "R01": {
                "role": "candidate_first_pass",
                "authoritative_status": "candidate",
                "record_count": r01_validation["record_count"],
                "file": "benchmark/vitrafficlaw/human_review/pilot_v0.1_diagnostic/raw_annotations/R01/R01_first_pass.jsonl",
                "sha256": next(item["sha256"] for item in imported_files if item["role"] == "R01_first_pass") if any(item.get("role") == "R01_first_pass" for item in imported_files) else None,
                "original_filename": r01_jsonl.name,
            },
            "R02": {
                "role": "candidate_first_pass",
                "authoritative_status": "unresolved",
                "record_count": r02_validation["record_count"],
                "file": "benchmark/vitrafficlaw/human_review/pilot_v0.1_diagnostic/raw_annotations/R02/R02_candidate_first_pass.jsonl",
                "sha256": next(item["sha256"] for item in imported_files if item["source_filename"] == r02_jsonl.name),
                "original_filename": r02_jsonl.name,
            },
        },
        "conflicting_artifacts": [{
            "reviewer_id": "R02",
            "file": "benchmark/vitrafficlaw/human_review/pilot_v0.1_diagnostic/conflicting_artifacts/R02/R02_alternate_version.txt",
            "sha256": next(item["sha256"] for item in imported_files if item["source_filename"] == r02_alternate.name),
            "relationship": "alternate_or_derivative_version",
            "authority_status": "unresolved",
        }],
        "case_alignment": {"shared": len(shared), "r01_only": r01_only, "r02_only": r02_only, "pilot_case_alignment": "PASS" if alignment else "FAIL"},
        "human_gold_count": human_gold_after["record_count"],
        "status": "diagnostic_raw_evidence",
    }
    file_hashes = {"files": imported_files}
    import_validation = {
        "input_files_found": {path.name: True for path in sources},
        "R01_jsonl_parse": r01_validation,
        "R02_jsonl_parse": r02_validation,
        "R02_alternate_artifact": {
            "source_filename": r02_alternate.name,
            "non_empty": r02_alternate_validation["non_empty"],
            "parse_ok_as_jsonl": r02_alternate_validation["parse_ok"],
            "record_count_if_jsonl": r02_alternate_validation["record_count"],
            "case_ids_overlap_candidate": sorted(set(r02_alternate_validation["case_ids"]) & r02_ids) == sorted(r02_ids),
            "byte_identical_to_candidate": r02_alternate.read_bytes() == r02_jsonl.read_bytes(),
            "authority_status": "unresolved",
        },
        "R01_record_count": r01_validation["record_count"],
        "R02_record_count": r02_validation["record_count"],
        "R01_duplicate_case_ids": r01_validation["duplicate_case_ids"],
        "R02_duplicate_case_ids": r02_validation["duplicate_case_ids"],
        "shared_case_ids": shared,
        "r01_only_case_ids": r01_only,
        "r02_only_case_ids": r02_only,
        "pilot_case_alignment": "PASS" if alignment else "FAIL",
        "hash_preservation_checks": [{"destination": item["destination"], "sha256": item["sha256"], "hash_preserved": item["hash_preserved"]} for item in imported_files],
        "raw_files_modified": False,
        "raw_overwrites": 0,
        "human_gold_modified": human_gold_before["sha256"] != human_gold_after["sha256"],
        "human_gold_modified_expected": False,
        "canonical_benchmark_modified": bool(changed_canonical_after or changed_canonical_before),
        "canonical_benchmark_changed_paths": sorted(set(changed_canonical_before + changed_canonical_after)),
        "PILOT_RAW_ANNOTATION_COLLECTED": True,
        "R01_RAW_COUNT": r01_validation["record_count"],
        "R02_RAW_COUNT": r02_validation["record_count"],
        "RAW_ANNOTATIONS_TOTAL": r01_validation["record_count"] + r02_validation["record_count"],
        "PILOT_REVIEW_INTEGRITY": "pending_correction",
        "HUMAN_GOLD_COUNT": human_gold_after["record_count"],
        "READY_FOR_FULL_HUMAN_REVIEW": False,
        "FINAL_BENCHMARK_FROZEN": False,
        "agreement_status": "NOT_COMPUTED_PENDING_INTEGRITY_CORRECTION",
        "PHASE_7_3_RAW_PILOT": "COMPLETE",
        "PILOT_VERSION": PILOT_VERSION,
        "R02_AUTHORITY_STATUS": "unresolved",
        "NORMALIZED_ANNOTATIONS": 0,
        "ADJUDICATION_COMPLETED": False,
        "HUMAN_GOLD": human_gold_after["record_count"],
        "NEXT_PHASE": "PHASE_7_3a_PILOT_INTEGRITY_CORRECTION",
    }
    (integrity / "annotation_manifest.json").write_text(json.dumps(annotation_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (integrity / "file_hashes.json").write_text(json.dumps(file_hashes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (integrity / "import_validation.json").write_text(json.dumps(import_validation, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    _write_readme(output_root / "README.md")
    (integrity / "pilot_integrity_report.md").write_text(
        "# Pilot v0.1-diagnostic integrity report\n\n"
        "Raw evidence import completed without normalization or agreement calculation.\n\n"
        "## Imported evidence\n\n"
        "- R01 completed: 25/25\n"
        "- R02 candidate completed: 25/25\n"
        "- Raw annotations: 50\n"
        "- Human Gold: 0\n\n"
        "## Known blockers\n\n"
        "1. `R02_VERSION_CONFLICT` — candidate JSONL and alternate artifact are both preserved; authority is unresolved.\n"
        "2. `CASE_ID_LABEL_LEAKAGE` — case IDs expose semantic information in some records.\n"
        "3. `SCENARIO_SEMANTIC_COMPLETENESS` — some generated scenarios omit facts suggested by their IDs.\n"
        "4. `ANNOTATION_NORMALIZATION_REQUIRED` — raw reviewer schemas differ and remain untouched.\n"
        "5. `TASK_SCOPE_AMBIGUITY` — review notes identify ambiguity requiring later protocol correction.\n"
        "6. `LEGAL_SOURCE_REVIEW_REQUIRED` — source/citation decisions require a later integrity phase.\n\n"
        "Agreement, normalization, adjudication, Human Gold promotion, and Phase 8 are intentionally not started.\n",
        encoding="utf-8",
    )
    return {
        "output_root": _relative(output_root, repo_root),
        "annotation_manifest": annotation_manifest,
        "file_hashes": file_hashes,
        "import_validation": import_validation,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--r01-jsonl", type=Path, required=True)
    parser.add_argument("--r01-summary", type=Path, required=True)
    parser.add_argument("--r02-jsonl", type=Path, required=True)
    parser.add_argument("--r02-alternate", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = import_reviews(
            r01_jsonl=args.r01_jsonl,
            r01_summary=args.r01_summary,
            r02_jsonl=args.r02_jsonl,
            r02_alternate=args.r02_alternate,
        )
    except (FileNotFoundError, ValueError, RawEvidenceConflict) as exc:
        print(json.dumps({"status": "FAIL", "error": str(exc)}, ensure_ascii=False))
        return 1
    validation = result["import_validation"]
    print(json.dumps({"status": "PASS", "output_root": result["output_root"], "R01_RAW_COUNT": validation["R01_RAW_COUNT"], "R02_RAW_COUNT": validation["R02_RAW_COUNT"], "pilot_case_alignment": validation["pilot_case_alignment"], "agreement_status": validation["agreement_status"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

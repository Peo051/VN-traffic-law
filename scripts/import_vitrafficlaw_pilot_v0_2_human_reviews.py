"""Import and freeze supplied Pilot v0.2 reviewer evidence.

The importer is fail-closed for raw bytes.  It validates all sources before
copying, never overwrites an existing raw artifact, and writes only derived
normalization/diagnostic files after the raw evidence is verified.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.benchmark.vitrafficlaw.human_review.pilot_v0_2 import (  # noqa: E402
    CASE_COUNT,
    EXPECTED_RAW_SHA256,
    GUIDELINE_VERSION,
    PILOT_REL,
    diagnostic_markdown,
    diagnose_v02,
    normalize_v02_jsonl,
    read_jsonl_bytes,
    sha256_bytes,
    sha256_file,
    write_json,
    write_jsonl,
)

REVIEWERS = ("R01", "R02")

RAW_DESTINATIONS = {
    "R01": {
        "R01_pilot_v0.2_first_pass.jsonl": "R01_pilot_v0.2_first_pass.jsonl",
        "R01_pilot_v0.2_summary.md": "R01_pilot_v0.2_summary.md",
        "R01_pilot_v0.2_freeze_manifest.json": "R01_pilot_v0.2_freeze_manifest.json",
        "R01_pilot_v0.2_first_pass.sha256": "R01_pilot_v0.2_first_pass.sha256",
    },
    "R02": {
        "R02_pilot_v0.2_first_pass.jsonl": "R02_pilot_v0.2_first_pass.jsonl",
        "R02_pilot_v0.2_summary.md": "R02_pilot_v0.2_summary.md",
        "R02_pilot_v0.2_manifest.json": "R02_pilot_v0.2_manifest.json",
        "R02_pilot_v0.2_SHA256SUMS.txt": "R02_pilot_v0.2_SHA256SUMS.txt",
    },
}


class RawEvidenceHashMismatch(RuntimeError):
    """Raised when supplied and destination raw bytes do not match."""


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _copy_immutable(source: Path, destination: Path) -> dict[str, Any]:
    source_bytes = source.read_bytes()
    source_hash = sha256_bytes(source_bytes)
    if destination.exists():
        destination_bytes = destination.read_bytes()
        destination_hash = sha256_bytes(destination_bytes)
        if destination_bytes != source_bytes or destination_hash != source_hash:
            raise RawEvidenceHashMismatch(f"RAW_EVIDENCE_HASH_MISMATCH: {destination}")
        state = "already_present_same_bytes"
    else:
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(source_bytes)
        destination_hash = sha256_bytes(destination.read_bytes())
        if destination_hash != source_hash:
            raise RawEvidenceHashMismatch(f"RAW_EVIDENCE_HASH_MISMATCH: {destination}")
        state = "copied"
    return {
        "source": str(source),
        "destination": destination.relative_to(ROOT).as_posix(),
        "bytes": len(source_bytes),
        "source_sha256": source_hash,
        "destination_sha256": destination_hash,
        "byte_preserved": source_hash == destination_hash,
        "state": state,
    }


def _declared_hashes(path: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        match = re.match(r"^([0-9a-fA-F]{64})\s+[* ]?(.+?)\s*$", line)
        if match:
            result[Path(match.group(2)).name] = match.group(1).lower()
    return result


def _validate_reviewer_input(downloads: Path, reviewer: str) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, Any]]:
    jsonl_name = f"{reviewer}_pilot_v0.2_first_pass.jsonl"
    source = downloads / jsonl_name
    if not source.exists():
        raise FileNotFoundError(source)
    raw_bytes = source.read_bytes()
    actual_hash = sha256_bytes(raw_bytes)
    expected_hash = EXPECTED_RAW_SHA256[reviewer]
    if actual_hash != expected_hash:
        raise RawEvidenceHashMismatch(f"RAW_EVIDENCE_HASH_MISMATCH: {reviewer} expected {expected_hash}, actual {actual_hash}")
    rows = read_jsonl_bytes(raw_bytes)
    ids = [row.get("review_case_id") or row.get("opaque_review_id") for row in rows]
    expected_ids = [f"HR2_{index:04d}" for index in range(1, CASE_COUNT + 1)]
    if len(rows) != CASE_COUNT or ids != expected_ids or len(set(ids)) != CASE_COUNT:
        raise ValueError(f"{reviewer} case count/opaque IDs are not exactly HR2_0001..HR2_0025")
    wrong_guideline = [identifier for identifier, row in zip(ids, rows) if row.get("guideline_version") != GUIDELINE_VERSION]
    if wrong_guideline:
        raise ValueError(f"{reviewer} guideline version mismatch: {wrong_guideline}")
    if reviewer == "R01":
        manifest_path = downloads / "R01_pilot_v0.2_freeze_manifest.json"
        manifest = _json(manifest_path)
        if not str(manifest.get("reviewer", "")).startswith("R01") or manifest.get("case_count") != CASE_COUNT or str(manifest.get("guideline_version")) != GUIDELINE_VERSION:
            raise ValueError("R01 supplied freeze manifest has a reviewer/count/guideline discrepancy")
        if manifest.get("review_ids") != expected_ids:
            raise ValueError("R01 supplied freeze manifest opaque IDs differ")
        if manifest.get("first_pass_file") and Path(str(manifest["first_pass_file"])).name != jsonl_name:
            raise ValueError("R01 supplied freeze manifest first-pass filename differs")
        if manifest.get("first_pass_sha256") and str(manifest["first_pass_sha256"]).lower() != actual_hash:
            raise RawEvidenceHashMismatch("RAW_EVIDENCE_HASH_MISMATCH: R01 freeze manifest first-pass hash differs")
        declared_path = downloads / "R01_pilot_v0.2_first_pass.sha256"
    else:
        manifest_path = downloads / "R02_pilot_v0.2_manifest.json"
        manifest = _json(manifest_path) if manifest_path.exists() else {}
        if manifest and (manifest.get("reviewer") != "R02" or str(manifest.get("guideline_version")) != GUIDELINE_VERSION):
            raise ValueError("R02 supplied manifest has a reviewer/guideline discrepancy")
        if manifest:
            for item in manifest.get("files", []):
                if not isinstance(item, Mapping) or not item.get("path") or not item.get("sha256"):
                    raise ValueError("R02 supplied manifest contains an invalid file entry")
                declared_file = downloads / Path(str(item["path"])).name
                if not declared_file.exists():
                    raise FileNotFoundError(declared_file)
                declared_actual = sha256_file(declared_file)
                if declared_actual != str(item["sha256"]).lower():
                    raise RawEvidenceHashMismatch(f"RAW_EVIDENCE_HASH_MISMATCH: R02 manifest hash for {declared_file.name}")
        declared_path = downloads / "R02_pilot_v0.2_SHA256SUMS.txt"
    declared = _declared_hashes(declared_path) if declared_path.exists() else {}
    if declared.get(jsonl_name) != expected_hash:
        raise RawEvidenceHashMismatch(f"RAW_EVIDENCE_HASH_MISMATCH: {reviewer} supplied checksum declaration does not match expected hash")
    summary_name = f"{reviewer}_pilot_v0.2_summary.md"
    summary_path = downloads / summary_name
    if not summary_path.exists():
        raise FileNotFoundError(summary_path)
    return rows, {
        "reviewer": reviewer,
        "jsonl_name": jsonl_name,
        "jsonl_source_sha256": actual_hash,
        "record_count": len(rows),
        "opaque_ids": ids,
        "guideline_version_counts": {GUIDELINE_VERSION: len(rows)},
        "summary_name": summary_name,
        "summary_source_sha256": sha256_file(summary_path),
        "declared_hashes": declared,
        "manifest_name": manifest_path.name if manifest_path.exists() else None,
        "manifest_source_sha256": sha256_file(manifest_path) if manifest_path.exists() else None,
    }, manifest


def _check_alignment(rows: Mapping[str, list[dict[str, Any]]]) -> dict[str, Any]:
    keyed = {reviewer: {row.get("review_case_id") or row.get("opaque_review_id"): row for row in values} for reviewer, values in rows.items()}
    left, right = keyed["R01"], keyed["R02"]
    shared = sorted(set(left) & set(right))
    scenario_mismatch = [identifier for identifier in shared if left[identifier].get("scenario") != right[identifier].get("scenario")]
    date_mismatch = [identifier for identifier in shared if left[identifier].get("event_date") != right[identifier].get("event_date")]
    if set(left) != set(right) or scenario_mismatch or date_mismatch:
        raise ValueError({"PILOT_INPUT_MISMATCH": {"r01_only": sorted(set(left) - set(right)), "r02_only": sorted(set(right) - set(left)), "scenario_mismatch": scenario_mismatch, "event_date_mismatch": date_mismatch}})
    return {"shared": shared, "r01_only": sorted(set(left) - set(right)), "r02_only": sorted(set(right) - set(left)), "scenario_identity": True, "event_date_identity": True, "scenario_mismatch": [], "event_date_mismatch": []}


def _protected_baseline() -> dict[str, Any]:
    freeze_path = ROOT / PILOT_REL / "pilot_freeze_manifest.json"
    freeze = _json(freeze_path)
    actual = {path: sha256_file(ROOT / path) for path in freeze.get("protected_artifact_hashes", {})}
    expected = freeze.get("protected_artifact_hashes", {})
    if actual != expected:
        changed = sorted(path for path in set(actual) | set(expected) if actual.get(path) != expected.get(path))
        raise RuntimeError(f"canonical benchmark artifact changed before import: {changed}")
    return {"stored_hashes": expected, "actual_hashes": actual, "changed_paths": []}


def _raw_v01_regression() -> dict[str, Any]:
    path = ROOT / "benchmark/vitrafficlaw/human_review/pilot_v0.1_diagnostic/integrity/file_hashes.json"
    if not path.exists():
        return {"status": "FAIL", "errors": ["missing Pilot v0.1 file_hashes.json"]}
    checks = []
    for item in _json(path).get("files", []):
        target = ROOT / item["destination"]
        actual = sha256_file(target)
        checks.append({"path": item["destination"], "expected": item.get("sha256"), "actual": actual, "preserved": actual == item.get("sha256")})
    return {"status": "PASS" if checks and all(item["preserved"] for item in checks) else "FAIL", "checks": checks}


def import_reviews(downloads: Path, *, root: Path = ROOT) -> dict[str, Any]:
    global ROOT
    ROOT = Path(root).resolve()
    downloads = Path(downloads)
    rows: dict[str, list[dict[str, Any]]] = {}
    source_meta: dict[str, Any] = {}
    manifests: dict[str, Any] = {}
    for reviewer in ("R01", "R02"):
        current_rows, metadata, manifest = _validate_reviewer_input(downloads, reviewer)
        rows[reviewer], source_meta[reviewer], manifests[reviewer] = current_rows, metadata, manifest
    alignment = _check_alignment(rows)
    baseline = _protected_baseline()
    pilot = ROOT / PILOT_REL
    adjudication = pilot / "adjudication"
    for name in ("adjudication_queue.jsonl", "adjudication_decisions.jsonl"):
        target = adjudication / name
        if target.exists() and target.read_bytes().strip():
            raise RuntimeError(f"adjudication artifact is not empty: {target}")

    imported: list[dict[str, Any]] = []
    # Validate every source above before this first raw write.
    for reviewer, mapping in RAW_DESTINATIONS.items():
        for source_name, destination_name in mapping.items():
            source = downloads / source_name
            if not source.exists():
                if reviewer == "R02" and source_name in {"R02_pilot_v0.2_manifest.json", "R02_pilot_v0.2_SHA256SUMS.txt"}:
                    continue
                raise FileNotFoundError(source)
            item = _copy_immutable(source, pilot / "raw_annotations" / reviewer / destination_name)
            item["reviewer"] = reviewer
            imported.append(item)

    normalized_paths: dict[str, str] = {}
    normalized_meta: dict[str, Any] = {}
    for reviewer in ("R01", "R02"):
        raw_path = pilot / "raw_annotations" / reviewer / f"{reviewer}_pilot_v0.2_first_pass.jsonl"
        normalized, metrics = normalize_v02_jsonl(raw_path, reviewer_id=reviewer)
        output = pilot / "normalized_annotations" / f"{reviewer}_normalized.jsonl"
        write_jsonl(output, normalized)
        normalized_paths[reviewer] = output.relative_to(ROOT).as_posix()
        normalized_meta[reviewer] = metrics

    loaded_normalized = {}
    for reviewer in ("R01", "R02"):
        normalized_path = ROOT / normalized_paths[reviewer]
        loaded_normalized[reviewer] = read_jsonl_bytes(normalized_path.read_bytes())
    comparison, disagreement_candidates = diagnose_v02(loaded_normalized)
    diagnostic_dir = pilot / "diagnostic"
    write_json(diagnostic_dir / "pilot_v0.2_diagnostic_comparison.json", comparison)
    (diagnostic_dir / "pilot_v0.2_diagnostic_comparison.md").write_text(diagnostic_markdown(comparison), encoding="utf-8")
    write_jsonl(diagnostic_dir / "disagreement_candidates.jsonl", disagreement_candidates)

    adjudication.mkdir(parents=True, exist_ok=True)
    for name in ("adjudication_queue.jsonl", "adjudication_decisions.jsonl"):
        target = adjudication / name
        if not target.exists():
            target.write_bytes(b"")

    raw_files = [{**item, "reviewer": next(reviewer for reviewer in REVIEWERS if f"/raw_annotations/{reviewer}/" in item["destination"].replace("\\", "/"))} for item in imported]
    existing_raw_manifest_path = pilot / "integrity/raw_annotation_manifest.json"
    existing_raw_manifest = _json(existing_raw_manifest_path) if existing_raw_manifest_path.exists() else {}
    raw_manifest = {
        "status": "RAW_REVIEW_EVIDENCE_IMPORTED_IMMUTABLE",
        "diagnostic_only": True,
        "pilot_version": "0.2",
        "guideline_version": GUIDELINE_VERSION,
        "imported_at": existing_raw_manifest.get("imported_at") or _now(),
        "source_commit": "c441ecd",
        "files": raw_files,
        "records": {reviewer: source_meta[reviewer]["record_count"] for reviewer in REVIEWERS},
        "raw_annotations": sum(source_meta[reviewer]["record_count"] for reviewer in REVIEWERS),
        "human_gold": 0,
        "adjudication_started": False,
        "human_gold_promoted": False,
    }
    integrity_dir = pilot / "integrity"
    write_json(integrity_dir / "raw_annotation_manifest.json", raw_manifest)
    hash_entries = []
    for item in imported:
        hash_entries.append({"reviewer": item.get("reviewer"), "path": item["destination"], "sha256": item["destination_sha256"], "bytes": item["bytes"], "byte_preserved": item["byte_preserved"]})
    write_json(integrity_dir / "file_hashes.json", {"pilot_version": "0.2", "files": hash_entries})
    import_validation = {
        "status": "PASS",
        "raw_hashes": {reviewer: {"expected": EXPECTED_RAW_SHA256[reviewer], "actual": source_meta[reviewer]["jsonl_source_sha256"], "match": EXPECTED_RAW_SHA256[reviewer] == source_meta[reviewer]["jsonl_source_sha256"]} for reviewer in REVIEWERS},
        "case_counts": {reviewer: source_meta[reviewer]["record_count"] for reviewer in REVIEWERS},
        "case_alignment": alignment,
        "guideline_version": {reviewer: source_meta[reviewer]["guideline_version_counts"] for reviewer in REVIEWERS},
        "all_raw_files_byte_preserved": all(item["byte_preserved"] for item in imported),
        "raw_modifications": 0,
        "canonical_benchmark_modifications": baseline["changed_paths"],
        "canonical_baseline": baseline,
        "pilot_v0_1_regression": _raw_v01_regression(),
        "normalized_records": sum(len(value) for value in loaded_normalized.values()),
        "human_gold_before": 0,
        "human_gold_after": 0,
        "adjudication_started": False,
        "source_gold_inspected_for_reviewer_correctness": False,
    }
    write_json(integrity_dir / "import_validation.json", import_validation)
    (integrity_dir / "pilot_v0.2_integrity_report.md").write_text(
        "# Pilot v0.2 raw evidence integrity\n\n"
        "**RAW EVIDENCE IMMUTABLE. DIAGNOSTIC ONLY.**\n\n"
        f"- R01 records: {source_meta['R01']['record_count']} ({source_meta['R01']['jsonl_source_sha256']})\n"
        f"- R02 records: {source_meta['R02']['record_count']} ({source_meta['R02']['jsonl_source_sha256']})\n"
        f"- Raw files byte-preserved: {import_validation['all_raw_files_byte_preserved']}\n"
        f"- Scenario/date identity: {alignment['scenario_identity']} / {alignment['event_date_identity']}\n"
        "- Human Gold: 0\n- Adjudication started: false\n",
        encoding="utf-8",
    )

    metadata_import = {
        "status": "PILOT_V0_2_RAW_REVIEW_COMPLETED",
        "PILOT_V0_2_RAW_REVIEW_COMPLETED": True,
        "PILOT_V0_2_STARTED": True,
        "PILOT_V0_2_COMPLETED": True,
        "pilot_status": "diagnostic_completed_pending_methodology_correction",
        "PILOT_V0_2_STATUS": "diagnostic_completed_pending_methodology_correction",
        "diagnostic_only": True,
        "not_final_iaa": True,
        "pilot_version": "0.2",
        "guideline_version": GUIDELINE_VERSION,
        "source_commit": "c441ecd",
        "r01_raw": "25/25",
        "r02_raw": "25/25",
        "raw_annotations": 50,
        "normalized_diagnostic_annotations": 50,
        "raw_files": raw_files,
        "normalized_files": normalized_paths,
        "normalization_metrics": normalized_meta,
        "alignment": alignment,
        "comparison_path": (pilot / "diagnostic/pilot_v0.2_diagnostic_comparison.json").relative_to(ROOT).as_posix(),
        "human_gold": 0,
        "adjudication_completed": False,
        "ready_for_full_human_review": False,
        "final_benchmark_frozen": False,
        "next_phase": "PHASE_7_3D_METHODOLOGY_CORRECTION",
    }
    write_json(ROOT / "metadata/vitrafficlaw_pilot_v0_2_human_review_import.json", metadata_import)
    write_json(ROOT / "metadata/vitrafficlaw_pilot_v0_2_diagnostic_agreement.json", comparison)
    (ROOT / "metadata/vitrafficlaw_pilot_v0_2_diagnostic_agreement.md").write_text(diagnostic_markdown(comparison), encoding="utf-8")
    return {"import_validation": import_validation, "comparison": comparison, "metadata": metadata_import}


def main() -> int:
    parser = argparse.ArgumentParser(description="Import immutable ViTrafficLaw Pilot v0.2 human review evidence")
    parser.add_argument("--downloads-dir", type=Path, default=Path(r"C:\Users\HOAI TRAN\Downloads"))
    parser.add_argument("--base-dir", type=Path, default=ROOT)
    args = parser.parse_args()
    try:
        result = import_reviews(args.downloads_dir, root=args.base_dir)
    except (FileNotFoundError, ValueError, RawEvidenceHashMismatch, RuntimeError) as exc:
        print(json.dumps({"status": "FAIL", "error": str(exc)}, ensure_ascii=False))
        return 1
    status = result["import_validation"]["status"]
    print(json.dumps({"status": status, "r01": 25, "r02": 25, "raw_annotations": 50, "human_gold": 0, "status_classification": result["metadata"]["pilot_status"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

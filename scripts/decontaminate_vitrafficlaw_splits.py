"""Quarantine generated train/dev cases that reconstruct Source Gold scenarios.

Source Gold is immutable.  Quarantine preserves the 950-case corpus while removing
blocking generated cases from model-eligible train/dev splits.
"""

from __future__ import annotations

import json
import sys
import hashlib
import subprocess
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.benchmark.vitrafficlaw.review_protocol import (  # noqa: E402
    ANNOTATION,
    BENCHMARK,
    CASES,
    HUMAN_REVIEW,
    METADATA,
    SPLITS,
    audit_reconstruction_overlaps,
    audit_scenario_overlap,
    audit_source_contamination,
    build_manifest,
    load_all_cases,
    load_split_cases,
    read_jsonl,
    split_hashes,
    write_jsonl,
)


def _write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes() if path.exists() else b"").hexdigest()


def _case_map() -> dict[str, dict]:
    return {row["case_id"]: row for row in load_all_cases()}


def _dedupe_rows(rows: list[dict]) -> list[dict]:
    """Keep the first row for each case ID while preserving deterministic order."""

    seen: set[str] = set()
    unique: list[dict] = []
    for row in rows:
        case_id = row["case_id"]
        if case_id in seen:
            continue
        seen.add(case_id)
        unique.append(row)
    return unique


def _baseline_split_membership(current: dict[str, list[dict]]) -> dict[str, str]:
    """Recover the pre-7.2a train/dev membership once, then persist it."""
    membership: dict[str, str] = {}
    for split in ("train", "dev", "test_source_gold"):
        try:
            raw = subprocess.check_output(
                ["git", "show", f"ef491bbac089329e5ba398a43ab47d864ad9dfe0:benchmark/vitrafficlaw/splits/{split}.jsonl"],
                cwd=ROOT,
                stderr=subprocess.DEVNULL,
            ).decode("utf-8")
            rows = [json.loads(line) for line in raw.splitlines() if line.strip()]
        except (OSError, subprocess.CalledProcessError, UnicodeDecodeError):
            rows = current.get(split, [])
        membership.update({row["case_id"]: split for row in rows})
    return membership


def _split_manifest(splits: dict[str, list[dict]], *, quarantined: set[str]) -> dict:
    model_splits = {name: rows for name, rows in splits.items() if name in {"train", "dev", "test_source_gold", "quarantine"}}
    manifest = {
        "benchmark_name": "ViTrafficLawBench",
        "benchmark_version": "0.2-candidate",
        "split_strategy": "leakage_aware_grouped_stratification_with_source_gold_quarantine",
        "counts": {name: len(rows) for name, rows in model_splits.items()},
        "counts_total": sum(len(rows) for rows in model_splits.values()),
        "status_distribution": {name: dict(Counter(row.get("expected", {}).get("status") for row in rows)) for name, rows in model_splits.items()},
        "vehicle_distribution": {name: dict(Counter(row.get("structured_facts", {}).get("vehicle_type", "unknown") for row in rows)) for name, rows in model_splits.items()},
        "quarantine_case_ids": sorted(quarantined),
        "model_eligible_train_case_ids": [row["case_id"] for row in splits["train"]],
        "model_eligible_dev_case_ids": [row["case_id"] for row in splits["dev"]],
        "protected_source_gold_case_ids": [row["case_id"] for row in splits["test_source_gold"]],
        "grouping_rules": [
            "Source Gold remains protected in test_source_gold.",
            "Blocking train/dev reconstructions are retained only in quarantine.",
            "Quarantine is excluded from model training, tuning, retrieval, and model selection.",
            "Human review may include quarantine cases without changing split membership.",
        ],
        "split_hashes": split_hashes(),
        "review_sample_hash": _sha256(HUMAN_REVIEW / "review_sample.jsonl"),
        "pilot_hash": _sha256(HUMAN_REVIEW / "pilot_assignments.jsonl"),
    }
    return manifest


def _reconcile_review_package(split_map: dict[str, str], original_map: dict[str, str], quarantine_ids: set[str]) -> None:
    sample_path = HUMAN_REVIEW / "review_sample.jsonl"
    sample = read_jsonl(sample_path)
    for row in sample:
        case_id = row["case_id"]
        row["original_split_before_phase_7_2a"] = original_map.get(case_id, row.get("split", "unknown"))
        row["split"] = split_map.get(case_id, "unknown")
        row["quarantine"] = case_id in quarantine_ids
        row["quarantine_reason"] = "source_gold_contamination" if case_id in quarantine_ids else None
        row["selected_review_reason"] = row.get("diagnostic_categories") or ["stratified_generated"]
        row["high_risk_tags"] = row.get("diagnostic_tags", [])
    write_jsonl(sample_path, sample)

    pilot = read_jsonl(HUMAN_REVIEW / "pilot_assignments.jsonl")
    pilot_meta = []
    for row in pilot:
        case_id = row["review_case_id"]
        pilot_meta.append({
            "review_case_id": case_id,
            "original_split_before_phase_7_2a": original_map.get(case_id, "unknown"),
            "corrected_split": split_map.get(case_id, "unknown"),
            "quarantine": case_id in quarantine_ids,
            "quarantine_reason": "source_gold_contamination" if case_id in quarantine_ids else None,
        })
    write_jsonl(HUMAN_REVIEW / "pilot_metadata.jsonl", pilot_meta)

    manifest = json.loads((HUMAN_REVIEW / "review_sample_manifest.json").read_text(encoding="utf-8"))
    refreshed = build_manifest(sample, seed=manifest["sampling_seed"], target_size=manifest["target_size"])
    refreshed.update({
        "original_split_membership_preserved": True,
        "quarantine_case_count_selected": sum(row["quarantine"] for row in sample),
        "selected_case_ids": [row["review_case_id"] for row in sample],
        "split_hashes": split_hashes(),
        "review_sample_hash": _sha256(HUMAN_REVIEW / "review_sample.jsonl"),
        "pilot_hash": _sha256(HUMAN_REVIEW / "pilot_assignments.jsonl"),
    })
    _write_json(HUMAN_REVIEW / "review_sample_manifest.json", refreshed)

    progress_path = HUMAN_REVIEW / "review_progress.json"
    progress = json.loads(progress_path.read_text(encoding="utf-8"))
    progress["quarantine_case_count_selected"] = sum(row["quarantine"] for row in sample)
    progress["ready_for_human_review_execution"] = False
    _write_json(progress_path, progress)


def main() -> int:
    current = load_split_cases()
    protected_test_path = SPLITS / "test_source_gold.jsonl"
    protected_test_bytes = protected_test_path.read_bytes() if protected_test_path.exists() else None
    original_map = {row["case_id"]: split for split in ("train", "dev", "test_source_gold", "quarantine") for row in current[split]}
    previous_audit_path = METADATA / "vitrafficlaw_contamination_audit.json"
    previous_audit = json.loads(previous_audit_path.read_text(encoding="utf-8")) if previous_audit_path.exists() else {}
    persisted_original_split = previous_audit.get("original_split_membership", {})
    prior_split_map = {
        row.get("generated_case_id"): row.get("generated_split")
        for row in previous_audit.get("overlaps", [])
        if row.get("generated_case_id")
    }
    original_case_split = {**_baseline_split_membership(current), **persisted_original_split}
    # Audit eligible rows plus already quarantined generated rows so the
    # persisted case-level evidence retains the final classification for every
    # historical pair, not a stale pre-quarantine warning.
    overlaps = audit_reconstruction_overlaps(
        current["train"] + current["quarantine"],
        current["dev"],
        current["test_source_gold"],
    )
    for row in overlaps:
        row["generated_split"] = original_case_split.get(
            row["generated_case_id"],
            prior_split_map.get(row["generated_case_id"], original_map.get(row["generated_case_id"], row["generated_split"])),
        )
    prior_overlaps = previous_audit.get("overlaps", [])
    # Keep evidence for pairs that are no longer eligible after quarantine,
    # while refreshing every pair still present with the current symmetric
    # surface-similarity classification.
    overlap_by_key = {
        (row.get("generated_case_id"), row.get("source_gold_case_id")): row
        for row in prior_overlaps
    }
    overlap_by_key.update({
        (row.get("generated_case_id"), row.get("source_gold_case_id")): row
        for row in overlaps
    })
    original_overlaps = list(overlap_by_key.values())
    blocking_rows = [row for row in overlaps if row["blocking"]]
    # Keep only currently blocking contamination rows; stale quarantine rows
    # are released when the fixed detector classifies them as non-blocking.
    quarantine_ids = {row["generated_case_id"] for row in blocking_rows}
    case_map = _case_map()
    released_ids = {
        row["case_id"] for row in current["quarantine"]
        if row["case_id"] not in quarantine_ids
    }
    assigned_ids = {row["case_id"] for rows in current.values() for row in rows}
    missing_ids = {
        case_id for case_id, original_split in original_case_split.items()
        if original_split in {"train", "dev"} and case_id not in assigned_ids and case_id not in quarantine_ids
    }
    restore_ids = released_ids | missing_ids
    restored_train = [case_map[case_id] for case_id in sorted(restore_ids) if original_case_split.get(case_id) == "train"]
    restored_dev = [case_map[case_id] for case_id in sorted(restore_ids) if original_case_split.get(case_id) == "dev"]

    # A Layer A rebuild rewrites train/dev but intentionally leaves the
    # quarantine evidence file in place.  Released IDs can therefore already
    # be present in the freshly partitioned train/dev lists.  Append only
    # genuinely absent restorations so this reconciliation remains idempotent
    # and cannot create duplicate primary-split memberships.
    train_rows = [row for row in current["train"] if row["case_id"] not in quarantine_ids]
    train_ids = {row["case_id"] for row in train_rows}
    train_rows.extend(row for row in restored_train if row["case_id"] not in train_ids)
    dev_rows = [row for row in current["dev"] if row["case_id"] not in quarantine_ids]
    dev_ids = {row["case_id"] for row in dev_rows}
    dev_rows.extend(row for row in restored_dev if row["case_id"] not in dev_ids)
    next_splits = {
        "train": _dedupe_rows(train_rows),
        "dev": _dedupe_rows(dev_rows),
        "test_source_gold": _dedupe_rows(list(current["test_source_gold"])),
        "quarantine": [
            {**case_map[case_id], "split": "quarantine", "quarantine_reason": "source_gold_contamination"}
            for case_id in sorted(quarantine_ids)
        ],
    }
    for name, rows in next_splits.items():
        target = SPLITS / f"{name}.jsonl"
        if name == "test_source_gold" and protected_test_bytes is not None:
            try:
                original_ids = [
                    json.loads(line)["case_id"]
                    for line in protected_test_bytes.decode("utf-8").splitlines()
                    if line.strip()
                ]
            except (UnicodeDecodeError, json.JSONDecodeError, KeyError):
                original_ids = []
            if original_ids == [row["case_id"] for row in rows]:
                target.write_bytes(protected_test_bytes)
                continue
        write_jsonl(target, rows)

    corrected_map = {row["case_id"]: split for split in next_splits for row in next_splits[split]}
    _reconcile_review_package(corrected_map, original_map, quarantine_ids)

    post_contamination = audit_source_contamination()
    overlap_audit = audit_scenario_overlap()
    level_counts = Counter(str(row["contamination_level"]) for row in original_overlaps)
    blocking_train = [row for row in original_overlaps if row["blocking"] and row["generated_split"] == "train"]
    blocking_dev = [row for row in original_overlaps if row["blocking"] and row["generated_split"] == "dev"]
    primary_train = [row for row in original_overlaps if row["generated_split"] == "train"]
    audit = {
        "status": "PASS" if not blocking_rows or post_contamination["status"] == "PASS" else "BLOCK",
        "surface_similarity_method": "difflib.SequenceMatcher over NFKC/casefold/whitespace-normalized scenario text",
        "near_duplicate_threshold": 0.85,
        "blocking_policy": {
            "exact_duplicate": True,
            "normalized_duplicate": True,
            "template_overlap": False,
            "fact_overlap": False,
            "template_fact_overlap": False,
            "temporal_reconstruction_overlap": False,
            "near_duplicate": True,
            "semantic_family_only": False,
        },
        "source_gold_protected": True,
        "original_split_membership": original_case_split,
        "total_reconstruction_overlaps_audited": len({row["source_gold_case_id"] for row in primary_train}),
        "primary_train_pair_count": len(primary_train),
        "dev_additional_pair_count": len([row for row in original_overlaps if row["generated_split"] == "dev"]),
        "all_pair_count": len(original_overlaps),
        "level_counts": {str(level): level_counts.get(str(level), 0) for level in range(5)},
        "previous_blocking_count": 10,
        "final_blocking_count_before_quarantine": len(blocking_train) + len(blocking_dev),
        "final_blocking_count_after_quarantine": len(post_contamination["blocking_findings"]),
        "quarantine_case_ids": sorted(quarantine_ids),
        "overlaps": original_overlaps,
        "post_quarantine_overlaps": overlaps,
        "blocking_pairs": [row for row in original_overlaps if row["blocking"]],
        "post_quarantine_contamination": post_contamination,
        "scenario_overlap_audit": overlap_audit,
        "split_counts": {name: len(rows) for name, rows in next_splits.items()},
        "notes": "The 27 legacy train↔Source Gold reconstruction source cases are preserved case-by-case; additional dev boundary pairs are audited separately. Source Gold text and labels were not rewritten.",
    }
    _write_json(METADATA / "vitrafficlaw_contamination_audit.json", audit)
    split_manifest = _split_manifest(next_splits, quarantined=quarantine_ids)
    _write_json(SPLITS / "split_manifest.json", split_manifest)

    sampling_report_path = METADATA / "vitrafficlaw_human_review_sampling_report.json"
    sampling_report = json.loads(sampling_report_path.read_text(encoding="utf-8"))
    reconciled_manifest = json.loads((HUMAN_REVIEW / "review_sample_manifest.json").read_text(encoding="utf-8"))
    sampling_report["manifest"] = reconciled_manifest
    sampling_report["source_gold_contamination"] = post_contamination
    sampling_report["contamination_audit"] = audit
    sampling_report["split_reconciliation"] = split_manifest
    _write_json(sampling_report_path, sampling_report)
    review_manifest_path = METADATA / "vitrafficlaw_human_review_manifest.json"
    review_manifest = json.loads(review_manifest_path.read_text(encoding="utf-8"))
    review_manifest.update(reconciled_manifest)
    review_manifest.update({
        "split_reconciliation": {name: len(rows) for name, rows in next_splits.items()},
        "quarantine_case_count_selected": sum(row.get("quarantine", False) for row in read_jsonl(HUMAN_REVIEW / "review_sample.jsonl")),
        "canonical_violation_family_count": 15,
        "canonical_violation_families_represented": 15,
        "diagnostic_category_count": len(review_manifest.get("diagnostic_distribution", {})),
        "source_gold_contamination_status": post_contamination["status"],
        "ready_for_human_review_execution": post_contamination["status"] == "PASS" and overlap_audit["status"] == "PASS",
        "human_review_completed": False,
        "final_benchmark_frozen": False,
    })
    _write_json(review_manifest_path, review_manifest)
    print(json.dumps({
        "status": audit["status"],
        "legacy_train_source_overlaps": audit["total_reconstruction_overlaps_audited"],
        "all_pairs": len(overlaps),
        "quarantined": len(quarantine_ids),
        "split_counts": split_manifest["counts"],
        "post_contamination": post_contamination["status"],
    }, ensure_ascii=False))
    return 0 if audit["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())

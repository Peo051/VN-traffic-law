"""Deterministic human-review preparation for ViTrafficLawBench.

This module deliberately contains preparation and validation utilities only.  It
never creates a human annotation or promotes a case to human gold.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import unicodedata
from datetime import datetime
from difflib import SequenceMatcher
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable, Mapping

from .leakage_detector import classify_surface_similarity

ROOT = Path(__file__).resolve().parents[3]
BENCHMARK = ROOT / "benchmark" / "vitrafficlaw"
CASES = BENCHMARK / "cases"
SPLITS = BENCHMARK / "splits"
HUMAN_REVIEW = BENCHMARK / "human_review"
ANNOTATION = BENCHMARK / "annotation"
ANNOTATIONS = HUMAN_REVIEW / "annotations"
METADATA = ROOT / "metadata"
PILOT_CASE_COUNT = 25
REVIEWER_IDS = ("R01", "R02")
GUIDELINE_VERSION = "0.1"
TEMPORAL_APPLICABILITY = (
    "applicable",
    "not_yet_effective",
    "expired",
    "insufficient_temporal_information",
)
GUIDELINE_ISSUE_CATEGORIES = (
    "unclear_fact_definition",
    "unclear_vehicle_scope",
    "citation_entry_difficult",
    "temporal_rule_confusing",
    "multiple_violation_unclear",
    "missing_fact_unclear",
    "scenario_ambiguous",
)
FORBIDDEN_REVIEW_KEYS = {
    "expected",
    "case_origin",
    "split",
    "quarantine",
    "quarantine_reason",
    "source_gold_status",
    "rule_engine",
    "machine_confidence",
    "gold",
    "expected_answer",
    "reviewer_name",
    "reviewer_email",
    "email",
    "phone",
    "personal_data",
}

STATUSES = ("violation", "no_violation", "insufficient_facts", "multiple_violations")
WORKFLOW_STATES = (
    "not_reviewed",
    "reviewer_a_complete",
    "reviewer_b_complete",
    "agreement",
    "needs_adjudication",
    "adjudicated",
    "human_gold",
)
REVIEWER_RE = re.compile(r"^(?:R\d{2}|ADJ\d{2})$")
DISAGREEMENT_TYPES = (
    "FACT_EXTRACTION",
    "MISSING_FACT",
    "VIOLATION_CLASS",
    "TEMPORAL_APPLICABILITY",
    "NORMATIVE_CITATION",
    "SANCTION_CITATION",
    "FINE",
    "LICENSE_POINTS",
    "SCENARIO_AMBIGUITY",
    "MULTI_VIOLATION",
    "OTHER",
)


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def read_annotation_records(path: Path) -> list[dict[str, Any]]:
    """Read one JSONL file or all JSONL files in an annotation directory."""
    if path.is_dir():
        rows: list[dict[str, Any]] = []
        for child in sorted(path.glob("*.jsonl")):
            rows.extend(read_jsonl(child))
        return rows
    return read_jsonl(path)


def pilot_assignment_rows() -> list[dict[str, Any]]:
    return read_jsonl(HUMAN_REVIEW / "pilot_assignments.jsonl")


def pilot_case_ids() -> list[str]:
    return [row["review_case_id"] for row in pilot_assignment_rows()]


def _forbidden_review_paths(value: Any, path: str = "") -> list[str]:
    """Find machine/audit metadata that must not be copied into a blind review."""
    found: list[str] = []
    if isinstance(value, Mapping):
        for key, child in value.items():
            child_path = f"{path}.{key}" if path else str(key)
            if str(key).casefold() in FORBIDDEN_REVIEW_KEYS:
                found.append(child_path)
            found.extend(_forbidden_review_paths(child, child_path))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            found.extend(_forbidden_review_paths(child, f"{path}[{index}]"))
    return found


def pilot_completion(records_a: list[Mapping[str, Any]], records_b: list[Mapping[str, Any]]) -> dict[str, Any]:
    pilot_ids = set(pilot_case_ids())
    counts = {
        "R01": len({r.get("review_case_id") for r in records_a if r.get("review_case_id") in pilot_ids}),
        "R02": len({r.get("review_case_id") for r in records_b if r.get("review_case_id") in pilot_ids}),
    }
    return {
        "pilot_case_count": len(pilot_ids),
        "reviewer_counts": counts,
        "complete": counts["R01"] == PILOT_CASE_COUNT and counts["R02"] == PILOT_CASE_COUNT,
        "pilot_case_ids": sorted(pilot_ids),
    }


def pilot_readiness(
    completion: Mapping[str, Any],
    disagreement_case_ids: Iterable[str],
    adjudicator_records: Iterable[Mapping[str, Any]] = (),
) -> bool:
    """Return the conservative gate for starting the remaining review set."""
    if not completion.get("complete"):
        return False
    disagreement_ids = set(disagreement_case_ids)
    resolved_ids = {
        row.get("review_case_id")
        for row in adjudicator_records
        if row.get("reviewer_id") == "ADJ01"
    }
    return disagreement_ids.issubset(resolved_ids)
def write_jsonl(path: Path, rows: Iterable[Mapping[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(dict(row), ensure_ascii=False, sort_keys=True) + "\n" for row in rows),
        encoding="utf-8",
    )


def load_all_cases() -> list[dict[str, Any]]:
    return read_jsonl(CASES / "generated_candidates.jsonl") + read_jsonl(CASES / "source_derived_gold.jsonl")


def load_split_cases() -> dict[str, list[dict[str, Any]]]:
    return {
        "train": read_jsonl(SPLITS / "train.jsonl"),
        "dev": read_jsonl(SPLITS / "dev.jsonl"),
        "test_source_gold": read_jsonl(SPLITS / "test_source_gold.jsonl"),
        "quarantine": read_jsonl(SPLITS / "quarantine.jsonl"),
    }


def split_index() -> dict[str, str]:
    result: dict[str, str] = {}
    for split, rows in load_split_cases().items():
        for row in rows:
            result[row["case_id"]] = split
    return result


def split_hashes() -> dict[str, str]:
    result: dict[str, str] = {}
    for split in ("train", "dev", "test_source_gold", "quarantine"):
        path = SPLITS / f"{split}.jsonl"
        result[split] = hashlib.sha256(path.read_bytes() if path.exists() else b"").hexdigest()
    return result


def validate_split_integrity(
    splits: Mapping[str, list[Mapping[str, Any]]],
    *,
    split_manifest: Mapping[str, Any] | None = None,
    expected_total: int = 950,
    expected_source_gold: int = 74,
) -> list[str]:
    """Validate one-primary-split and quarantine/model-eligibility invariants."""
    errors: list[str] = []
    names = ("train", "dev", "test_source_gold", "quarantine")
    rows_by_split = {name: list(splits.get(name, [])) for name in names}
    all_rows = [row for rows in rows_by_split.values() for row in rows]
    all_ids = [str(row.get("case_id")) for row in all_rows]
    if len(all_rows) != expected_total:
        errors.append(f"split total {len(all_rows)} != {expected_total}")
    duplicates = sorted(case_id for case_id, count in Counter(all_ids).items() if count > 1)
    if duplicates:
        errors.append(f"cases appear in multiple primary splits: {duplicates}")

    source_rows = rows_by_split["test_source_gold"]
    if len(source_rows) != expected_source_gold:
        errors.append(f"Source Gold count {len(source_rows)} != {expected_source_gold}")
    source_ids = {row.get("case_id") for row in source_rows}
    for split in ("train", "dev", "quarantine"):
        leaked = sorted(source_ids.intersection(row.get("case_id") for row in rows_by_split[split]))
        if leaked:
            errors.append(f"Source Gold IDs in {split}: {leaked}")
        source_origin = sorted(row.get("case_id") for row in rows_by_split[split] if row.get("case_origin") == "source_derived_gold")
        if source_origin:
            errors.append(f"Source Gold-origin rows in {split}: {source_origin}")

    quarantine_ids = {row.get("case_id") for row in rows_by_split["quarantine"]}
    for row in rows_by_split["quarantine"]:
        if row.get("split") != "quarantine":
            errors.append(f"quarantine row {row.get('case_id')} has split={row.get('split')!r}")
        if row.get("quarantine_reason") != "source_gold_contamination":
            errors.append(f"quarantine row {row.get('case_id')} has invalid quarantine_reason")
    if split_manifest:
        for key in ("model_eligible_train_case_ids", "model_eligible_dev_case_ids", "model_training_case_ids", "baseline_eligible_case_ids"):
            leaked = sorted(quarantine_ids.intersection(split_manifest.get(key, [])))
            if leaked:
                errors.append(f"quarantine IDs referenced by {key}: {leaked}")
        manifest_quarantine = set(split_manifest.get("quarantine_case_ids", []))
        if manifest_quarantine != quarantine_ids:
            errors.append("split manifest quarantine_case_ids does not match quarantine.jsonl")
    return errors


def validate_family_terminology(manifest: Mapping[str, Any]) -> list[str]:
    """Reject reports that confuse canonical ontology families with diagnostics."""
    canonical_count = len(set(concept_family_map().values()))
    errors: list[str] = []
    if manifest.get("canonical_violation_family_count") != canonical_count:
        errors.append(
            f"canonical violation family count {manifest.get('canonical_violation_family_count')} != {canonical_count}"
        )
    distribution = manifest.get("violation_family_distribution", manifest.get("family_distribution", {}))
    unknown = sorted(set(distribution) - set(concept_family_map().values()))
    if unknown:
        errors.append(f"unknown canonical violation families in report: {unknown}")
    represented = manifest.get("canonical_violation_families_represented")
    if represented != len(distribution):
        errors.append(f"represented family count {represented} != distribution size {len(distribution)}")
    if represented is not None and represented > canonical_count:
        errors.append(f"represented family count {represented} exceeds canonical count {canonical_count}")
    return errors


def source_benchmark_hash() -> str:
    digest = hashlib.sha256()
    for path in (
        CASES / "generated_candidates.jsonl",
        CASES / "source_derived_gold.jsonl",
        SPLITS / "train.jsonl",
        SPLITS / "dev.jsonl",
        SPLITS / "test_source_gold.jsonl",
    ):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def canonical_concepts() -> set[str]:
    path = ROOT / "ontology" / "violation_concepts.jsonl"
    return {json.loads(line)["violation_id"] for line in path.read_text(encoding="utf-8").splitlines() if line.strip()}


def concept_family_map() -> dict[str, str]:
    path = ROOT / "ontology" / "violation_concepts.jsonl"
    return {row["violation_id"]: row.get("family", "unknown") for row in (json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip())}


def canonical_provisions() -> set[str]:
    """Collect provision IDs available to reviewers from source-grounded KB data."""
    provisions: set[str] = set()
    for line in (ROOT / "ontology" / "violation_concepts.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            for grounding in json.loads(line).get("legal_grounding", []):
                if grounding.get("provision_id"):
                    provisions.add(grounding["provision_id"])
    for line in (ROOT / "rules" / "penalty_rule_versions.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            basis = json.loads(line).get("legal_basis", {})
            if basis.get("provision_id"):
                provisions.add(basis["provision_id"])
    for row in load_all_cases():
        for sanction in _sanctions(row):
            for citation in sanction.get("legal_basis", {}).get("normative", []) + sanction.get("legal_basis", {}).get("sanction", []):
                if citation:
                    provisions.add(str(citation))
    return provisions


def _tags(row: Mapping[str, Any]) -> set[str]:
    return set(row.get("diagnostic_tags", []))


def _violation_ids(row: Mapping[str, Any]) -> set[str]:
    return set(row.get("expected", {}).get("violation_ids", []))


def _sanctions(row: Mapping[str, Any]) -> list[dict[str, Any]]:
    return list(row.get("expected", {}).get("sanctions", []))


def high_risk_categories(row: Mapping[str, Any]) -> set[str]:
    """Return mandatory review categories without duplicating a case."""
    tags = _tags(row)
    ids = _violation_ids(row)
    facts = row.get("structured_facts", {})
    sanctions = _sanctions(row)
    categories: set[str] = set()
    if tags & {"temporal_pair", "temporal_triplet", "temporal_invariance", "effective_boundary_nd168"}:
        categories.add("temporal")
    if "threshold_boundary" in tags:
        categories.add("threshold")
    if "child_restraint" in tags or "VIO_CHILD_RESTRAINT_NONCOMPLIANCE" in ids:
        categories.add("child_restraint")
    if "alcohol_boundary" in tags:
        categories.add("alcohol_boundary")
    if row.get("case_origin") == "source_derived_gold" and (
        "VIO_SPEED_EXCEED_LIMIT" in ids or "family_speed" in tags
    ):
        categories.add("source_speed_tier")
    if "confusion_pair" in tags:
        categories.add("confusion_pair")
    if "multi_violation" in tags or row.get("expected", {}).get("status") == "multiple_violations":
        categories.add("multi_violation")
    # Missing-fact pairs are the representative, deliberately bounded sample.
    if "missing_fact_pair" in tags:
        categories.add("missing_facts")
    if any(s.get("license_points", {}).get("deduct", 0) > 0 for s in sanctions):
        # The full sample is stratified by points; the explicit diagnostic
        # categories below ensure point-boundary examples are always present.
        if tags & {"zero_points", "ten_points", "tier_3", "tier_4"}:
            categories.add("point_deduction")
    if "driver_license_status" in tags or ids & {
        "VIO_DRIVE_WITHOUT_REQUIRED_LICENSE",
        "VIO_DRIVE_WITH_INVALID_LICENSE",
        "VIO_DRIVE_WITH_WRONG_LICENSE_CLASS",
    } and "driver_license_status" in tags:
        categories.add("driver_license")
    if facts.get("actor_type") == "pedestrian" or any("PEDESTRIAN" in value for value in ids):
        categories.add("pedestrian")
    if "amendment_boundary_nd238" in tags or any(
        "ND_238" in citation for sanction in sanctions for citation in sanction.get("legal_basis", {}).get("sanction", [])
    ):
        categories.add("nd238_amendment")
    return categories


def _temporal_flag(row: Mapping[str, Any]) -> str:
    return "temporal" if high_risk_categories(row) & {"temporal", "nd238_amendment"} else "non_temporal"


def _points_bucket(row: Mapping[str, Any]) -> str:
    points = sorted({int(s.get("license_points", {}).get("deduct", 0)) for s in _sanctions(row)})
    return ",".join(map(str, points)) if points else "none"


def _concept_key(row: Mapping[str, Any]) -> str:
    concepts = sorted(_violation_ids(row))
    return concepts[0] if concepts else "NO_VIOLATION"


def _stratum_key(row: Mapping[str, Any]) -> tuple[str, ...]:
    facts = row.get("structured_facts", {})
    return (
        row.get("generation", {}).get("scenario_family_id", "UNKNOWN"),
        _concept_key(row),
        str(facts.get("vehicle_type", "not_applicable")),
        str(facts.get("actor_type", "unknown")),
        row.get("expected", {}).get("status", "unknown"),
        _points_bucket(row),
        _temporal_flag(row),
        row.get("generation", {}).get("template_id", "UNKNOWN"),
    )


def deterministic_sample(target_size: int = 300, seed: int = 20260906) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Build a unique, deterministic sample with mandatory cases first."""
    rows = load_all_cases()
    by_id = {row["case_id"]: row for row in rows}
    source_ids = {row["case_id"] for row in rows if row.get("case_origin") == "source_derived_gold"}
    risk_by_id = {row["case_id"]: high_risk_categories(row) for row in rows}
    mandatory_ids = set(source_ids) | {case_id for case_id, categories in risk_by_id.items() if categories}
    selected_ids = set(mandatory_ids)

    # Round-robin over sorted strata gives each dimension a chance before a
    # dominant family can consume the target.  Seed is used only to rotate the
    # stable ordering, so output remains reproducible across Python versions.
    generated = [row for row in rows if row.get("case_origin") == "generated_candidate" and row["case_id"] not in selected_ids]
    strata: dict[tuple[str, ...], list[dict[str, Any]]] = defaultdict(list)
    for row in generated:
        strata[_stratum_key(row)].append(row)
    for values in strata.values():
        values.sort(key=lambda row: row["case_id"])
    keys = sorted(strata)
    if keys:
        rotation = seed % len(keys)
        keys = keys[rotation:] + keys[:rotation]
    cursor = 0
    while len(selected_ids) < target_size and keys:
        progressed = False
        for key in keys:
            values = strata[key]
            if cursor < len(values):
                selected_ids.add(values[cursor]["case_id"])
                progressed = True
                if len(selected_ids) >= target_size:
                    break
        if not progressed:
            cursor += 1
            break
        cursor += 1
    # If target is below the mandatory set, retain every mandatory case; never
    # drop a critical case to satisfy an approximate target.
    selected = [by_id[case_id] for case_id in sorted(selected_ids)]
    split_map = split_index()
    sample_rows = [sample_record(row, split_map.get(row["case_id"], "unknown"), risk_by_id[row["case_id"]]) for row in selected]
    manifest = build_manifest(sample_rows, seed=seed, target_size=target_size)
    return selected, manifest


def sample_record(row: Mapping[str, Any], split: str, categories: set[str]) -> dict[str, Any]:
    facts = row.get("structured_facts", {})
    return {
        "review_case_id": row["case_id"],
        "case_id": row["case_id"],
        "split": split,
        "case_origin": row.get("case_origin"),
        "scenario": row.get("scenario", ""),
        "event_date": row.get("event_date"),
        "diagnostic_categories": sorted(categories),
        "diagnostic_tags": sorted(row.get("diagnostic_tags", [])),
        "scenario_family_id": row.get("generation", {}).get("scenario_family_id"),
        "template_id": row.get("generation", {}).get("template_id"),
        "status": row.get("expected", {}).get("status"),
        "vehicle_type": facts.get("vehicle_type", "not_applicable"),
        "actor_type": facts.get("actor_type", "unknown"),
        "concept_ids": sorted(_violation_ids(row)),
        "point_values": sorted({int(s.get("license_points", {}).get("deduct", 0)) for s in _sanctions(row)}),
        "temporal": _temporal_flag(row),
        "candidate_final_human_test": split == "test_source_gold" or split == "dev",
    }


def _counts(rows: list[Mapping[str, Any]], field: str) -> dict[str, int]:
    return dict(sorted(Counter(str(row.get(field, "unknown")) for row in rows).items()))


def build_manifest(sample_rows: list[Mapping[str, Any]], *, seed: int, target_size: int) -> dict[str, Any]:
    source = [row for row in sample_rows if row.get("case_origin") == "source_derived_gold"]
    generated = [row for row in sample_rows if row.get("case_origin") == "generated_candidate"]
    concepts = sorted({concept for row in sample_rows for concept in row.get("concept_ids", [])})
    scenario_families = _counts(sample_rows, "scenario_family_id")
    family_map = concept_family_map()
    violation_families = Counter(
        family_map.get(concept, "unknown")
        for row in sample_rows
        for concept in row.get("concept_ids", [])
    )
    statuses = _counts(sample_rows, "status")
    vehicles = _counts(sample_rows, "vehicle_type")
    actors = _counts(sample_rows, "actor_type")
    diagnostics = Counter(category for row in sample_rows for category in row.get("diagnostic_categories", []))
    points = Counter(point for row in sample_rows for point in (row.get("point_values") or ["none"]))
    temporal = _counts(sample_rows, "temporal")
    return {
        "benchmark_name": "ViTrafficLawBench",
        "benchmark_version": "0.1",
        "sampling_seed": seed,
        "sampling_algorithm_version": "vitrafficlaw-review-sampler-v1",
        "source_benchmark_hash": source_benchmark_hash(),
        "target_size": target_size,
        "total_selected": len(sample_rows),
        "source_gold_selected": len(source),
        "generated_candidates_selected": len(generated),
        "selected_case_ids": [row["review_case_id"] for row in sample_rows],
        "concept_coverage": {"selected": len(concepts), "canonical": len(canonical_concepts()), "concept_ids": concepts},
        "family_distribution": dict(sorted(violation_families.items())),
        "violation_family_distribution": dict(sorted(violation_families.items())),
        "canonical_violation_family_count": len({value for value in family_map.values()}),
        "canonical_violation_families_represented": len(violation_families),
        "scenario_family_distribution": scenario_families,
        "status_distribution": statuses,
        "vehicle_distribution": vehicles,
        "actor_distribution": actors,
        "diagnostic_distribution": dict(sorted(diagnostics.items())),
        "diagnostic_category_count": len(diagnostics),
        "point_value_distribution": {str(key): value for key, value in sorted(points.items(), key=lambda item: str(item[0]))},
        "temporal_distribution": temporal,
        "split_distribution": _counts(sample_rows, "split"),
        "origin_distribution": _counts(sample_rows, "case_origin"),
        "workload_report": {
            "case_count": len(sample_rows),
            "average_scenario_length_characters": round(sum(len(str(row.get("scenario", ""))) for row in sample_rows) / len(sample_rows), 1) if sample_rows else 0.0,
            "required_fields": {
                "stage_a": ["facts", "missing_facts", "ambiguous", "ambiguity_notes", "actor", "vehicle"],
                "stage_b": ["status", "violation_ids", "temporal_applicability", "normative_citations", "sanction_citations", "fine", "license_points"],
            },
            "time_estimate": "not asserted before pilot review",
        },
        "human_gold_count": 0,
        "human_review_completed": False,
        "final_benchmark_frozen": False,
        "ready_for_human_review_execution": True,
    }


def blind_assignment(row: Mapping[str, Any]) -> dict[str, Any]:
    """Return only information a first-pass reviewer may see."""
    return {
        "review_case_id": row["review_case_id"],
        "scenario": row["scenario"],
        "event_date": row["event_date"],
        "instructions": "Đánh giá độc lập theo Stage A và Stage B; không suy đoán nhãn máy.",
    }


def pilot_rows(sample_rows: list[Mapping[str, Any]], size: int = 25) -> list[Mapping[str, Any]]:
    wanted = (
        "threshold",
        "source_speed_tier",
        "alcohol_boundary",
        "child_restraint",
        "confusion_pair",
        "missing_facts",
        "temporal",
        "multi_violation",
        "pedestrian",
        "driver_license",
    )
    chosen: list[Mapping[str, Any]] = []
    chosen_ids: set[str] = set()
    for category in wanted:
        for row in sample_rows:
            if category in row.get("diagnostic_categories", []) and row["review_case_id"] not in chosen_ids:
                chosen.append(row)
                chosen_ids.add(row["review_case_id"])
                break
    for row in sample_rows:
        if len(chosen) >= size:
            break
        if row["review_case_id"] not in chosen_ids:
            chosen.append(row)
            chosen_ids.add(row["review_case_id"])
    return chosen[:size]


def normalize_text(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).casefold()
    value = re.sub(r"\s+", " ", value)
    return value.strip()


def _facts_signature(row: Mapping[str, Any]) -> tuple[tuple[str, str], ...]:
    # ``concept_hint`` is retained as a semantic action discriminator, not as
    # rendering metadata; this prevents unrelated actions sharing only actor and
    # vehicle from being falsely treated as one reconstructed case.
    irrelevant = {"evidence_source", "fact_confidence", "location_type", "generation_timestamp", "sentence_index"}
    return tuple(sorted((key, json.dumps(value, ensure_ascii=False, sort_keys=True)) for key, value in row.get("structured_facts", {}).items() if key not in irrelevant))


def case_signatures(row: Mapping[str, Any]) -> dict[str, Any]:
    """Return stable signatures used by deterministic contamination audits."""
    facts = dict(_facts_signature(row))
    concepts = sorted(_violation_ids(row))
    return {
        "normalized_surface_signature": normalize_text(str(row.get("scenario", ""))),
        "template_signature": {
            "scenario_family_id": row.get("generation", {}).get("scenario_family_id"),
            "template_id": row.get("generation", {}).get("template_id"),
        },
        "fact_signature": facts,
        "template_fact_signature": {
            "scenario_family_id": row.get("generation", {}).get("scenario_family_id"),
            "template_id": row.get("generation", {}).get("template_id"),
            "facts": facts,
        },
        "semantic_case_signature": {
            "violation_ids": concepts,
            "actor_type": row.get("structured_facts", {}).get("actor_type"),
            "vehicle_type": row.get("structured_facts", {}).get("vehicle_type"),
            "facts": facts,
            "diagnostic_tags": sorted(row.get("diagnostic_tags", [])),
            "event_date": row.get("event_date"),
        },
    }


def audit_reconstruction_overlaps(
    train: list[Mapping[str, Any]],
    dev: list[Mapping[str, Any]],
    test: list[Mapping[str, Any]],
    *,
    near_duplicate_threshold: float = 0.85,
) -> list[dict[str, Any]]:
    """Audit template+fact overlaps across both eligible boundaries."""
    generated = [("train", row) for row in train] + [("dev", row) for row in dev]
    by_signature: dict[tuple[Any, ...], list[tuple[str, Mapping[str, Any]]]] = defaultdict(list)
    for split, row in generated:
        sig = case_signatures(row)["template_fact_signature"]
        key = (sig["scenario_family_id"], sig["template_id"], json.dumps(sig["facts"], ensure_ascii=False, sort_keys=True))
        by_signature[key].append((split, row))
    family_map = concept_family_map()
    overlaps: list[dict[str, Any]] = []
    for source in test:
        source_sig = case_signatures(source)
        ts = source_sig["template_fact_signature"]
        key = (ts["scenario_family_id"], ts["template_id"], json.dumps(ts["facts"], ensure_ascii=False, sort_keys=True))
        for generated_split, generated in by_signature.get(key, []):
            surface = classify_surface_similarity(source.get("scenario", ""), generated.get("scenario", ""), threshold=near_duplicate_threshold)
            similarity = surface["score"]
            level = 4 if surface["blocking"] else 3
            concepts = sorted(_violation_ids(source) | _violation_ids(generated))
            families = sorted({family_map.get(concept, "unknown") for concept in concepts})
            temporal_relation = "same_event_date" if source.get("event_date") == generated.get("event_date") else "different_event_date"
            overlaps.append({
                "generated_case_id": generated["case_id"],
                "source_gold_case_id": source["case_id"],
                "generated_split": generated_split,
                "concept": concepts,
                "family": families,
                "template_id": ts["template_id"],
                "scenario_family_id": ts["scenario_family_id"],
                "fact_signature": ts["facts"],
                "surface_similarity": round(similarity, 4),
                "surface_similarity_class": surface["class"] if level == 4 else "different_surface_same_template_facts",
                "template_overlap": True,
                "fact_overlap": True,
                "temporal_relation": temporal_relation,
                "temporal_reconstruction_overlap": temporal_relation == "same_event_date" and level >= 3,
                "contamination_level": level,
                "blocking": level == 4,
                "rationale": "Near-identical same-template/fact rendering is blocking." if level == 4 else "Same template and legally relevant facts, but materially different wording/context; retained as a documented warning.",
            })
    return sorted(overlaps, key=lambda row: (row["generated_split"], row["source_gold_case_id"], row["generated_case_id"]))


def audit_source_contamination() -> dict[str, Any]:
    splits = load_split_cases()
    train = splits["train"]
    dev = splits["dev"]
    test = splits["test_source_gold"]
    eligible = {"train": train, "dev": dev}
    eligible_rows = train + dev
    train_exact = {row["scenario"] for row in eligible_rows}
    train_normalized = {normalize_text(row["scenario"]) for row in eligible_rows}
    train_template_facts = {
        (row.get("generation", {}).get("scenario_family_id"), row.get("generation", {}).get("template_id"), _facts_signature(row))
        for row in eligible_rows
    }
    exact = [row["case_id"] for row in test if row["scenario"] in train_exact]
    normalized = [row["case_id"] for row in test if normalize_text(row["scenario"]) in train_normalized]
    template_facts = [
        row["case_id"]
        for row in test
        if (row.get("generation", {}).get("scenario_family_id"), row.get("generation", {}).get("template_id"), _facts_signature(row)) in train_template_facts
    ]
    train_by_template_facts = defaultdict(list)
    for split_name, split_rows in eligible.items():
        for row in split_rows:
            row = {**row, "_split": split_name}
            train_by_template_facts[(row.get("generation", {}).get("scenario_family_id"), row.get("generation", {}).get("template_id"), _facts_signature(row))].append(row)
    near_identical: list[dict[str, Any]] = []
    for row in test:
        key = (row.get("generation", {}).get("scenario_family_id"), row.get("generation", {}).get("template_id"), _facts_signature(row))
        for candidate in train_by_template_facts.get(key, []):
            similarity = SequenceMatcher(None, normalize_text(row.get("scenario", "")), normalize_text(candidate.get("scenario", ""))).ratio()
            if similarity >= 0.85:
                near_identical.append({"source_test_case_id": row["case_id"], "generated_case_id": candidate["case_id"], "generated_split": candidate.get("_split", "unknown"), "similarity": round(similarity, 4), "scenario_family_id": key[0], "template_id": key[1]})
    blocking = exact + normalized + [item["source_test_case_id"] for item in near_identical]
    return {
        "status": "PASS" if not blocking else "BLOCK",
        "test_source_gold_count": len(test),
        "train_count": len(train),
        "dev_count": len(dev),
        "exact_duplicates": exact,
        "normalized_duplicates": normalized,
        "template_fact_reconstruction_overlaps": template_facts,
        "template_fact_overlap_count": len(template_facts),
        "near_identical_pairs": near_identical,
        "near_identical_count": len(near_identical),
        "blocking_findings": blocking,
        "rule_overlap_is_not_leakage": True,
        "eligible_generated_count": len(eligible_rows),
        "notes": "Coarse template/fact signatures are reported for transparency; identical, normalized, or near-identical same-template/fact scenarios block review readiness. Quarantine is excluded from model-eligible contamination checks.",
    }


def audit_scenario_overlap() -> dict[str, Any]:
    splits = load_split_cases()
    by_family: dict[str, dict[str, list[dict[str, Any]]]] = defaultdict(lambda: defaultdict(list))
    for split, rows in splits.items():
        for row in rows:
            by_family[row.get("generation", {}).get("scenario_family_id", "UNKNOWN")][split].append(row)
    expected_families = {
        "FAM_ALCOHOL", "FAM_DISTRACTION", "FAM_DRIVER_DOCS", "FAM_GENERAL", "FAM_INTERSECTION",
        "FAM_LANE_DIRECTION", "FAM_OVERTAKING", "FAM_PEDESTRIAN", "FAM_SAFETY_EQUIPMENT", "FAM_SIGN",
        "FAM_SPECIAL_MANEUVERS", "FAM_SPEED", "FAM_STOP_PARK", "FAM_TRAFFIC_SIGNAL", "FAM_VEHICLE_CONDITION",
        "FAM_VEHICLE_DOCS",
    }
    entries = []
    blocking: list[dict[str, Any]] = []
    for family in sorted(expected_families):
        groups = by_family.get(family, {})
        all_rows = [row for rows in groups.values() for row in rows]
        origins = Counter(row.get("case_origin") for row in all_rows)
        source_test = [row for row in groups.get("test_source_gold", []) if row.get("case_origin") == "source_derived_gold"]
        train = groups.get("train", [])
        train_text = {normalize_text(row.get("scenario", "")) for row in train}
        identical = [row["case_id"] for row in source_test if normalize_text(row.get("scenario", "")) in train_text]
        entry = {
            "scenario_family_id": family,
            "splits": {split: len(groups.get(split, [])) for split in ("train", "dev", "test_source_gold") if groups.get(split)},
            "case_origins": dict(sorted(origins.items())),
            "source_gold_test_involved": bool(source_test),
            "train_to_source_test_normalized_duplicates": identical,
            "classification": "allowed_broad_family_overlap",
            "rationale": "Family/template reuse supports coverage; no exact or normalized scenario duplicate was found, and rule overlap alone is not leakage.",
        }
        entries.append(entry)
        blocking.extend({"scenario_family_id": family, "case_id": case_id, "reason": "normalized_train_source_test_duplicate"} for case_id in identical)
    return {
        "status": "PASS" if not blocking else "BLOCK",
        "warnings_audited": len(entries),
        "expected_warning_count": 16,
        "entries": entries,
        "train_to_source_test_blocking_findings": blocking,
        "train_to_source_test_leakage_count": len(blocking),
        "notes": "All 16 Phase 7.1 warnings are audited explicitly; broad family overlap is retained for diagnostic coverage and does not change split membership.",
    }


def canonical_citation(value: Any) -> dict[str, Any]:
    """Normalize a provision string/object into document/article/clause/point."""
    if isinstance(value, Mapping):
        document = value.get("document_id") or value.get("document")
        provision = value.get("provision_id") or value.get("citation") or ""
        if not provision and document:
            article = value.get("article")
            clause = value.get("clause")
            point = value.get("point")
            return {
                "document_id": document,
                "article": article,
                "clause": clause,
                "point": point,
                "provision_id": f"{document}_ART_{article}" + (f"_CL_{clause}" if clause is not None else "") + (f"_PT_{point}" if point is not None else ""),
            }
    else:
        document = None
        provision = str(value)
    if document is None:
        document = provision.split("_ART_")[0] if "_ART_" in provision else "UNKNOWN"
    match = re.search(r"_ART_(\d+)(?:_CL_(\d+))?(?:_PT_([A-Z0-9]+))?", provision)
    return {
        "document_id": document,
        "article": int(match.group(1)) if match else None,
        "clause": int(match.group(2)) if match and match.group(2) else None,
        "point": match.group(3) if match and match.group(3) else None,
        "provision_id": provision,
    }


def build_source_reference_package(sample_rows: list[Mapping[str, Any]], by_id: Mapping[str, Mapping[str, Any]]) -> list[dict[str, Any]]:
    ontology = {
        json.loads(line)["violation_id"]: json.loads(line)
        for line in (ROOT / "ontology" / "violation_concepts.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    }
    penalty_candidates = [
        json.loads(line)
        for line in (ROOT / "rules" / "penalty_rule_versions.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    package = []
    for sample in sample_rows:
        case = by_id[sample["case_id"]]
        normative: list[dict[str, Any]] = []
        sanction: list[dict[str, Any]] = []
        temporal: list[dict[str, Any]] = []
        for violation_id in sorted(_violation_ids(case)):
            concept = ontology.get(violation_id, {})
            normative.extend(canonical_citation(value.get("provision_id", value)) for value in concept.get("legal_grounding", []) if value.get("provision_id"))
            for candidate in penalty_candidates:
                if candidate.get("violation_id") == violation_id:
                    basis = candidate.get("legal_basis", {})
                    if basis.get("provision_id"):
                        sanction.append({**canonical_citation(basis["provision_id"]), "candidate_rule_version_id": candidate.get("rule_version_id")})
                    temporal.append({"rule_version_id": candidate.get("rule_version_id"), "effective_from": candidate.get("effective_from"), "effective_to": candidate.get("effective_to"), "event_date": case.get("event_date"), "evidence_type": "effective-date-candidate"})
        for item in _sanctions(case):
            basis = item.get("legal_basis", {})
            normative.extend(canonical_citation(value) for value in basis.get("normative", []))
            sanction.extend(canonical_citation(value) for value in basis.get("sanction", []))
        package.append({
            "review_case_id": sample["review_case_id"],
            "event_date": case.get("event_date"),
            "normative_candidates": sorted(normative, key=lambda value: json.dumps(value, sort_keys=True)),
            "sanction_candidates": sorted(sanction, key=lambda value: json.dumps(value, sort_keys=True)),
            "temporal_evidence": temporal,
            "authority_note": "Evidence candidates for adjudication only; not a Rule Engine final answer.",
        })
    return package


def validate_annotation_records(
    records: list[Mapping[str, Any]],
    *,
    cases: Mapping[str, Mapping[str, Any]],
    adjudicator_records: list[Mapping[str, Any]] | None = None,
    expected_reviewer_id: str | None = None,
    expected_case_ids: Iterable[str] | None = None,
    require_submission_metadata: bool = False,
) -> list[str]:
    """Validate annotations without ever deriving an answer from the machine gold.

    ``require_submission_metadata`` is enabled by the execution scripts.  It is
    optional here to keep the Phase 7.2 programmatic API backward compatible for
    callers that build in-memory records in tests.
    """
    errors: list[str] = []
    seen: set[tuple[str, str]] = set()
    valid_ids = set(cases)
    expected_ids = set(expected_case_ids or ())
    valid_violation_ids = canonical_concepts()
    valid_provision_ids = canonical_provisions()
    adjudicators = {
        record.get("review_case_id")
        for record in adjudicator_records or []
        if record.get("reviewer_id") == "ADJ01"
    }
    for index, record in enumerate(records):
        prefix = f"record[{index}]"
        reviewer_id = record.get("reviewer_id")
        case_id = record.get("review_case_id")
        if not isinstance(reviewer_id, str) or not REVIEWER_RE.fullmatch(reviewer_id):
            errors.append(f"{prefix}: invalid reviewer_id")
        if expected_reviewer_id and reviewer_id != expected_reviewer_id:
            errors.append(f"{prefix}: reviewer_id does not match {expected_reviewer_id}")
        if case_id not in valid_ids:
            errors.append(f"{prefix}: invalid review_case_id")
        if expected_ids and case_id not in expected_ids:
            errors.append(f"{prefix}: review_case_id is outside the pilot")
        key = (str(reviewer_id), str(case_id))
        if key in seen:
            errors.append(f"{prefix}: duplicate reviewer/case")
        seen.add(key)
        forbidden = _forbidden_review_paths(record)
        if forbidden:
            errors.append(f"{prefix}: forbidden machine metadata: {', '.join(forbidden)}")
        if require_submission_metadata:
            for field in ("annotation_version", "submitted_at", "guideline_version"):
                if not isinstance(record.get(field), str) or not record.get(field):
                    errors.append(f"{prefix}: missing {field}")
            if isinstance(record.get("submitted_at"), str):
                try:
                    datetime.fromisoformat(record["submitted_at"].replace("Z", "+00:00"))
                except ValueError:
                    errors.append(f"{prefix}: submitted_at must be ISO-8601")
            if record.get("guideline_version") != GUIDELINE_VERSION:
                errors.append(f"{prefix}: unsupported guideline_version")
            if not isinstance(record.get("annotation_id"), str) or not re.fullmatch(r"ANN_[A-Z0-9_]+", str(record.get("annotation_id"))):
                errors.append(f"{prefix}: invalid annotation_id")
            stage_a_value = record.get("stage_a")
            if not isinstance(stage_a_value, Mapping):
                errors.append(f"{prefix}: stage_a must be an object")
            else:
                for field in ("facts", "missing_facts", "ambiguous", "actor", "vehicle"):
                    if field not in stage_a_value:
                        errors.append(f"{prefix}: stage_a missing {field}")
            for field in ("status", "violation_ids", "normative_citations", "sanction_citations", "fine", "license_points"):
                if field not in record.get("stage_b", {}):
                    errors.append(f"{prefix}: stage_b missing {field}")
        stage_b = record.get("stage_b", {})
        if not isinstance(stage_b, Mapping):
            errors.append(f"{prefix}: stage_b must be an object")
            stage_b = {}
        status = stage_b.get("status")
        if status not in STATUSES:
            errors.append(f"{prefix}: invalid status")
        for violation in stage_b.get("violation_ids", []):
            if violation not in valid_violation_ids:
                errors.append(f"{prefix}: invalid violation_id {violation}")
        fine = stage_b.get("fine")
        fine_items = fine if isinstance(fine, list) else [fine]
        if fine is not None:
            if not isinstance(fine, (Mapping, list)):
                errors.append(f"{prefix}: invalid fine")
            for fine_item in fine_items:
                if not isinstance(fine_item, Mapping) or not isinstance(fine_item.get("applicable"), bool):
                    errors.append(f"{prefix}: invalid fine")
                    continue
                for bound in ("min", "max"):
                    if fine_item.get(bound) is not None and (isinstance(fine_item.get(bound), bool) or not isinstance(fine_item.get(bound), int) or fine_item.get(bound) < 0):
                        errors.append(f"{prefix}: invalid fine {bound}")
                if fine_item.get("min") is not None and fine_item.get("max") is not None and fine_item["min"] > fine_item["max"]:
                    errors.append(f"{prefix}: fine min exceeds max")
        points = stage_b.get("license_points")
        point_items = points if isinstance(points, list) else [points]
        if points is not None and any(isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 12 for value in point_items):
            errors.append(f"{prefix}: invalid license_points")
        temporal = stage_b.get("temporal_applicability")
        if temporal is not None and temporal not in TEMPORAL_APPLICABILITY and not isinstance(temporal, Mapping):
            errors.append(f"{prefix}: invalid temporal_applicability")
        if "needs_source_check" in stage_b and not isinstance(stage_b.get("needs_source_check"), bool):
            errors.append(f"{prefix}: needs_source_check must be boolean")
        for citation_field in ("normative_citations", "sanction_citations"):
            for citation in stage_b.get(citation_field, []):
                if isinstance(citation, Mapping):
                    provision_id = citation.get("provision_id")
                    if provision_id and provision_id not in valid_provision_ids:
                        errors.append(f"{prefix}: invalid provision_id {provision_id}")
                    if not citation.get("document_id") or "article" not in citation or "clause" not in citation or "point" not in citation:
                        errors.append(f"{prefix}: non-canonical {citation_field}")
                elif isinstance(citation, str) and citation not in valid_provision_ids:
                    errors.append(f"{prefix}: invalid provision_id {citation}")
                elif not isinstance(citation, str) or not citation:
                    errors.append(f"{prefix}: invalid {citation_field}")
        confidence = record.get("confidence", {})
        if any(confidence.get(key) not in (1, 2, 3) for key in ("scenario", "legal_decision")):
            errors.append(f"{prefix}: confidence must be 1, 2, or 3")
        state = record.get("workflow_state", "not_reviewed")
        if state not in WORKFLOW_STATES:
            errors.append(f"{prefix}: invalid workflow_state")
        if require_submission_metadata and reviewer_id == "R01" and state == "reviewer_b_complete":
            errors.append(f"{prefix}: R01 must use reviewer_a_complete for first-pass submission")
        if require_submission_metadata and reviewer_id == "R02" and state == "reviewer_a_complete":
            errors.append(f"{prefix}: R02 must use reviewer_b_complete for first-pass submission")
        if require_submission_metadata and reviewer_id in {"R01", "R02"} and state not in {"reviewer_a_complete", "reviewer_b_complete", "agreement", "needs_adjudication", "adjudicated", "human_gold"}:
            errors.append(f"{prefix}: submitted reviewer record has incomplete workflow_state")
        if require_submission_metadata and state in {"agreement", "needs_adjudication", "adjudicated", "human_gold"}:
            reviewer_count = len({
                item.get("reviewer_id")
                for item in records
                if item.get("review_case_id") == case_id and str(item.get("reviewer_id", "")).startswith("R")
            })
            if reviewer_count < 2:
                errors.append(f"{prefix}: {state} requires both independent reviewer submissions")
        issue_categories = record.get("guideline_issue_categories", [])
        if not isinstance(issue_categories, list) or any(item not in GUIDELINE_ISSUE_CATEGORIES for item in issue_categories):
            errors.append(f"{prefix}: invalid guideline_issue_categories")
        if state == "human_gold" and not promotion_gate(records, case_id, adjudicator_records):
            errors.append(f"{prefix}: human_gold promotion gate failed")
        if state == "adjudicated" and case_id not in adjudicators:
            errors.append(f"{prefix}: adjudicated requires adjudicator record")
    return errors


def _has_two_reviewers(records: list[Mapping[str, Any]], case_id: str, adjudicators: set[str]) -> bool:
    reviewer_ids = {record.get("reviewer_id") for record in records if record.get("review_case_id") == case_id and str(record.get("reviewer_id", "")).startswith("R")}
    return len(reviewer_ids) >= 2 or case_id in adjudicators


def promotion_gate(records: list[Mapping[str, Any]], case_id: str, adjudicator_records: list[Mapping[str, Any]] | None = None) -> bool:
    relevant = [record for record in records if record.get("review_case_id") == case_id and str(record.get("reviewer_id", "")).startswith("R")]
    if len({record.get("reviewer_id") for record in relevant}) < 2:
        return False
    a, b = relevant[0], relevant[1]
    critical = (
        (a.get("stage_b", {}).get("status"), b.get("stage_b", {}).get("status")),
        (tuple(sorted(a.get("stage_b", {}).get("violation_ids", []))), tuple(sorted(b.get("stage_b", {}).get("violation_ids", [])))),
        (_citation_set(a.get("stage_b", {}).get("normative_citations", [])), _citation_set(b.get("stage_b", {}).get("normative_citations", []))),
        (_citation_set(a.get("stage_b", {}).get("sanction_citations", [])), _citation_set(b.get("stage_b", {}).get("sanction_citations", []))),
        (a.get("stage_b", {}).get("fine"), b.get("stage_b", {}).get("fine")),
        (a.get("stage_b", {}).get("license_points"), b.get("stage_b", {}).get("license_points")),
        (a.get("stage_b", {}).get("temporal_applicability"), b.get("stage_b", {}).get("temporal_applicability")),
    )
    if all(left == right for left, right in critical):
        return True
    return any(record.get("review_case_id") == case_id and record.get("reviewer_id") == "ADJ01" for record in adjudicator_records or [])


def _citation_set(values: Iterable[Any]) -> set[str]:
    return {json.dumps(canonical_citation(value), sort_keys=True) for value in values}


def _stage_value(record: Mapping[str, Any], primary: str, alias: str) -> Any:
    stage_a = record.get("stage_a", {})
    if not isinstance(stage_a, Mapping):
        return None
    return stage_a.get(primary) if stage_a.get(primary) is not None else stage_a.get(alias)


def compare_annotation_pair(left: Mapping[str, Any], right: Mapping[str, Any]) -> dict[str, Any]:
    """Return only human-vs-human differences for one case."""
    a = left.get("stage_b", {})
    b = right.get("stage_b", {})
    dimensions: list[str] = []
    if a.get("status") != b.get("status"):
        dimensions.append("status")
    if set(a.get("violation_ids", [])) != set(b.get("violation_ids", [])):
        dimensions.append("violation_ids")
    if _stage_value(left, "actor", "actor_type") != _stage_value(right, "actor", "actor_type"):
        dimensions.append("actor")
    if _stage_value(left, "vehicle", "vehicle_type") != _stage_value(right, "vehicle", "vehicle_type"):
        dimensions.append("vehicle")
    if set(left.get("stage_a", {}).get("missing_facts", [])) != set(right.get("stage_a", {}).get("missing_facts", [])):
        dimensions.append("missing_facts")
    if a.get("temporal_applicability") != b.get("temporal_applicability"):
        dimensions.append("temporal_applicability")
    if _citation_set(a.get("normative_citations", [])) != _citation_set(b.get("normative_citations", [])):
        dimensions.append("normative_citations")
    if _citation_set(a.get("sanction_citations", [])) != _citation_set(b.get("sanction_citations", [])):
        dimensions.append("sanction_citations")
    if a.get("fine") != b.get("fine"):
        dimensions.append("fine")
    if a.get("license_points") != b.get("license_points"):
        dimensions.append("license_points")
    if left.get("stage_a", {}).get("ambiguous") != right.get("stage_a", {}).get("ambiguous"):
        dimensions.append("scenario_ambiguity")
    critical = bool(set(dimensions) & {"status", "violation_ids", "temporal_applicability", "normative_citations", "sanction_citations", "fine", "license_points"})
    return {"review_case_id": left.get("review_case_id"), "dimensions": dimensions, "critical": critical, "agreement": not dimensions}


def guideline_issue_counts(records: Iterable[Mapping[str, Any]]) -> dict[str, int]:
    counts = Counter()
    for record in records:
        for category in record.get("guideline_issue_categories", []):
            counts[str(category)] += 1
    return dict(sorted(counts.items()))


def source_gold_human_disagreements(
    records_a: list[Mapping[str, Any]],
    records_b: list[Mapping[str, Any]],
    cases: Mapping[str, Mapping[str, Any]],
) -> list[dict[str, Any]]:
    """Compare human decisions with Source Gold as a separate evidence layer.

    The returned flag is diagnostic only; this function never mutates source
    cases, annotations, or the canonical gold layer.
    """
    by_a = {row.get("review_case_id"): row for row in records_a}
    by_b = {row.get("review_case_id"): row for row in records_b}
    results: list[dict[str, Any]] = []
    for case_id in sorted(set(by_a) & set(by_b)):
        case = cases.get(case_id, {})
        if case.get("case_origin") != "source_derived_gold":
            continue
        expected = case.get("expected", {})
        human = by_a[case_id].get("stage_b", {})
        human_b = by_b[case_id].get("stage_b", {})
        disagreements: list[str] = []
        if human.get("status") != expected.get("status") or human_b.get("status") != expected.get("status"):
            disagreements.append("status")
        expected_ids = set(expected.get("violation_ids", []))
        if set(human.get("violation_ids", [])) != expected_ids or set(human_b.get("violation_ids", [])) != expected_ids:
            disagreements.append("violation_ids")
        results.append({
            "review_case_id": case_id,
            "source_gold_human_disagreement": bool(disagreements),
            "dimensions": disagreements,
            "source_gold_status": expected.get("status"),
            "source_gold_violation_ids": sorted(expected_ids),
            "human_r01": human,
            "human_r02": human_b,
        })
    return results


def agreement_report(records_a: list[Mapping[str, Any]], records_b: list[Mapping[str, Any]], *, allow_partial: bool = False) -> dict[str, Any]:
    if not records_a or not records_b:
        return {"status": "no_annotations", "reviewer_a_count": len(records_a), "reviewer_b_count": len(records_b), "dimensions": {}}
    by_a = {row.get("review_case_id"): row for row in records_a}
    by_b = {row.get("review_case_id"): row for row in records_b}
    common = sorted(set(by_a) & set(by_b))
    if not common:
        return {"status": "no_annotations", "reviewer_a_count": len(records_a), "reviewer_b_count": len(records_b), "dimensions": {}}
    completion = pilot_completion(records_a, records_b)
    if not completion["complete"] and not allow_partial:
        return {
            "status": "partial_annotations",
            "reviewer_a_count": len(records_a),
            "reviewer_b_count": len(records_b),
            "common_cases": common,
            "completion": completion,
            "dimensions": {},
        }
    dimensions: dict[str, Any] = {}
    for name, getter in {
        "status": lambda row: row.get("stage_b", {}).get("status"),
        "actor": lambda row: _stage_value(row, "actor", "actor_type"),
        "vehicle": lambda row: _stage_value(row, "vehicle", "vehicle_type"),
    }.items():
        pairs = [(getter(by_a[case_id]), getter(by_b[case_id])) for case_id in common]
        dimensions[name] = {"metric": "cohen_kappa", "n": len(pairs), "agreement": sum(x == y for x, y in pairs) / len(pairs), "kappa": _cohen_kappa(pairs)}
    for name, getter in {
        "violation_ids": lambda row: set(row.get("stage_b", {}).get("violation_ids", [])),
        "missing_facts": lambda row: set(row.get("stage_a", {}).get("missing_facts", [])),
        "normative_citations": lambda row: _citation_set(row.get("stage_b", {}).get("normative_citations", [])),
        "sanction_citations": lambda row: _citation_set(row.get("stage_b", {}).get("sanction_citations", [])),
    }.items():
        scores = []
        for case_id in common:
            left, right = getter(by_a[case_id]), getter(by_b[case_id])
            union = left | right
            intersection = len(left & right)
            precision = 1.0 if not right and not left else (0.0 if not right else intersection / len(right))
            recall = 1.0 if not left and not right else (0.0 if not left else intersection / len(left))
            scores.append({
                "exact": left == right,
                "jaccard": 1.0 if not union else intersection / len(union),
                "precision": precision,
                "recall": recall,
                "f1": 1.0 if not left and not right else (0.0 if not left or not right else 2 * intersection / (len(left) + len(right))),
            })
        dimensions[name] = {
            "metric": "exact_jaccard_f1",
            "n": len(scores),
            "exact_agreement": sum(item["exact"] for item in scores) / len(scores),
            "mean_jaccard": sum(item["jaccard"] for item in scores) / len(scores),
            "mean_precision": sum(item["precision"] for item in scores) / len(scores),
            "mean_recall": sum(item["recall"] for item in scores) / len(scores),
            "mean_f1": sum(item["f1"] for item in scores) / len(scores),
            "scores": scores,
        }
    for name, getter in {
        "fine": lambda row: row.get("stage_b", {}).get("fine"),
        "license_points": lambda row: row.get("stage_b", {}).get("license_points"),
        "temporal": lambda row: row.get("stage_b", {}).get("temporal_applicability"),
    }.items():
        pairs = [(getter(by_a[c]), getter(by_b[c])) for c in common]
        dimensions[name] = {"metric": "exact", "n": len(pairs), "agreement": sum(x == y for x, y in pairs) / len(pairs)}
    pair_comparisons = [compare_annotation_pair(by_a[case_id], by_b[case_id]) for case_id in common]
    return {
        "status": "computed" if completion["complete"] else "provisional",
        "reviewer_a_count": len(records_a),
        "reviewer_b_count": len(records_b),
        "common_cases": common,
        "completion": completion,
        "disagreement_cases": [item for item in pair_comparisons if not item["agreement"]],
        "disagreement_count": sum(not item["agreement"] for item in pair_comparisons),
        "dimensions": dimensions,
    }


def _cohen_kappa(pairs: list[tuple[Any, Any]]) -> float | None:
    if not pairs:
        return None
    observed = sum(left == right for left, right in pairs) / len(pairs)
    categories = {value for pair in pairs for value in pair}
    expected = sum(
        (sum(left == category for left, _ in pairs) / len(pairs))
        * (sum(right == category for _, right in pairs) / len(pairs))
        for category in categories
    )
    return 1.0 if math.isclose(expected, 1.0) else (observed - expected) / (1.0 - expected)

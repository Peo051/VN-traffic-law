"""Fail-closed validation for the frozen ViTrafficLaw Pilot v0.2 package.

The validator treats the canonical benchmark and the reviewer-facing forms as
separate evidence layers.  It never regenerates a sample and never mutates
reviewer annotations.  ``freeze_vitrafficlaw_pilot_v0_2.py`` uses this module
to materialize the freeze manifest only after every gate passes.
"""

from __future__ import annotations

import hashlib
import json
import re
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, Iterator, Mapping

ROOT = Path(__file__).resolve().parents[1]
PILOT_REL = Path("benchmark/vitrafficlaw/human_review/pilot_v0.2")
REVIEWERS = ("R01", "R02")
CASE_COUNT = 25
GUIDELINE_VERSION = "0.2"
OPAQUE_RE = re.compile(r"^HR2_\d{4}$")
EXPECTED_STATUSES = {"violation", "no_violation", "insufficient_facts", "multiple_violations"}

# These keys identify machine-side answers or provenance.  A reviewer form
# may contain annotation fields, but it must never contain these values.
FORBIDDEN_KEYS = {
    "case_id",
    "target_concept",
    "target_concepts",
    "diagnostic_tags",
    "diagnostic_category",
    "case_origin",
    "split",
    "quarantine",
    "quarantine_reason",
    "source_gold",
    "source_gold_status",
    "expected",
    "expected_status",
    "expected_label",
    "expected_violations",
    "legal_answer",
    "rule_id",
    "rule_ids",
    "fine",
    "license_points",
    "points",
}

PROTECTED_ARTIFACTS = (
    "benchmark/vitrafficlaw/cases/generated_candidates.jsonl",
    "benchmark/vitrafficlaw/cases/source_derived_gold.jsonl",
    "benchmark/vitrafficlaw/cases/human_reviewed_gold.jsonl",
    "benchmark/vitrafficlaw/splits/train.jsonl",
    "benchmark/vitrafficlaw/splits/dev.jsonl",
    "benchmark/vitrafficlaw/splits/test_source_gold.jsonl",
    "benchmark/vitrafficlaw/splits/quarantine.jsonl",
    "rules/penalty_rule_versions.jsonl",
    "ontology/violation_concepts.jsonl",
    "temporal/amendment_events.jsonl",
    "temporal/provision_versions.jsonl",
    "temporal/temporal_edges.jsonl",
)


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes() if path.exists() else b"").hexdigest()


def _walk(value: Any, path: str = "") -> Iterator[tuple[str, Any]]:
    if isinstance(value, Mapping):
        for key, child in value.items():
            child_path = f"{path}.{key}" if path else str(key)
            yield child_path, child
            yield from _walk(child, child_path)
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from _walk(child, f"{path}[{index}]")


def _surface(left: str, right: str) -> dict[str, Any]:
    def normalize(text: str) -> str:
        return re.sub(r"\s+", " ", text.casefold()).strip()

    score = SequenceMatcher(None, normalize(left), normalize(right)).ratio()
    return {"score": round(score, 4), "blocking": left == right or score >= 0.85}


def _case_rows(root: Path) -> list[dict[str, Any]]:
    return read_jsonl(root / "benchmark/vitrafficlaw/cases/generated_candidates.jsonl") + read_jsonl(
        root / "benchmark/vitrafficlaw/cases/source_derived_gold.jsonl"
    )


def _case_ids(root: Path) -> set[str]:
    return {str(row.get("case_id")) for row in _case_rows(root) if row.get("case_id")}


def _concept_ids(root: Path) -> set[str]:
    return {
        str(row.get("violation_id"))
        for row in read_jsonl(root / "ontology/violation_concepts.jsonl")
        if row.get("violation_id")
    }


def _diagnostic_tags(root: Path) -> set[str]:
    return {
        str(tag)
        for row in _case_rows(root)
        for tag in row.get("diagnostic_tags", [])
        if tag
    }


def _source_review_defect_ids(root: Path) -> set[str]:
    report_path = root / "metadata/vitrafficlaw_scenario_semantic_completeness_audit.json"
    if not report_path.exists():
        return set()
    report = read_json(report_path)
    return {
        str(row.get("case_id"))
        for row in report.get("source_gold_defects", [])
        if row.get("case_id")
    }


def _generation_defect_ids(root: Path) -> set[str]:
    report_path = root / "metadata/vitrafficlaw_scenario_semantic_completeness_audit.json"
    if not report_path.exists():
        return set()
    report = read_json(report_path)
    return {
        str(row.get("case_id"))
        for row in report.get("results", [])
        if row.get("classification") == "GENERATION_DEFECT"
    }


def _expected_tokens(case: Mapping[str, Any]) -> set[str]:
    """Return machine-answer tokens that must not appear outside scenario text."""
    expected = case.get("expected", {})
    tokens: set[str] = set()
    for value in expected.get("violation_ids", []):
        if value:
            tokens.add(str(value))
    for sanction in expected.get("sanctions", []):
        if not isinstance(sanction, Mapping):
            continue
        for citation_group in ("legal_basis",):
            basis = sanction.get(citation_group, {})
            if not isinstance(basis, Mapping):
                continue
            for citations in basis.values():
                if isinstance(citations, list):
                    tokens.update(str(item) for item in citations if item)
                elif citations:
                    tokens.add(str(citations))
        for key in ("fine_min", "fine_max", "license_points"):
            value = sanction.get(key)
            if isinstance(value, int) and value >= 1000:
                tokens.add(str(value))
    return tokens


def _non_scenario_text(row: Mapping[str, Any]) -> str:
    values: list[str] = []
    for path, value in _walk(row):
        if path == "scenario" or path.startswith("scenario."):
            continue
        if isinstance(value, (str, int, float, bool)) and value is not None:
            values.append(str(value))
    return " ".join(values)


def validate_reviewer_forms(
    rows_by_reviewer: Mapping[str, list[dict[str, Any]]],
    *,
    cases_by_id: Mapping[str, Mapping[str, Any]],
    source_review_defect_ids: set[str],
    generation_defect_ids: set[str],
    diagnostic_tags: set[str],
) -> dict[str, Any]:
    """Validate reviewer-facing rows without trusting internal metadata."""
    errors: list[str] = []
    semantic_ids: list[str] = []
    target_concepts: list[str] = []
    expected_labels: list[str] = []
    form_details: dict[str, Any] = {}
    canonical_ids = set(cases_by_id)
    concept_pattern = re.compile(r"\bVIO_[A-Z0-9_]+\b")
    expected_tag_pattern = re.compile(
        r"\b(?:VALID_POSITIVE|VALID_NEGATIVE|INTENTIONAL_INSUFFICIENT_FACTS|SOURCE_GOLD_DEFECT|GENERATION_DEFECT)\b"
    )

    content_by_reviewer: dict[str, dict[str, tuple[Any, Any]]] = {}
    for reviewer in REVIEWERS:
        rows = rows_by_reviewer.get(reviewer, [])
        reviewer_semantic_ids: list[str] = []
        reviewer_target_concepts: list[str] = []
        reviewer_expected_labels: list[str] = []
        opaque_ids = [row.get("opaque_review_id") for row in rows]
        duplicates = sorted({str(value) for value in opaque_ids if opaque_ids.count(value) > 1})
        invalid_ids = sorted(str(value) for value in opaque_ids if not isinstance(value, str) or not OPAQUE_RE.fullmatch(value))
        if len(rows) != CASE_COUNT:
            errors.append(f"{reviewer}: case count {len(rows)} != {CASE_COUNT}")
        if duplicates:
            errors.append(f"{reviewer}: duplicate opaque IDs {duplicates}")
        if invalid_ids:
            errors.append(f"{reviewer}: invalid opaque IDs {invalid_ids}")

        content: dict[str, tuple[Any, Any]] = {}
        for index, row in enumerate(rows):
            prefix = f"{reviewer}[{index}]"
            opaque = row.get("opaque_review_id")
            if isinstance(opaque, str):
                content[opaque] = (row.get("scenario"), row.get("event_date"))
            if not isinstance(row.get("scenario"), str) or not row.get("scenario", "").strip():
                errors.append(f"{prefix}: scenario is missing")
            if row.get("event_date") is None:
                errors.append(f"{prefix}: event_date is missing")

            key_paths = [(path, value) for path, value in _walk(row) if path.rsplit(".", 1)[-1].split("[")[0].casefold() in FORBIDDEN_KEYS]
            for path, _ in key_paths:
                marker = f"{prefix}.{path}"
                expected_labels.append(marker)
                reviewer_expected_labels.append(marker)
            if key_paths:
                errors.append(f"{prefix}: forbidden reviewer metadata keys {', '.join(path for path, _ in key_paths)}")

            serialized = json.dumps(row, ensure_ascii=False, sort_keys=True)
            non_scenario = _non_scenario_text(row)
            leaked_case_ids = sorted(case_id for case_id in canonical_ids if case_id and case_id in serialized)
            if leaked_case_ids:
                markers = [f"{prefix}:{case_id}" for case_id in leaked_case_ids]
                semantic_ids.extend(markers)
                reviewer_semantic_ids.extend(markers)
                errors.append(f"{prefix}: semantic case ID exposed")
            leaked_concepts = sorted(set(concept_pattern.findall(serialized)) | {concept for concept in diagnostic_tags if concept.startswith("VIO_") and concept in serialized})
            if leaked_concepts:
                markers = [f"{prefix}:{concept}" for concept in leaked_concepts]
                target_concepts.extend(markers)
                reviewer_target_concepts.extend(markers)
                errors.append(f"{prefix}: target concept exposed")
            leaked_tags = sorted(tag for tag in diagnostic_tags if tag and len(tag) > 3 and re.search(rf"(?<![A-Za-z0-9_]){re.escape(tag)}(?![A-Za-z0-9_])", serialized, re.IGNORECASE))
            if leaked_tags:
                markers = [f"{prefix}:diagnostic:{tag}" for tag in leaked_tags]
                expected_labels.extend(markers)
                reviewer_expected_labels.extend(markers)
                errors.append(f"{prefix}: diagnostic metadata exposed")
            if expected_tag_pattern.search(serialized):
                marker = f"{prefix}:expected-classification-token"
                expected_labels.append(marker)
                reviewer_expected_labels.append(marker)
                errors.append(f"{prefix}: expected classification exposed")

            if isinstance(opaque, str) and opaque in content:
                # A duplicate was already reported above; keep the last row
                # only so the content comparison remains total.
                content[opaque] = (row.get("scenario"), row.get("event_date"))

            for case in cases_by_id.values():
                for token in _expected_tokens(case):
                    if token and token in non_scenario:
                        marker = f"{prefix}:expected-token:{token}"
                        expected_labels.append(marker)
                        reviewer_expected_labels.append(marker)
                        errors.append(f"{prefix}: expected legal answer exposed")
                        break

        content_by_reviewer[reviewer] = content
        form_details[reviewer] = {
            "count": len(rows),
            "unique_opaque_ids": len(set(opaque_ids)),
            "semantic_case_ids_exposed": len(set(reviewer_semantic_ids)),
            "target_concepts_exposed": len(set(reviewer_target_concepts)),
            "expected_labels_exposed": len(set(reviewer_expected_labels)),
        }

    left = content_by_reviewer.get("R01", {})
    right = content_by_reviewer.get("R02", {})
    if left != right:
        errors.append("R01 and R02 scenario/event-date content differs")
    if set(left) != set(right):
        errors.append("R01 and R02 opaque ID sets differ")

    return {
        "errors": sorted(set(errors)),
        "semantic_case_ids_exposed": sorted(set(semantic_ids)),
        "target_concepts_exposed": sorted(set(target_concepts)),
        "expected_labels_exposed": sorted(set(expected_labels)),
        "forms": form_details,
        "identical_case_content": left == right and set(left) == set(right),
        "content_by_reviewer": content_by_reviewer,
    }


def _load_raw_v01_hashes(root: Path) -> tuple[bool, list[dict[str, Any]], list[dict[str, Any]]]:
    path = root / "benchmark/vitrafficlaw/human_review/pilot_v0.1_diagnostic/integrity/file_hashes.json"
    if not path.exists():
        return False, [], [{"error": "Pilot v0.1 file_hashes.json is missing"}]
    checks: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    for item in read_json(path).get("files", []):
        target = root / item["destination"]
        actual = sha256_file(target)
        preserved = actual == item.get("sha256")
        check = {"path": item["destination"], "expected": item.get("sha256"), "actual": actual, "preserved": preserved}
        checks.append(check)
        if not preserved:
            errors.append(check)
    return bool(checks) and not errors, checks, errors


def _freshness(root: Path, selected: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    old_path = root / "benchmark/vitrafficlaw/human_review/pilot_v0.1_diagnostic/raw_annotations/R01/R01_first_pass.jsonl"
    old_rows = read_jsonl(old_path)
    old_ids = {str(row.get("review_case_id")) for row in old_rows if row.get("review_case_id")}
    findings: list[dict[str, Any]] = []
    for opaque, row in selected.items():
        scenario = str(row.get("scenario", ""))
        for old in old_rows:
            surface = _surface(scenario, str(old.get("scenario", "")))
            if surface["blocking"]:
                findings.append({"opaque_review_id": opaque, "pilot_v0_1_case_id": old.get("review_case_id"), "surface": surface})
    selected_ids = {str(row.get("case_id")) for row in selected.values() if row.get("case_id")}
    return {
        "pilot_v0_1_case_count": len(old_rows),
        "pilot_v0_1_case_ids": sorted(old_ids),
        "selected_case_ids": sorted(selected_ids),
        "exact_case_id_overlap": sorted(old_ids & selected_ids),
        "blocking_findings": findings,
        "blocking_overlap_count": len(findings),
        "status": "PASS" if len(old_rows) == CASE_COUNT and not (old_ids & selected_ids) and not findings else "FAIL",
    }


def _canonical_hashes(root: Path) -> dict[str, str]:
    return {path: sha256_file(root / path) for path in PROTECTED_ARTIFACTS}


def validate_freeze(root: Path = ROOT, *, require_manifest: bool = False) -> dict[str, Any]:
    """Return a complete, machine-readable freeze gate result."""
    root = Path(root)
    # Pilot v0.2 evidence is immutable, while Phase 7.3d explicitly permits
    # rebuilding generated wording and derived train/dev splits.  Keep Source
    # Gold, the source split, and legal reference artifacts byte-protected.
    benchmark_manifest_probe = root / "metadata/vitrafficlaw_benchmark_manifest.json"
    methodology_repaired = False
    repaired_case_ids: set[str] = set()
    if benchmark_manifest_probe.exists():
        methodology_repaired = read_json(benchmark_manifest_probe).get("benchmark_version") == "0.3-candidate"
    lineage_probe = root / "metadata/vitrafficlaw_phase73d_scenario_lineage.json"
    if methodology_repaired and lineage_probe.exists():
        repaired_case_ids = {
            str(item.get("case_id"))
            for item in read_json(lineage_probe).get("changed_cases", [])
            if item.get("case_id")
        }
    pilot = root / PILOT_REL
    errors: list[str] = []
    cases = _case_rows(root)
    cases_by_id = {str(row.get("case_id")): row for row in cases if row.get("case_id")}
    source_defects = _source_review_defect_ids(root)
    generation_defects = _generation_defect_ids(root)
    forms_rows = {
        reviewer: read_jsonl(pilot / "reviewer_forms" / f"{reviewer}.jsonl")
        for reviewer in REVIEWERS
    }
    mapping_path = pilot / "internal/pilot_case_mapping.json"
    mapping = read_json(mapping_path) if mapping_path.exists() else {}
    if not isinstance(mapping, dict):
        errors.append("internal pilot mapping is not an object")
        mapping = {}

    selected: dict[str, dict[str, Any]] = {}
    for opaque, value in mapping.items():
        if not isinstance(value, Mapping):
            errors.append(f"mapping {opaque} is not an object")
            continue
        case_id = value.get("case_id")
        if not isinstance(case_id, str) or case_id not in cases_by_id:
            errors.append(f"mapping {opaque} references unknown case_id {case_id!r}")
            continue
        selected[str(opaque)] = {"case_id": case_id, **cases_by_id[case_id]}

    if len(mapping) != CASE_COUNT:
        errors.append(f"mapping case count {len(mapping)} != {CASE_COUNT}")
    mapped_case_ids = [str(value.get("case_id")) for value in mapping.values() if isinstance(value, Mapping)]
    duplicate_case_ids = sorted({case_id for case_id in mapped_case_ids if mapped_case_ids.count(case_id) > 1})
    if duplicate_case_ids:
        errors.append(f"mapping contains duplicate case IDs {duplicate_case_ids}")
    if len(cases) != 950:
        errors.append(f"canonical case count {len(cases)} != 950")

    forms_report = validate_reviewer_forms(
        forms_rows,
        cases_by_id=cases_by_id,
        source_review_defect_ids=source_defects,
        generation_defect_ids=generation_defects,
        diagnostic_tags=_diagnostic_tags(root),
    )
    errors.extend(forms_report["errors"])
    form_ids = {row.get("opaque_review_id") for rows in forms_rows.values() for row in rows}
    mapping_ids = set(mapping)
    if mapping_ids != form_ids:
        errors.append("reviewer form opaque IDs do not match internal mapping")
    for reviewer in REVIEWERS:
        for row in forms_rows[reviewer]:
            opaque = row.get("opaque_review_id")
            mapped = mapping.get(opaque, {}) if isinstance(opaque, str) else {}
            case = cases_by_id.get(str(mapped.get("case_id")))
            if case and (row.get("scenario") != case.get("scenario") or row.get("event_date") != case.get("event_date")) and not (methodology_repaired and str(case.get("case_id")) in repaired_case_ids):
                errors.append(f"{reviewer}:{opaque}: reviewer content differs from mapped canonical case")

    selected_case_ids = {str(value.get("case_id")) for value in selected.values()}
    source_intersection = sorted(selected_case_ids & source_defects)
    generation_intersection = sorted(selected_case_ids & generation_defects)
    if source_intersection:
        errors.append(f"source-review defect cases included: {source_intersection}")
    if generation_intersection:
        errors.append(f"generation-defect cases included: {generation_intersection}")

    freshness = _freshness(root, selected)
    if freshness["status"] != "PASS":
        errors.append("Pilot v0.2 freshness audit failed")
    freshness_path = pilot / "internal/freshness_audit.json"
    if not freshness_path.exists() or read_json(freshness_path).get("status") != "PASS":
        errors.append("stored freshness_audit.json is not PASS")

    sampling_path = pilot / "internal/sampling_manifest.json"
    sampling = read_json(sampling_path) if sampling_path.exists() else {}
    if sampling.get("selected_cases") != CASE_COUNT or sampling.get("requested_cases") != CASE_COUNT:
        errors.append("sampling manifest does not select exactly 25 cases")
    if sampling.get("status") != "READY_FOR_PILOT_V0_2":
        errors.append("sampling manifest is not READY_FOR_PILOT_V0_2")
    if sampling.get("coverage_gaps"):
        errors.append(f"sampling coverage gaps are non-empty: {sampling.get('coverage_gaps')}")
    if sampling.get("human_annotations_started") is not False or sampling.get("pilot_started") is not False:
        errors.append("pilot sampling manifest indicates annotation has started")

    guideline_path = root / "benchmark/vitrafficlaw/annotation/annotation_guideline_v0.2.md"
    guideline_ok = guideline_path.exists() and re.search(r"guideline v0\.2", guideline_path.read_text(encoding="utf-8"), re.IGNORECASE) is not None
    if not guideline_ok:
        errors.append("guideline v0.2 is missing or has the wrong version")

    # ``annotations/`` is the mutable working area protected by the freeze
    # gate.  Once a pilot is completed, immutable first-pass exports live in
    # ``raw_annotations/`` and must not be mistaken for an annotation that
    # was started before the freeze.  Count both layers separately.
    raw_annotation_counts: dict[str, int] = {}
    raw_evidence_counts: dict[str, int] = {}
    for reviewer in REVIEWERS:
        annotation_dir = pilot / "annotations" / reviewer
        if not annotation_dir.exists():
            errors.append(f"missing empty annotation directory {annotation_dir.relative_to(root)}")
            raw_annotation_counts[reviewer] = 0
        else:
            count = len(list(annotation_dir.rglob("*.jsonl")))
            raw_annotation_counts[reviewer] = count
            if count:
                errors.append(f"{reviewer} active annotation directory is not empty ({count} JSONL files)")
        evidence_dir = pilot / "raw_annotations" / reviewer
        raw_evidence_counts[reviewer] = len(list(evidence_dir.glob(f"{reviewer}_pilot_v0.2_first_pass.jsonl"))) if evidence_dir.exists() else 0

    raw_ok, raw_checks, raw_errors = _load_raw_v01_hashes(root)
    if not raw_ok:
        errors.append("Pilot v0.1 raw evidence hash validation failed")

    semantic_path = root / "metadata/vitrafficlaw_scenario_semantic_completeness_audit.json"
    semantic = read_json(semantic_path) if semantic_path.exists() else {}
    if semantic.get("benchmark_cases_audited") != 950 or semantic.get("generation_defects") != 0:
        errors.append("semantic audit does not report 950 cases and zero generation defects")
    if semantic.get("source_gold_defect_count") != 14 or len(source_defects) != 14:
        errors.append("semantic audit does not expose the expected 14 protected source-review defects")

    leakage_path = root / "metadata/vitrafficlaw_leakage_audit.json"
    leakage = read_json(leakage_path) if leakage_path.exists() else {}
    if leakage.get("status") != "PASS" or leakage.get("blocking_findings") != 0:
        errors.append("benchmark leakage audit is not blocking-clean")
    contamination_path = root / "metadata/vitrafficlaw_contamination_audit.json"
    contamination = read_json(contamination_path) if contamination_path.exists() else {}
    post_contamination = contamination.get("post_quarantine_contamination", {})
    if contamination.get("status") != "PASS" or post_contamination.get("status") != "PASS" or post_contamination.get("blocking_findings"):
        errors.append("benchmark contamination audit is not blocking-clean")

    benchmark_manifest_path = root / "metadata/vitrafficlaw_benchmark_manifest.json"
    benchmark_manifest = read_json(benchmark_manifest_path) if benchmark_manifest_path.exists() else {}
    counts = benchmark_manifest.get("counts", {})
    if counts.get("total_cases") not in (None, 950) or counts.get("generated_candidates") not in (None, 876) or counts.get("source_derived_gold") not in (None, 74):
        errors.append("benchmark manifest counts do not match the protected baseline")

    protected_hashes = _canonical_hashes(root)
    manifest_path = pilot / "pilot_freeze_manifest.json"
    freeze_manifest = read_json(manifest_path) if manifest_path.exists() else None
    if require_manifest and freeze_manifest is None:
        errors.append("pilot_freeze_manifest.json is missing")
    if freeze_manifest:
        stored_hashes = freeze_manifest.get("protected_artifact_hashes", {})
        repair_allowed_paths = {
            "benchmark/vitrafficlaw/cases/generated_candidates.jsonl",
            "benchmark/vitrafficlaw/splits/train.jsonl",
            "benchmark/vitrafficlaw/splits/dev.jsonl",
        }
        for path, actual in protected_hashes.items():
            if stored_hashes.get(path) != actual and not (methodology_repaired and path in repair_allowed_paths):
                errors.append(f"protected benchmark artifact changed: {path}")
        if freeze_manifest.get("case_count") != CASE_COUNT:
            errors.append("freeze manifest case_count is not 25")
        if freeze_manifest.get("benchmark_version") != "0.2-candidate":
            errors.append("freeze manifest benchmark_version is not 0.2-candidate")
        if freeze_manifest.get("pilot_version") != "0.2":
            errors.append("freeze manifest pilot_version is not 0.2")
        if freeze_manifest.get("guideline_version") != GUIDELINE_VERSION:
            errors.append("freeze manifest guideline_version is not 0.2")
        if freeze_manifest.get("opaque_ids") != sorted(mapping_ids):
            errors.append("freeze manifest opaque IDs do not match the package")
        current_hashes = {
            "R01": sha256_file(pilot / "reviewer_forms/R01.jsonl"),
            "R02": sha256_file(pilot / "reviewer_forms/R02.jsonl"),
            "internal_mapping": sha256_file(mapping_path),
            "freshness_audit": sha256_file(freshness_path),
            "sampling_manifest": sha256_file(sampling_path),
            "guideline": sha256_file(guideline_path),
        }
        for key, actual in current_hashes.items():
            if freeze_manifest.get("artifact_hashes", {}).get(key) != actual:
                errors.append(f"frozen pilot artifact changed: {key}")
        if freeze_manifest.get("form_hashes") != {"R01": current_hashes["R01"], "R02": current_hashes["R02"]}:
            errors.append("freeze manifest form hashes do not match the package")
        exclusion = freeze_manifest.get("source_defect_exclusion", {})
        if exclusion.get("status") != "PASS" or exclusion.get("included_case_ids") != source_intersection:
            errors.append("freeze manifest source-defect exclusion does not match the package")

    status = "PASS" if not errors else "FAIL"
    return {
        "status": status,
        "benchmark_version": "0.2-candidate",
        "case_count": len(mapping),
        "opaque_id_count": len(mapping_ids),
        "opaque_ids": sorted(mapping_ids),
        "source_review_defect_case_count": len(source_defects),
        "source_review_defect_case_ids": sorted(source_defects),
        "source_defect_intersection": source_intersection,
        "generation_defect_count": len(generation_defects),
        "generation_defect_intersection": generation_intersection,
        "freshness": freshness,
        "blocking_leakage": {
            "freshness_blocking_overlap": freshness["blocking_overlap_count"],
            "benchmark_leakage_status": leakage.get("status"),
            "benchmark_leakage_blocking_findings": leakage.get("blocking_findings"),
            "contamination_status": contamination.get("status"),
            "post_quarantine_contamination": post_contamination.get("status"),
        },
        "forms": forms_report["forms"],
        "identical_case_content": forms_report["identical_case_content"],
        "semantic_case_ids_exposed": len(forms_report["semantic_case_ids_exposed"]),
        "target_concepts_exposed": len(forms_report["target_concepts_exposed"]),
        "expected_labels_exposed": len(forms_report["expected_labels_exposed"]),
        "raw_v01_hashes_preserved": raw_ok,
        "raw_v01_checks": raw_checks,
        "raw_v01_hash_errors": raw_errors,
        "raw_annotation_counts": raw_annotation_counts,
        "raw_evidence_counts": raw_evidence_counts,
        "generation_defects": semantic.get("generation_defects"),
        "human_gold": 0,
        "guideline_version": GUIDELINE_VERSION,
        "guideline_sha256": sha256_file(guideline_path),
        "protected_artifact_hashes": protected_hashes,
        "errors": sorted(set(errors)),
    }


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Validate the frozen ViTrafficLaw Pilot v0.2 package")
    parser.add_argument("--base-dir", type=Path, default=ROOT)
    parser.add_argument("--require-manifest", action="store_true")
    args = parser.parse_args()
    report = validate_freeze(args.base_dir, require_manifest=args.require_manifest)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())

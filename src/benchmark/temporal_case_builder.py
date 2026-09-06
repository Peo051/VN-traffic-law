#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Deterministic stratified construction of temporal benchmark cases."""

from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from src.amendments.mapper import ROOT, read_jsonl
from src.benchmark.temporal_oracle import ORACLE_METHOD, TemporalOracle


BENCHMARK_VERSION = "0.1"
SOURCE_PHASE3_COMMIT = "861380788b31c7bc4c0af30dcd853d0050c68337"
TRANSITION_SAMPLE_LIMIT = 60
TEMPORAL_DIR = ROOT / "benchmark" / "temporal"

CASE_TYPE_ORDER = {
    "before_initial_effective": 0,
    "initial_effective_date": 1,
    "document_temporal_exception": 2,
    "ordinary_effective": 3,
    "day_before_amendment": 4,
    "exact_amendment_date": 5,
    "fragment_modification": 6,
    "day_after_amendment": 7,
    "before_addition": 8,
    "exact_addition_date": 9,
    "after_addition": 10,
    "day_before_repeal": 11,
    "exact_repeal_date": 12,
    "after_repeal": 13,
    "multiple_version_history": 14,
    "external_not_applicable": 15,
    "noncanonical_identity_control": 16,
    "not_found_control": 17,
}

MANDATORY_EXCEPTIONS = (
    "LAW_35_2024_ART_42_CL_2_PT_A",
    "LAW_35_2024_ART_42_CL_2_PT_B",
    "LAW_35_2024_ART_43",
    "LAW_35_2024_ART_50",
    "LAW_35_2024_ART_84_CL_1",
    "LAW_36_2024_ART_10_CL_3",
    "LAW_118_2025_ART_7_CL_20_PT_A",
    "ND_168_2024_ART_6_CL_3_PT_M",
    "ND_168_2024_ART_26_CL_4_PT_E",
    "ND_168_2024_ART_27_CL_1_PT_B",
)
MANDATORY_TRANSITION_IDS = (
    "ND_168_2024_ART_3_CL_3_PT_L",
    "ND_168_2024_ART_6_CL_1A",
)


def _scope_type(event: Mapping[str, Any]) -> str:
    scope = event["target"]["scope"]
    if scope.get("point") is not None:
        return "point"
    if scope.get("clause") is not None:
        return "clause"
    return "article"


def _category(events: Sequence[Mapping[str, Any]]) -> str:
    if any(event["target"]["preexistence"] == "new" for event in events):
        return "addition"
    if any(event["operation"] == "repeal" for event in events):
        return "repeal"
    if any(str(event["payload"]["kind"]).startswith("fragment_") for event in events):
        return "fragment modification"
    if any(
        event["operation"] == "replace" or event["payload"]["kind"] == "full_text"
        for event in events
    ):
        return "replacement"
    return "existing modification"


def _transition_groups(events: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str], list[Mapping[str, Any]]] = defaultdict(list)
    for event in events:
        target = event["target"]
        if (
            target["preexistence"] in {"existing", "new"}
            and target["resolution"] in {"resolved", "partial"}
            and target.get("target_provision_id")
        ):
            grouped[(str(target["target_provision_id"]), str(event["effective_from"]))].append(event)

    groups: list[dict[str, Any]] = []
    for (provision_id, effective_date), rows in sorted(grouped.items()):
        ordered = sorted(rows, key=lambda row: row["amendment_id"])
        groups.append(
            {
                "provision_id": provision_id,
                "effective_date": effective_date,
                "events": ordered,
                "category": _category(ordered),
                "source_documents": sorted({str(row["source"]["document_id"]) for row in ordered}),
                "target_document_id": str(ordered[0]["target"]["document_id"]),
                "scope_type": _scope_type(ordered[0]),
                "preexistence": str(ordered[0]["target"]["preexistence"]),
                "operations": sorted({str(row["operation"]) for row in ordered}),
                "payload_kinds": sorted({str(row["payload"]["kind"]) for row in ordered}),
                "resolutions": sorted({str(row["target"]["resolution"]) for row in ordered}),
            }
        )
    return groups


def _select_transition_groups(groups: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    selected: dict[tuple[str, str], dict[str, Any]] = {}

    def include(group: Mapping[str, Any] | None) -> None:
        if group:
            key = (str(group["provision_id"]), str(group["effective_date"]))
            selected.setdefault(key, dict(group))

    def first(predicate: Any) -> Mapping[str, Any] | None:
        return next((group for group in groups if predicate(group)), None)

    for provision_id in MANDATORY_TRANSITION_IDS:
        include(first(lambda group, pid=provision_id: group["provision_id"] == pid))

    required_relations = (
        ("LAW_118_2025", "LAW_35_2024", "existing"),
        ("LAW_118_2025", "LAW_36_2024", "existing"),
        ("ND_238_2026", "ND_168_2024", "existing"),
        ("ND_241_2026", "ND_165_2024", "existing"),
    )
    for source, target, preexistence in required_relations:
        include(
            first(
                lambda group, s=source, t=target, p=preexistence: s in group["source_documents"]
                and group["target_document_id"] == t
                and group["preexistence"] == p
            )
        )

    for source in ("LAW_118_2025", "ND_238_2026", "ND_241_2026"):
        for category in ("addition", "repeal", "fragment modification", "replacement"):
            include(
                first(
                    lambda group, s=source, c=category: s in group["source_documents"]
                    and group["category"] == c
                )
            )

    strata: dict[tuple[Any, ...], Mapping[str, Any]] = {}
    for group in groups:
        key = (
            tuple(group["source_documents"]),
            group["category"],
            group["target_document_id"],
            group["scope_type"],
            tuple(group["operations"]),
            tuple(group["payload_kinds"]),
            tuple(group["resolutions"]),
        )
        strata.setdefault(key, group)
    for group in strata.values():
        include(group)

    by_source: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for group in groups:
        by_source[str(group["source_documents"][0])].append(group)
    sources = sorted(by_source)
    index = 0
    while len(selected) < min(TRANSITION_SAMPLE_LIMIT, len(groups)):
        added = False
        for source in sources:
            rows = by_source[source]
            if index < len(rows):
                before = len(selected)
                include(rows[index])
                added = added or len(selected) > before
                if len(selected) >= TRANSITION_SAMPLE_LIMIT:
                    break
        if not added and all(index >= len(by_source[source]) - 1 for source in sources):
            break
        index += 1

    return sorted(selected.values(), key=lambda group: (group["provision_id"], group["effective_date"]))


def _event_basis(group: Mapping[str, Any]) -> dict[str, Any]:
    events = group["events"]
    spans = [span for event in events for span in event["evidence"]["source_spans"]]
    return {
        "amendment_ids": [event["amendment_id"] for event in events],
        "amendment_effective_date": group["effective_date"],
        "source_document_ids": group["source_documents"],
        "source_provision_ids": sorted({event["source"]["provision_id"] for event in events}),
        "source_pages": sorted({span["page_start"] for span in spans}),
        "source_files": sorted({span["file"] for span in spans}),
        "target_document_id": group["target_document_id"],
        "operations": group["operations"],
        "payload_kinds": group["payload_kinds"],
        "preexistence": group["preexistence"],
        "resolution": group["resolutions"],
    }


def _transition_cases(group: Mapping[str, Any]) -> list[dict[str, Any]]:
    effective = date.fromisoformat(str(group["effective_date"]))
    category = str(group["category"])
    if category == "addition":
        case_types = ("before_addition", "exact_addition_date", "after_addition")
    elif category == "repeal":
        case_types = ("day_before_repeal", "exact_repeal_date", "after_repeal")
    elif category == "fragment modification":
        case_types = ("day_before_amendment", "fragment_modification", "day_after_amendment")
    else:
        case_types = ("day_before_amendment", "exact_amendment_date", "day_after_amendment")
    positions = ("T-1", "T", "T+1")
    basis = _event_basis(group)
    return [
        {
            "provision_id": group["provision_id"],
            "query_date": (effective + timedelta(days=offset)).isoformat(),
            "case_type": case_type,
            "category": category,
            "boundary_position": position,
            "evaluation_mode": "resolver",
            "scored": True,
            "basis": basis,
        }
        for offset, case_type, position in zip((-1, 0, 1), case_types, positions)
    ]


def _initial_cases(canonical: Mapping[str, Mapping[str, Any]]) -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    initial_ids = list(MANDATORY_EXCEPTIONS) + ["LAW_35_2024_ART_1"]
    for provision_id in initial_ids:
        provision = canonical.get(provision_id)
        if not provision:
            raise ValueError(f"mandatory initial-effective provision missing: {provision_id}")
        temporal = provision["temporal"]
        effective = date.fromisoformat(str(temporal["effective_from"]))
        exception = temporal["source"] == "document_effective_exception"
        exact_type = "document_temporal_exception" if exception else "initial_effective_date"
        category = "temporal exception" if exception else "initial effective"
        basis = {
            "amendment_ids": [],
            "amendment_effective_date": effective.isoformat(),
            "source_document_ids": [provision["document_id"]],
            "source_provision_ids": [provision_id],
            "source_pages": sorted({span["page_start"] for span in provision["source_spans"]}),
            "source_files": sorted({span["file"] for span in provision["source_spans"]}),
            "target_document_id": provision["document_id"],
            "operations": ["initial_effective"],
            "payload_kinds": [],
            "preexistence": "canonical",
            "resolution": [temporal["source"]],
        }
        for offset, case_type, position in zip(
            (-1, 0, 1),
            ("before_initial_effective", exact_type, "ordinary_effective"),
            ("D-1", "D", "D+1"),
        ):
            cases.append(
                {
                    "provision_id": provision_id,
                    "query_date": (effective + timedelta(days=offset)).isoformat(),
                    "case_type": case_type,
                    "category": category,
                    "boundary_position": position,
                    "evaluation_mode": "resolver",
                    "scored": True,
                    "basis": basis,
                }
            )
    return cases


def _negative_cases() -> list[dict[str, Any]]:
    return [
        {
            "provision_id": provision_id,
            "query_date": "2026-08-15",
            "case_type": "not_found_control",
            "category": "not found",
            "boundary_position": None,
            "evaluation_mode": "resolver",
            "scored": True,
            "basis": {
                "amendment_ids": [],
                "amendment_effective_date": "9999-12-31",
                "source_document_ids": [],
                "source_provision_ids": [],
                "source_pages": [],
                "source_files": [],
                "target_document_id": None,
                "operations": ["negative_control"],
                "payload_kinds": [],
                "preexistence": "absent",
                "resolution": ["deterministic_not_found_control"],
            },
        }
        for provision_id in ("INVALID_TEMPORAL_PROVISION", "LAW_35_2024_ART_999_CL_999")
    ]


def _integrity_control(event: Mapping[str, Any], case_type: str, category: str) -> dict[str, Any]:
    spans = event["evidence"]["source_spans"]
    return {
        "provision_id": None,
        "query_date": event["effective_from"],
        "case_type": case_type,
        "category": category,
        "boundary_position": None,
        "evaluation_mode": "artifact_integrity",
        "scored": False,
        "control_reference": event["amendment_id"],
        "basis": {
            "amendment_ids": [event["amendment_id"]],
            "amendment_effective_date": event["effective_from"],
            "source_document_ids": [event["source"]["document_id"]],
            "source_provision_ids": [event["source"]["provision_id"]],
            "source_pages": sorted({span["page_start"] for span in spans}),
            "source_files": sorted({span["file"] for span in spans}),
            "target_document_id": event["target"]["document_id"],
            "operations": [event["operation"]],
            "payload_kinds": [event["payload"]["kind"]],
            "preexistence": event["target"]["preexistence"],
            "resolution": [event["target"]["resolution"]],
        },
    }


def _sort_and_identify(cases: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    ordered = sorted(
        (dict(case) for case in cases),
        key=lambda case: (
            str(case.get("provision_id") or f"~{case.get('control_reference', '')}"),
            str(case["basis"]["amendment_effective_date"]),
            CASE_TYPE_ORDER[str(case["case_type"])],
            str(case["query_date"]),
        ),
    )
    for index, case in enumerate(ordered, 1):
        metric_categories = [str(case["category"])]
        if (
            case["basis"]["preexistence"] == "existing"
            and case["category"] in {"replacement", "fragment modification"}
        ):
            metric_categories.append("existing modification")
        case["metric_categories"] = metric_categories
        case["case_id"] = f"TEMP_CASE_{index:06d}"
    return ordered


def _matches_filters(
    case: Mapping[str, Any],
    sources: set[str],
    case_types: set[str],
) -> bool:
    if sources and not sources.intersection(case["basis"]["source_document_ids"]):
        return False
    if not case_types:
        return True
    category_map = {
        "amendment": {"existing modification", "replacement", "fragment modification"},
        "addition": {"addition"},
        "repeal": {"repeal"},
        "temporal-exception": {"temporal exception"},
    }
    return any(case["category"] in category_map[value] for value in case_types)


def build_cases(
    *,
    sources: Sequence[str] = (),
    case_types: Sequence[str] = (),
    root: Path = ROOT,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    canonical_rows = read_jsonl(root / "normalized" / "legal_provisions.jsonl")
    versions = read_jsonl(root / "temporal" / "provision_versions.jsonl")
    events = read_jsonl(root / "temporal" / "amendment_events.jsonl")
    canonical = {str(row["provision_id"]): row for row in canonical_rows}
    groups = _select_transition_groups(_transition_groups(events))
    cases: list[dict[str, Any]] = []
    for group in groups:
        cases.extend(_transition_cases(group))
    cases.extend(_initial_cases(canonical))
    cases.extend(_negative_cases())
    external = next(event for event in events if event["target"]["preexistence"] == "external")
    noncanonical = next(event for event in events if event["target"]["preexistence"] == "noncanonical")
    cases.append(_integrity_control(external, "external_not_applicable", "external integrity"))
    cases.append(_integrity_control(noncanonical, "noncanonical_identity_control", "noncanonical integrity"))
    filtered = [
        case for case in cases if _matches_filters(case, set(sources), set(case_types))
    ]
    identified = _sort_and_identify(filtered)
    oracle = TemporalOracle(canonical_rows, versions, events)
    expected = [oracle.expected_record(case) for case in identified]
    multiple_version_ids = sorted(
        provision_id for provision_id, rows in oracle.versions.items() if len(rows) >= 3
    )
    stats = {
        "cases": len(identified),
        "scored_cases": sum(bool(case["scored"]) for case in identified),
        "integrity_controls": sum(not bool(case["scored"]) for case in identified),
        "transition_groups_sampled": len(groups),
        "case_type_counts": dict(sorted(Counter(case["case_type"] for case in identified).items())),
        "category_counts": dict(sorted(Counter(case["category"] for case in identified).items())),
        "metric_category_counts": dict(
            sorted(
                Counter(category for case in identified for category in case["metric_categories"]).items()
            )
        ),
        "operation_counts": dict(
            sorted(
                Counter(operation for case in identified for operation in case["basis"]["operations"]).items()
            )
        ),
        "source_counts": dict(
            sorted(
                Counter(
                    source
                    for case in identified
                    for source in case["basis"]["source_document_ids"]
                    if source in {"LAW_118_2025", "ND_238_2026", "ND_241_2026"}
                ).items()
            )
        ),
        "multiple_version_provisions": multiple_version_ids,
        "multiple_version_history_available": bool(multiple_version_ids),
    }
    return identified, expected, stats


def _write_jsonl(path: Path, rows: Sequence[Mapping[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def _write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_benchmark(
    cases: Sequence[Mapping[str, Any]],
    expected: Sequence[Mapping[str, Any]],
    stats: Mapping[str, Any],
    *,
    root: Path = ROOT,
) -> dict[str, Any]:
    benchmark_dir = root / "benchmark" / "temporal"
    metadata_dir = root / "metadata"
    cases_path = benchmark_dir / "temporal_cases.jsonl"
    expected_path = benchmark_dir / "temporal_expected.jsonl"
    results_path = benchmark_dir / "temporal_results.jsonl"
    review_path = metadata_dir / "temporal_benchmark_review_required.json"
    report_path = metadata_dir / "temporal_benchmark_report.json"
    manifest_path = metadata_dir / "temporal_benchmark_manifest.json"
    _write_jsonl(cases_path, cases)
    _write_jsonl(expected_path, expected)
    _write_jsonl(results_path, [])
    review = {
        "benchmark_version": BENCHMARK_VERSION,
        "issues": [],
        "summary": {"total": 0, "info": 0, "warning": 0, "error": 0},
    }
    _write_json(review_path, review)
    report = {
        "benchmark_version": BENCHMARK_VERSION,
        "status": "BUILT",
        "oracle_method": ORACLE_METHOD,
        "statistics": dict(stats),
        "metrics": None,
        "boundary_sweep": None,
        "review": review["summary"],
    }
    _write_json(report_path, report)
    (metadata_dir / "temporal_benchmark_report.md").write_text(
        "# Historical Temporal Resolver Benchmark v0.1\n\n"
        f"Status: **BUILT**\n\nCases: {stats['cases']}  \n"
        f"Scored resolver cases: {stats['scored_cases']}  \n"
        f"Artifact-integrity controls: {stats['integrity_controls']}\n\n"
        "Run `python scripts/validate_temporal_benchmark.py` and then "
        "`python scripts/evaluate_temporal_resolver.py`.\n",
        encoding="utf-8",
    )
    manifest = {
        "benchmark_version": BENCHMARK_VERSION,
        "source_phase3_commit": SOURCE_PHASE3_COMMIT,
        "temporal_graph_version": "0.1",
        "oracle_method": ORACLE_METHOD,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "statistics": dict(stats),
        "determinism": {
            "stable_case_ids": True,
            "stable_expected_values": True,
            "stable_counts": True,
        },
        "artifacts": {},
        "status": "BUILT",
    }
    for path in (cases_path, expected_path, results_path, review_path, report_path):
        manifest["artifacts"][path.name] = {
            "records": len(read_jsonl(path)) if path.suffix == ".jsonl" else None,
            "sha256": _sha256(path),
        }
    _write_json(manifest_path, manifest)
    return manifest


def build_and_write(
    *,
    sources: Sequence[str] = (),
    case_types: Sequence[str] = (),
    root: Path = ROOT,
) -> tuple[dict[str, Any], dict[str, Any]]:
    first_cases, first_expected, stats = build_cases(sources=sources, case_types=case_types, root=root)
    second_cases, second_expected, second_stats = build_cases(sources=sources, case_types=case_types, root=root)
    determinism = {
        "stable_case_ids": [row["case_id"] for row in first_cases]
        == [row["case_id"] for row in second_cases],
        "stable_expected_values": first_expected == second_expected,
        "stable_counts": stats == second_stats,
    }
    if not all(determinism.values()):
        raise ValueError(f"benchmark generation is not deterministic: {determinism}")
    manifest = write_benchmark(first_cases, first_expected, stats, root=root)
    manifest["determinism"] = determinism
    _write_json(root / "metadata" / "temporal_benchmark_manifest.json", manifest)
    return manifest, determinism

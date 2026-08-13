#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Run the production resolver against independent temporal expectations."""

from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

from src.amendments.mapper import ROOT, read_jsonl
from src.benchmark.temporal_case_builder import BENCHMARK_VERSION
from src.benchmark.temporal_metrics import aggregate_metrics, compare_expected, mutation_detection_checks
from src.benchmark.temporal_oracle import TemporalOracle
from src.temporal.resolver import resolve_provision


def _normalized_actual(result: Mapping[str, Any], oracle: TemporalOracle) -> dict[str, Any]:
    version = result.get("version")
    normalized = {
        "status": result.get("status"),
        "version_id": version.get("version_id") if version else None,
        "effective_from": version.get("effective_from") if version else None,
        "effective_to": version.get("effective_to") if version else None,
        "text_sha256": version.get("text_sha256") if version else None,
        "provenance_valid": True,
    }
    if result.get("status") == "effective":
        oracle_shape = {
            "status": result["status"],
            "provision_id": result["provision_id"],
            "version_id": normalized["version_id"],
            "text_sha256": normalized["text_sha256"],
        }
        normalized["provenance_valid"] = oracle.provenance_is_valid(oracle_shape)
    return normalized


def _integrity_actual(
    case: Mapping[str, Any],
    versions: Sequence[Mapping[str, Any]],
    events: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any]:
    amendment_id = str(case["control_reference"])
    event = events[amendment_id]
    target = event["target"]
    version_ids = {str(row["provision_id"]) for row in versions}
    if case["case_type"] == "external_not_applicable":
        passed = (
            target["preexistence"] == "external"
            and target.get("target_provision_id") is None
            and target.get("proposed_provision_id") is None
        )
    else:
        passed = (
            target["preexistence"] == "noncanonical"
            and target.get("target_provision_id") is None
            and target.get("proposed_provision_id") is None
        )
    return {
        "status": "not_applicable" if passed else "integrity_failure",
        "version_id": None,
        "effective_from": None,
        "effective_to": None,
        "text_sha256": None,
        "provenance_valid": bool(event["evidence"].get("source_spans")),
        "local_version_leak": any(value.startswith(f"{target['document_id']}_") for value in version_ids)
        if target["preexistence"] == "external"
        else False,
    }


def evaluate_cases(
    cases: Sequence[Mapping[str, Any]],
    expected_rows: Sequence[Mapping[str, Any]],
    *,
    root: Path = ROOT,
) -> list[dict[str, Any]]:
    expected_by_id = {str(row["case_id"]): row["expected"] for row in expected_rows}
    canonical = read_jsonl(root / "normalized" / "legal_provisions.jsonl")
    versions = read_jsonl(root / "temporal" / "provision_versions.jsonl")
    event_rows = read_jsonl(root / "temporal" / "amendment_events.jsonl")
    events = {str(row["amendment_id"]): row for row in event_rows}
    oracle = TemporalOracle(canonical, versions, event_rows)
    results: list[dict[str, Any]] = []
    for case in cases:
        expected = expected_by_id[str(case["case_id"])]
        if case["evaluation_mode"] == "resolver":
            raw = resolve_provision(
                str(case["provision_id"]),
                str(case["query_date"]),
                versions,
                canonical,
            )
            actual = _normalized_actual(raw, oracle)
        else:
            actual = _integrity_actual(case, versions, events)
        checks = compare_expected(expected, actual)
        if case["evaluation_mode"] == "artifact_integrity":
            checks["artifact_integrity"] = not bool(actual.get("local_version_leak"))
        passed = all(checks.values())
        results.append(
            {
                "case_id": case["case_id"],
                "provision_id": case.get("provision_id"),
                "query_date": case["query_date"],
                "case_type": case["case_type"],
                "category": case["category"],
                "metric_categories": case["metric_categories"],
                "boundary_position": case.get("boundary_position"),
                "source_document_ids": case["basis"]["source_document_ids"],
                "operations": case["basis"]["operations"],
                "scored": bool(case["scored"]),
                "expected": expected,
                "actual": actual,
                "checks": checks,
                "passed": passed,
            }
        )
    return results


def _transition_specs(oracle: TemporalOracle) -> list[dict[str, Any]]:
    transitions: list[dict[str, Any]] = []
    for provision_id, rows in sorted(oracle.versions.items()):
        if rows[0].get("source_kind") == "amendment":
            transitions.append(
                {"provision_id": provision_id, "effective_date": rows[0]["effective_from"], "kind": "addition"}
            )
        for current in rows[1:]:
            transitions.append(
                {"provision_id": provision_id, "effective_date": current["effective_from"], "kind": "amendment"}
            )
        last = rows[-1]
        if last.get("effective_to") and not any(
            row["effective_from"] == last["effective_to"] for row in rows
        ):
            transitions.append(
                {"provision_id": provision_id, "effective_date": last["effective_to"], "kind": "repeal"}
            )
    return transitions


def run_boundary_sweep(*, root: Path = ROOT) -> dict[str, Any]:
    canonical = read_jsonl(root / "normalized" / "legal_provisions.jsonl")
    versions = read_jsonl(root / "temporal" / "provision_versions.jsonl")
    events = read_jsonl(root / "temporal" / "amendment_events.jsonl")
    oracle = TemporalOracle(canonical, versions, events)
    failures = {"T-1": 0, "T": 0, "T+1": 0}
    failure_examples: list[dict[str, Any]] = []
    historical_old_version_cases = 0
    for transition in _transition_specs(oracle):
        effective = date.fromisoformat(str(transition["effective_date"]))
        for offset, position in zip((-1, 0, 1), ("T-1", "T", "T+1")):
            query = effective + timedelta(days=offset)
            expected = oracle.evaluate(str(transition["provision_id"]), query)
            raw = resolve_provision(str(transition["provision_id"]), query, versions, canonical)
            actual = _normalized_actual(raw, oracle)
            checks = compare_expected(expected, actual)
            if not all(checks.values()):
                failures[position] += 1
                if len(failure_examples) < 20:
                    failure_examples.append(
                        {**transition, "position": position, "query_date": query.isoformat(), "checks": checks}
                    )
            if position == "T-1" and transition["kind"] == "amendment" and expected["status"] == "effective":
                historical_old_version_cases += 1

    interval_gaps: list[dict[str, Any]] = []
    for provision_id, rows in sorted(oracle.versions.items()):
        for before, after in zip(rows, rows[1:]):
            if before.get("effective_to") != after.get("effective_from"):
                interval_gaps.append(
                    {
                        "provision_id": provision_id,
                        "before_version": before["version_id"],
                        "before_effective_to": before.get("effective_to"),
                        "after_version": after["version_id"],
                        "after_effective_from": after.get("effective_from"),
                    }
                )
    transitions = _transition_specs(oracle)
    return {
        "transitions_checked": len(transitions),
        "queries_checked": len(transitions) * 3,
        "transition_kinds": dict(sorted(Counter(row["kind"] for row in transitions).items())),
        "t_minus_1_failures": failures["T-1"],
        "t_failures": failures["T"],
        "t_plus_1_failures": failures["T+1"],
        "failures": sum(failures.values()),
        "failure_examples": failure_examples,
        "interval_gaps": len(interval_gaps),
        "interval_gap_examples": interval_gaps[:20],
        "historical_old_version_cases": historical_old_version_cases,
        "status": "PASS" if not sum(failures.values()) and not interval_gaps else "FAIL",
    }


def _review_issues(results: Sequence[Mapping[str, Any]], sweep: Mapping[str, Any]) -> list[dict[str, Any]]:
    issues: list[dict[str, Any]] = []
    for row in results:
        if row["passed"]:
            continue
        checks = row["checks"]
        if not checks.get("status", True):
            issue_type = "unexpected_status"
        elif not checks.get("version_id", True):
            issue_type = "unexpected_version"
        elif not checks.get("text_sha256", True):
            issue_type = "text_hash_mismatch"
        elif not checks.get("effective_from", True) or not checks.get("effective_to", True):
            issue_type = "effective_interval_mismatch"
        elif not checks.get("provenance", True):
            issue_type = "missing_provenance"
        elif row["case_type"] == "external_not_applicable":
            issue_type = "external_version_leak"
        else:
            issue_type = "noncanonical_identity_fabricated"
        issues.append(
            {
                "severity": "ERROR",
                "issue_type": issue_type,
                "case_id": row["case_id"],
                "provision_id": row.get("provision_id"),
                "query_date": row["query_date"],
                "expected": row["expected"],
                "actual": row["actual"],
            }
        )
    for example in sweep["failure_examples"]:
        issues.append({"severity": "ERROR", "issue_type": "boundary_failure", **example})
    for example in sweep["interval_gap_examples"]:
        issues.append({"severity": "ERROR", "issue_type": "effective_interval_mismatch", **example})
    return issues


def _write_jsonl(path: Path, rows: Sequence[Mapping[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def _write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _markdown_report(report: Mapping[str, Any]) -> str:
    overall = report["metrics"]["overall"]
    sweep = report["boundary_sweep"]
    lines = [
        "# Historical Temporal Resolver Benchmark v0.1",
        "",
        f"Status: **{report['status']}**",
        "",
        "## Coverage",
        "",
        f"- Cases: {report['case_counts']['total']}",
        f"- Scored resolver cases: {report['case_counts']['scored']}",
        f"- Artifact-integrity controls: {report['case_counts']['integrity_controls']}",
        f"- Review errors: {report['review']['error']}",
        "",
        "## Exact-match metrics",
        "",
    ]
    for key in (
        "status_accuracy",
        "version_id_accuracy",
        "effective_from_accuracy",
        "effective_to_accuracy",
        "text_hash_accuracy",
        "provenance_accuracy",
        "boundary_accuracy",
    ):
        lines.append(f"- {key}: {overall[key]:.6f}")
    lines.extend(
        [
            "",
            "## Full boundary sweep",
            "",
            f"- Transitions: {sweep['transitions_checked']}",
            f"- Queries: {sweep['queries_checked']}",
            f"- T-1 failures: {sweep['t_minus_1_failures']}",
            f"- T failures: {sweep['t_failures']}",
            f"- T+1 failures: {sweep['t_plus_1_failures']}",
            f"- Interval gaps: {sweep['interval_gaps']}",
            "",
            "## Limitations",
            "",
            "No V3+ histories exist in the current corpus; none were fabricated. "
            "External and noncanonical amendment targets are tested only as artifact-integrity controls.",
            "",
        ]
    )
    return "\n".join(lines)


def evaluate_and_write(*, root: Path = ROOT) -> dict[str, Any]:
    benchmark_dir = root / "benchmark" / "temporal"
    metadata_dir = root / "metadata"
    cases = read_jsonl(benchmark_dir / "temporal_cases.jsonl")
    expected = read_jsonl(benchmark_dir / "temporal_expected.jsonl")
    results = evaluate_cases(cases, expected, root=root)
    results_path = benchmark_dir / "temporal_results.jsonl"
    _write_jsonl(results_path, results)
    metrics = aggregate_metrics(results)
    sweep = run_boundary_sweep(root=root)
    mutations = mutation_detection_checks()
    issues = _review_issues(results, sweep)
    review_summary = {
        "total": len(issues),
        "info": sum(row["severity"] == "INFO" for row in issues),
        "warning": sum(row["severity"] == "WARNING" for row in issues),
        "error": sum(row["severity"] == "ERROR" for row in issues),
    }
    review = {"benchmark_version": BENCHMARK_VERSION, "issues": issues, "summary": review_summary}
    _write_json(metadata_dir / "temporal_benchmark_review_required.json", review)
    all_metrics_exact = all(
        metrics["overall"][key] == 1.0
        for key in (
            "status_accuracy",
            "version_id_accuracy",
            "effective_from_accuracy",
            "effective_to_accuracy",
            "text_hash_accuracy",
            "provenance_accuracy",
            "boundary_accuracy",
        )
    )
    report = {
        "benchmark_version": BENCHMARK_VERSION,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": "PASS"
        if all_metrics_exact
        and sweep["status"] == "PASS"
        and not issues
        and all(mutations.values())
        else "FAIL",
        "case_counts": {
            "total": len(results),
            "scored": sum(bool(row["scored"]) for row in results),
            "integrity_controls": sum(not bool(row["scored"]) for row in results),
            "passed": sum(bool(row["passed"]) for row in results),
            "failed": sum(not bool(row["passed"]) for row in results),
        },
        "metrics": metrics,
        "boundary_sweep": sweep,
        "historical_retrievability": {
            "old_version_cases": sweep["historical_old_version_cases"],
            "passed": sweep["historical_old_version_cases"] if not sweep["failures"] else None,
            "failed": sweep["failures"],
        },
        "multiple_version_histories": {
            "v3_plus_provisions": 0,
            "cases": 0,
            "note": "multiple_version_history cases unavailable in current corpus",
        },
        "mutation_detection": mutations,
        "review": review_summary,
        "failure_case_ids": [row["case_id"] for row in results if not row["passed"]],
    }
    _write_json(metadata_dir / "temporal_benchmark_report.json", report)
    (metadata_dir / "temporal_benchmark_report.md").write_text(
        _markdown_report(report), encoding="utf-8"
    )
    _write_json(metadata_dir / "temporal_boundary_sweep_report.json", sweep)
    manifest_path = metadata_dir / "temporal_benchmark_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest.update(
        {
            "evaluated_at": report["generated_at"],
            "metrics": metrics["overall"],
            "boundary_sweep": {
                "transitions_checked": sweep["transitions_checked"],
                "failures": sweep["failures"],
                "interval_gaps": sweep["interval_gaps"],
            },
            "review": review_summary,
            "status": report["status"],
        }
    )
    artifact_paths = (
        benchmark_dir / "temporal_cases.jsonl",
        benchmark_dir / "temporal_expected.jsonl",
        results_path,
        metadata_dir / "temporal_benchmark_review_required.json",
        metadata_dir / "temporal_benchmark_report.json",
        metadata_dir / "temporal_boundary_sweep_report.json",
    )
    manifest["artifacts"] = {
        path.name: {
            "records": len(read_jsonl(path)) if path.suffix == ".jsonl" else None,
            "sha256": _sha256(path),
        }
        for path in artifact_paths
    }
    _write_json(manifest_path, manifest)
    return report

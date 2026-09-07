"""Audit and reconciliation reporting for ViTrafficLawBench.

The report is derived from the case artifacts on disk.  Semantic checks live
here so a mutated case, citation, or split arithmetic error is visible before
the benchmark can be released for human review.
"""

from collections import Counter
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from .models import ViTrafficLawCase

ROOT = Path(__file__).resolve().parents[3]

CANONICAL_VEHICLES = {"car", "motorcycle", "moped"}
CANONICAL_ACTORS = {"driver", "motorcycle_rider", "passenger", "pedestrian"}
STALE_LEGAL_REFERENCES = ("238/2025", "ND_238_2025", "2025/NĐ-CP")
DOCUMENT_DISPLAY_MAPPING = {
    "ND_168_2024": "Nghị định 168/2024/NĐ-CP",
    "ND_238_2026": "Nghị định 238/2026/NĐ-CP",
}


class BenchmarkAuditor:
    """Compute semantic coverage, provenance, and arithmetic invariants."""

    def __init__(self, base_dir: Optional[str] = None):
        self.base_dir = Path(base_dir) if base_dir else ROOT
        self._load_reference_data()

    def _load_reference_data(self) -> None:
        ontology_file = self.base_dir / "ontology" / "violation_concepts.jsonl"
        self.concepts = [json.loads(line) for line in ontology_file.read_text(encoding="utf-8").splitlines() if line.strip()]
        self.concept_map = {c["violation_id"]: c for c in self.concepts}
        self.rule_map: Dict[str, Dict[str, Any]] = {}
        rules_file = self.base_dir / "rules" / "penalty_rule_versions.jsonl"
        for line in rules_file.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                self.rule_map[row["rule_id"]] = row
        p6_file = self.base_dir / "metadata" / "violation_rule_gold.json"
        p6_rows = json.loads(p6_file.read_text(encoding="utf-8")).get("cases", [])
        self.p6_gold = {row["case_id"]: row for row in p6_rows}

    @staticmethod
    def _canonical_vehicle(value: Any) -> str:
        if value in CANONICAL_VEHICLES:
            return str(value)
        if value == "no_primary_vehicle":
            return value
        if value in (None, "", "null", "not_applicable"):
            return "not_applicable"
        return "other"

    @staticmethod
    def _canonical_actor(value: Any) -> str:
        if value in CANONICAL_ACTORS:
            return str(value)
        if value in (None, "", "null", "not_applicable"):
            return "not_applicable"
        return "other"

    def _infer_case_concepts(self, case: ViTrafficLawCase) -> Set[str]:
        """Infer intended concepts for negative/abstention diagnostic cases."""
        result = set(v for v in case.expected.violation_ids if v in self.concept_map)
        hint = str(case.structured_facts.get("concept_hint", "")).lower()
        for concept_id in self.concept_map:
            if concept_id.lower() in hint:
                result.add(concept_id)
        short_hint_map = {
            "child_restraint": "VIO_CHILD_RESTRAINT_NONCOMPLIANCE",
            "speed_exceed_limit": "VIO_SPEED_EXCEED_LIMIT",
        }
        for token, concept_id in short_hint_map.items():
            if token in hint:
                result.add(concept_id)

        source_key = case.case_id.removeprefix("CASE_SRC_GOLD_")
        if source_key in self.p6_gold:
            result.add(self.p6_gold[source_key]["violation_concept_id"])

        tags = {tag.lower() for tag in case.diagnostic_tags}
        case_id = case.case_id.lower()
        # Only use diagnostic tokens when the case has no explicit concept
        # hint.  ``family_speed`` is not sufficient: several distinct concepts
        # live in that family.
        if not result and not hint:
            if "speed_boundary" in tags or case_id.startswith("case_temp_speed") or case_id.startswith("case_thresh_") or case_id.startswith("case_missing_speed"):
                result.add("VIO_SPEED_EXCEED_LIMIT")
            if "child_restraint" in tags:
                result.add("VIO_CHILD_RESTRAINT_NONCOMPLIANCE")
            if "wrong_lane" in tags:
                result.add("VIO_WRONG_LANE")
            if "wrong_direction" in tags:
                result.add("VIO_WRONG_DIRECTION")
        return result

    def _primary_family(self, case: ViTrafficLawCase) -> str:
        tagged = [tag.removeprefix("family_") for tag in case.diagnostic_tags if tag.startswith("family_")]
        if tagged:
            return tagged[0]
        # ``_infer_case_concepts`` returns a set because coverage is
        # intentionally order-independent.  Sort it here so the fallback
        # family assignment for multi-violation rows is reproducible across
        # Python processes (set iteration order is hash-seed dependent).
        for concept_id in sorted(self._infer_case_concepts(case)):
            family = self.concept_map.get(concept_id, {}).get("family")
            if family:
                return family
        return "unclassified"

    def _audit_speed_points(self, cases: List[ViTrafficLawCase]) -> Dict[str, Any]:
        expected_points = {
            "car": {"T1": 0, "T2": 2, "T3": 4, "T4": 6},
            "motorcycle": {"T1": 0, "T2": 0, "T3": 4},
        }
        expected_point_rules = {
            ("car", "T2"): "RULE_PT_ND168_ART6_CL16_PT_A",
            ("car", "T3"): "RULE_PT_ND168_ART6_CL16_PT_B",
            ("car", "T4"): "RULE_PT_ND168_ART6_CL16_PT_C",
            ("motorcycle", "T3"): "RULE_PT_ND168_ART7_CL13_PT_B",
        }
        assertions: List[Dict[str, Any]] = []
        mismatches: List[Dict[str, Any]] = []
        for case in cases:
            for sanction in case.expected.sanctions:
                if sanction.violation_id != "VIO_SPEED_EXCEED_LIMIT":
                    continue
                vehicle = case.structured_facts.get("vehicle_type")
                excess = case.derived_facts.get("speed_excess")
                if excess is None:
                    speed = case.structured_facts.get("vehicle_speed")
                    limit = case.structured_facts.get("speed_limit")
                    if isinstance(speed, (int, float)) and isinstance(limit, (int, float)):
                        excess = speed - limit
                tier = None
                if isinstance(excess, (int, float)):
                    if vehicle == "car":
                        tier = "T1" if 5 <= excess < 10 else "T2" if 10 <= excess <= 20 else "T3" if 20 < excess <= 35 else "T4" if excess > 35 else None
                    elif vehicle == "motorcycle":
                        tier = "T1" if 5 <= excess < 10 else "T2" if 10 <= excess <= 20 else "T3" if excess > 20 else None
                if tier is None or vehicle not in expected_points:
                    continue
                expected = expected_points[vehicle][tier]
                expected_rule = expected_point_rules.get((vehicle, tier))
                row = {
                    "case_id": case.case_id,
                    "vehicle_type": vehicle,
                    "tier": tier,
                    "speed_excess": excess,
                    "expected_points": expected,
                    "actual_points": sanction.license_points.deduct,
                    "expected_point_rule_id": expected_rule,
                    "actual_point_rule_id": sanction.license_points.rule_id,
                }
                assertions.append(row)
                if sanction.license_points.deduct != expected or sanction.license_points.rule_id != expected_rule:
                    mismatches.append(row)
                if vehicle == "car" and tier == "T3":
                    if sanction.fine.min != 6_000_000 or sanction.fine.max != 8_000_000:
                        mismatches.append({**row, "error": "car T3 fine must be 6m-8m"})
                    if sanction.legal_basis.sanction != ["ND_168_2024_ART_6_CL_6_PT_A"]:
                        mismatches.append({**row, "error": "car T3 sanction provision mismatch"})
        return {"expected_points": expected_points, "assertion_count": len(assertions), "assertions": assertions, "mismatches": mismatches, "status": "PASS" if not mismatches else "FAIL"}

    def _audit_child_restraint(self, cases: List[ViTrafficLawCase]) -> Dict[str, Any]:
        threshold = "2026-08-15"
        audited = 0
        mismatches: List[Dict[str, Any]] = []
        for case in cases:
            if "VIO_CHILD_RESTRAINT_NONCOMPLIANCE" not in self._infer_case_concepts(case):
                continue
            for sanction in case.expected.sanctions:
                if sanction.violation_id != "VIO_CHILD_RESTRAINT_NONCOMPLIANCE":
                    continue
                audited += 1
                provisions = sanction.legal_basis.sanction
                if case.event_date < threshold:
                    expected = "ND_168_2024_ART_6_CL_3_PT_M"
                    valid = provisions == [expected]
                else:
                    expected = "ND_238_2026_ART_2_CL_1 or ND_238_2026_ART_2_CL_2"
                    valid = bool(provisions) and provisions[0].startswith("ND_238_2026_ART_2_CL_")
                if not valid or any("PT_H" in p for p in provisions):
                    mismatches.append({"case_id": case.case_id, "expected": expected, "actual": provisions})
        return {"effective_date": threshold, "audited_sanctions": audited, "expected_nd168_provision": "ND_168_2024_ART_6_CL_3_PT_M", "mismatches": mismatches, "status": "PASS" if not mismatches else "FAIL"}

    def _audit_source_gold(self, source_gold: List[ViTrafficLawCase]) -> Dict[str, Any]:
        mismatches: List[Dict[str, Any]] = []
        p6_count = 0
        expansion_count = 0
        for case in source_gold:
            source_key = case.case_id.removeprefix("CASE_SRC_GOLD_")
            source = self.p6_gold.get(source_key)
            if source is not None:
                p6_count += 1
                expected_status = {"MATCHED": "violation", "NOT_MATCHED": "no_violation", "INSUFFICIENT_FACTS": "insufficient_facts"}.get(source.get("expected_status"), source.get("expected_status"))
                checks = [case.event_date == source.get("on_date"), case.expected.status == expected_status]
                if source.get("expected_status") == "NOT_MATCHED":
                    checks.append(not case.expected.violation_ids and not case.expected.sanctions)
                elif source.get("expected_status") == "INSUFFICIENT_FACTS":
                    checks.append(bool(case.expected.missing_facts) and not case.expected.sanctions)
                elif not case.expected.sanctions:
                    checks.append(False)
                else:
                    sanction = case.expected.sanctions[0]
                    checks.extend([
                        sanction.rule_id == source.get("expected_rule_id"),
                        sanction.fine.min == source.get("expected_fine_min"),
                        sanction.fine.max == source.get("expected_fine_max"),
                        sanction.license_points.deduct == (source.get("expected_license_points") or 0),
                        sanction.legal_basis.sanction == ([source["expected_provision_id"]] if source.get("expected_provision_id") else []),
                        sanction.license_points.rule_id == (source.get("expected_point_rule_id") or source.get("expected_point_rule_source")),
                    ])
                if not all(checks):
                    mismatches.append({"case_id": case.case_id, "kind": "phase6_source_gold"})
            else:
                expansion_count += 1
                if len(case.expected.violation_ids) != 1 or not case.expected.sanctions:
                    mismatches.append({"case_id": case.case_id, "kind": "coverage_expansion_shape"})
                    continue
                concept_id = case.expected.violation_ids[0]
                rule = next((r for r in self.rule_map.values() if r.get("violation_id") == concept_id), None)
                sanction = case.expected.sanctions[0]
                if rule is None or sanction.rule_id != rule.get("rule_id") or sanction.rule_version_id != rule.get("rule_version_id"):
                    mismatches.append({"case_id": case.case_id, "kind": "coverage_expansion_rule"})
        return {"total": len(source_gold), "phase6_grounded": p6_count, "coverage_expansion": expansion_count, "mismatches": mismatches, "status": "PASS" if len(source_gold) == p6_count + expansion_count and not mismatches else "FAIL"}

    def _scan_stale_references(self) -> Dict[str, Any]:
        paths: List[Path] = []
        benchmark_root = self.base_dir / "benchmark" / "vitrafficlaw"
        metadata_root = self.base_dir / "metadata"
        if benchmark_root.exists():
            paths.extend(p for p in benchmark_root.rglob("*") if p.is_file())
        if metadata_root.exists():
            paths.extend(p for p in metadata_root.glob("vitrafficlaw_*") if p.is_file())
        findings = []
        for path in paths:
            # The generated audit report necessarily names the forbidden
            # markers in its diagnostic contract; do not flag that declaration
            # as a stale legal citation.
            if path.name in {"vitrafficlaw_benchmark_report.json", "vitrafficlaw_benchmark_report.md", "vitrafficlaw_benchmark_manifest.json", "vitrafficlaw_benchmark_review_required.json"}:
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            for marker in STALE_LEGAL_REFERENCES:
                if marker in text:
                    findings.append({"path": str(path.relative_to(self.base_dir)), "marker": marker})
        return {"forbidden_reference_patterns_checked": len(STALE_LEGAL_REFERENCES), "effective_date": "2026-08-15", "findings": findings, "status": "PASS" if not findings else "FAIL"}

    def _diagnostic_consistency(self, all_cases: List[ViTrafficLawCase]) -> Dict[str, Any]:
        definitions = {
            "temporal_pairs": ("temporal_pairs.jsonl", {"temporal_pair", "temporal_triplet"}),
            "threshold_pairs": ("threshold_pairs.jsonl", {"threshold_boundary"}),
            "missing_fact_pairs": ("missing_fact_pairs.jsonl", {"missing_fact_pair", "missing_fact_case"}),
            "confusion_pairs": ("confusion_pairs.jsonl", {"confusion_pair"}),
            "multi_violation_cases": ("multi_violation_cases.jsonl", {"multi_violation"}),
        }
        case_map = {c.case_id: c for c in all_cases}
        details = {}
        mismatches = []
        diagnostics_dir = self.base_dir / "benchmark" / "vitrafficlaw" / "diagnostics"
        for name, (filename, tags) in definitions.items():
            path = diagnostics_dir / filename
            expected_ids = {json.loads(line)["case_id"] for line in path.read_text(encoding="utf-8").splitlines() if line.strip()} if path.exists() else set()
            tagged_ids = {c.case_id for c in all_cases if any(tag in c.diagnostic_tags for tag in tags)}
            missing = sorted(expected_ids - tagged_ids)
            unexpected = sorted(tagged_ids - expected_ids)
            if missing or unexpected:
                mismatches.append({"subset": name, "missing": missing, "unexpected": unexpected})
            status_counts = Counter(case_map[cid].expected.status for cid in expected_ids if cid in case_map)
            details[name] = {"count": len(expected_ids), "status_counts": dict(status_counts), "missing": missing, "unexpected": unexpected}
        return {"subsets": details, "mismatches": mismatches, "status": "PASS" if not mismatches else "FAIL"}

    def audit_benchmark(self, candidates: List[ViTrafficLawCase], source_gold: List[ViTrafficLawCase], human_gold: List[ViTrafficLawCase], review_queue: List[ViTrafficLawCase]) -> Dict[str, Any]:
        all_cases = candidates + source_gold + human_gold
        total_count = len(all_cases)
        origins = dict(Counter(c.case_origin for c in all_cases))
        statuses = dict(Counter(c.expected.status for c in all_cases))

        concept_rows = {
            c["violation_id"]: {"violation_id": c["violation_id"], "canonical_name_vi": c.get("canonical_name_vi"), "positive": 0, "negative": 0, "insufficient_facts": 0, "source_gold": 0}
            for c in self.concepts
        }
        for case in all_cases:
            for concept_id in self._infer_case_concepts(case):
                if concept_id not in concept_rows:
                    continue
                status = case.expected.status
                if status in ("violation", "multiple_violations"):
                    concept_rows[concept_id]["positive"] += 1
                elif status == "no_violation":
                    concept_rows[concept_id]["negative"] += 1
                elif status == "insufficient_facts":
                    concept_rows[concept_id]["insufficient_facts"] += 1
                if case.case_origin == "source_derived_gold":
                    concept_rows[concept_id]["source_gold"] += 1
        covered = [row for row in concept_rows.values() if row["positive"] > 0]
        category_exceptions = [
            {"violation_id": row["violation_id"], "missing_categories": [key for key in ("positive", "negative", "insufficient_facts", "source_gold") if row[key] == 0]}
            for row in concept_rows.values()
            if any(row[key] == 0 for key in ("positive", "negative", "insufficient_facts", "source_gold"))
        ]

        family_stats = {c["family"]: {"family": c["family"], "concepts_count": 0, "cases_count": 0, "source_gold_count": 0, "diagnostic_cases_count": 0} for c in self.concepts}
        for c in self.concepts:
            family_stats[c["family"]]["concepts_count"] += 1
        for case in all_cases:
            family = self._primary_family(case)
            family_stats.setdefault(family, {"family": family, "concepts_count": 0, "cases_count": 0, "source_gold_count": 0, "diagnostic_cases_count": 0})
            family_stats[family]["cases_count"] += 1
            if case.case_origin == "source_derived_gold":
                family_stats[family]["source_gold_count"] += 1
            if case.diagnostic_tags or case.minimal_pair_group_id:
                family_stats[family]["diagnostic_cases_count"] += 1

        vehicles = Counter(self._canonical_vehicle(c.structured_facts.get("vehicle_type")) for c in all_cases)
        actors = Counter(self._canonical_actor(c.structured_facts.get("actor_type")) for c in all_cases)
        temporal_cases = [c for c in all_cases if "temporal_pair" in c.diagnostic_tags or "temporal_triplet" in c.diagnostic_tags]
        threshold_cases = [c for c in all_cases if "threshold_boundary" in c.diagnostic_tags]
        missing_fact_cases = [c for c in all_cases if c.expected.status == "insufficient_facts"]
        negative_cases = [c for c in all_cases if c.expected.status == "no_violation"]
        confusion_cases = [c for c in all_cases if "confusion_pair" in c.diagnostic_tags]
        multi_violation_cases = [c for c in all_cases if c.expected.status == "multiple_violations"]

        invariants = {
            "origin_sum_equals_total": sum(origins.values()) == total_count,
            "status_sum_equals_total": sum(statuses.values()) == total_count,
            "family_total_sum_equals_total": sum(row["cases_count"] for row in family_stats.values()) == total_count,
            "family_source_gold_sum_equals_source_gold": sum(row["source_gold_count"] for row in family_stats.values()) == len(source_gold),
        }
        arithmetic = {
            "origin_sum": sum(origins.values()), "status_sum": sum(statuses.values()),
            "family_total_sum": sum(row["cases_count"] for row in family_stats.values()),
            "family_source_gold_sum": sum(row["source_gold_count"] for row in family_stats.values()),
            "expected_total": total_count, "expected_source_gold": len(source_gold),
            "invariants": invariants, "status": "PASS" if all(invariants.values()) else "FAIL",
        }
        speed_audit = self._audit_speed_points(all_cases)
        child_audit = self._audit_child_restraint(all_cases)
        source_audit = self._audit_source_gold(source_gold)
        stale_scan = self._scan_stale_references()
        diagnostic_consistency = self._diagnostic_consistency(all_cases)
        sections = (arithmetic, speed_audit, child_audit, source_audit, stale_scan, diagnostic_consistency)
        audit_status = "PASS" if all(section["status"] == "PASS" for section in sections) else "FAIL"

        return {
            "benchmark_name": "ViTrafficLawBench", "benchmark_version": "0.3-candidate", "total_cases": total_count,
            "origin_distribution": origins, "status_distribution": statuses,
            "ontology_coverage": {"total_canonical_concepts": len(self.concepts), "covered_concepts": len(covered), "missing_concepts": [c["violation_id"] for c in self.concepts if concept_rows[c["violation_id"]]["positive"] == 0], "coverage_pct": round(len(covered) / len(self.concepts) * 100, 2)},
            "concept_category_coverage": list(concept_rows.values()), "concept_category_exceptions": category_exceptions,
            "family_coverage": list(family_stats.values()), "family_coverage_semantics": "additive primary-family assignment; multi-family cases use their first declared family tag",
            "vehicle_coverage": dict(vehicles), "vehicle_coverage_categories": ["car", "motorcycle", "moped", "not_applicable", "no_primary_vehicle", "other"],
            "actor_coverage": dict(actors), "actor_coverage_categories": ["driver", "motorcycle_rider", "passenger", "pedestrian", "not_applicable", "other"],
            "diagnostic_summary": {"temporal_cases": len(temporal_cases), "threshold_cases": len(threshold_cases), "missing_fact_cases": len(missing_fact_cases), "negative_cases": len(negative_cases), "confusion_cases": len(confusion_cases), "multi_violation_cases": len(multi_violation_cases)},
            "diagnostic_subsets": diagnostic_consistency,
            "source_derived_gold_count": len(source_gold), "source_gold_audit": source_audit,
            "speed_point_audit": speed_audit, "child_restraint_audit": child_audit,
            "stale_legal_reference_scan": stale_scan, "document_display_mapping": DOCUMENT_DISPLAY_MAPPING,
            "arithmetic_reconciliation": arithmetic, "human_reviewed_gold_count": len(human_gold), "review_queue_count": len(review_queue),
            "audit_status": audit_status,
            "readiness": {"AUDIT_OVERRIDE": False, "READY_FOR_BENCHMARK_HUMAN_REVIEW": audit_status == "PASS" and len(human_gold) == 0, "FINAL_BENCHMARK_FROZEN": False},
        }

    def generate_markdown_report(self, report: Dict[str, Any]) -> str:
        lines = [
            "# ViTrafficLawBench v0.3 Candidate Benchmark Audit Report", "",
            "## 1. Summary Metrics", f"- **Audit status**: `{report['audit_status']}`", f"- **Total cases**: {report['total_cases']}",
            f"- **Generated candidates (Layer A)**: {report['origin_distribution'].get('generated_candidate', 0)}", f"- **Source-derived Gold (Layer B)**: {report['source_derived_gold_count']}", f"- **Human-reviewed Gold (Layer C)**: {report['human_reviewed_gold_count']} (no human review started)", f"- **Review queue**: {report['review_queue_count']}", "",
            "## 2. Status Distribution", "| Status | Count | Percentage |", "| :--- | ---: | ---: |",
        ]
        total = report["total_cases"] or 1
        for status, count in report["status_distribution"].items():
            lines.append(f"| `{status}` | {count} | {round(count / total * 100, 2)}% |")
        lines.extend([
            "", "## 3. Ontology and Category Coverage", f"- **Concept coverage**: {report['ontology_coverage']['covered_concepts']}/{report['ontology_coverage']['total_canonical_concepts']} ({report['ontology_coverage']['coverage_pct']}%)", "- Category counts are reported per concept; exceptions are explicit and no claim is made that every concept has every category.",
            "", "## 4. Family Coverage (additive primary-family assignment)", "| Family | Concepts | Total Cases | Source Gold | Diagnostics |", "| :--- | ---: | ---: | ---: | ---: |",
        ])
        for row in report["family_coverage"]:
            lines.append(f"| `{row['family']}` | {row['concepts_count']} | {row['cases_count']} | {row['source_gold_count']} | {row['diagnostic_cases_count']} |")
        lines.extend([
            "", "## 5. Actor and Vehicle Coverage", f"- **Actors**: {report['actor_coverage']}", f"- **Vehicles**: {report['vehicle_coverage']}", "- Pedestrian cases are audited separately from vehicle context; `not_applicable` is valid for a pedestrian-only concept.",
            "", "## 6. Legal Semantic Audits", f"- **Car speed Tier 3**: {report['speed_point_audit']['status']} (20 < excess <= 35 => 6m–8m, 4 points, Art. 6(6)(a), point source Art. 6(16)(b))", f"- **Child restraint citation**: {report['child_restraint_audit']['status']} (NĐ168 point m; NĐ238 effective {report['child_restraint_audit']['effective_date']})", f"- **Source Gold provenance**: {report['source_gold_audit']['status']} ({report['source_gold_audit']['total']} audited)", f"- **Legacy document-reference scan**: {report['stale_legal_reference_scan']['status']}",
            "", "## 7. Diagnostics and Arithmetic", f"- **Diagnostic subsets**: {report['diagnostic_subsets']['status']}", f"- **Arithmetic reconciliation**: {report['arithmetic_reconciliation']['status']}", f"- **Readiness**: `{report['readiness']['READY_FOR_BENCHMARK_HUMAN_REVIEW']}` (audit override `{report['readiness']['AUDIT_OVERRIDE']}`; final frozen `{report['readiness']['FINAL_BENCHMARK_FROZEN']}`)",
        ])
        return "\n".join(lines)

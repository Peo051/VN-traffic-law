"""Benchmark auditor and reporting engine for ViTrafficLawBench v0.1.

Computes coverage across 44 concepts, 15 families, vehicle scopes, status distributions,
diagnostic subsets, and serializes comprehensive JSON and Markdown audit reports.
"""

from collections import Counter
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

from .models import ViTrafficLawCase

ROOT = Path(__file__).resolve().parents[3]


class BenchmarkAuditor:
    """Audits ViTrafficLawBench dataset metrics and generates reporting artifacts."""

    def __init__(self, base_dir: Optional[str] = None):
        self.base_dir = Path(base_dir) if base_dir else ROOT
        self._load_reference_data()

    def _load_reference_data(self):
        ontology_file = self.base_dir / "ontology" / "violation_concepts.jsonl"
        self.concepts = [json.loads(line) for line in ontology_file.read_text(encoding="utf-8").splitlines() if line.strip()]
        self.concept_map = {c["violation_id"]: c for c in self.concepts}

    def audit_benchmark(
        self,
        candidates: List[ViTrafficLawCase],
        source_gold: List[ViTrafficLawCase],
        human_gold: List[ViTrafficLawCase],
        review_queue: List[ViTrafficLawCase],
    ) -> Dict[str, Any]:
        """Performs full statistical audit across all benchmark layers."""
        all_cases = candidates + source_gold + human_gold
        total_count = len(all_cases)

        # 1. Origins
        origins = dict(Counter(c.case_origin for c in all_cases))

        # 2. Statuses
        statuses = dict(Counter(c.expected.status for c in all_cases))

        # 3. 44-concept coverage
        concept_case_counts = Counter()
        concept_gold_counts = Counter()
        for c in all_cases:
            for v_id in c.expected.violation_ids:
                concept_case_counts[v_id] += 1
        for c in source_gold:
            for v_id in c.expected.violation_ids:
                concept_gold_counts[v_id] += 1

        covered_concepts = [c_id for c_id in self.concept_map if concept_case_counts[c_id] > 0]
        missing_concepts = [c_id for c_id in self.concept_map if concept_case_counts[c_id] == 0]

        # 4. Family coverage
        family_stats: Dict[str, Dict[str, Any]] = {}
        for c_info in self.concepts:
            fam = c_info["family"]
            if fam not in family_stats:
                family_stats[fam] = {
                    "family": fam,
                    "concepts_count": 0,
                    "cases_count": 0,
                    "source_gold_count": 0,
                    "diagnostic_cases_count": 0,
                }
            family_stats[fam]["concepts_count"] += 1

        for c in all_cases:
            for v_id in c.expected.violation_ids:
                fam = self.concept_map.get(v_id, {}).get("family", "general")
                if fam in family_stats:
                    family_stats[fam]["cases_count"] += 1
            if c.diagnostic_tags and not c.expected.violation_ids:
                # Negative cases
                for tag in c.diagnostic_tags:
                    if tag.startswith("family_"):
                        fam = tag.replace("family_", "")
                        if fam in family_stats:
                            family_stats[fam]["cases_count"] += 1

        for c in source_gold:
            for v_id in c.expected.violation_ids:
                fam = self.concept_map.get(v_id, {}).get("family", "general")
                if fam in family_stats:
                    family_stats[fam]["source_gold_count"] += 1

        for c in all_cases:
            if c.minimal_pair_group_id or any("multi_violation" in t for t in c.diagnostic_tags):
                for v_id in c.expected.violation_ids:
                    fam = self.concept_map.get(v_id, {}).get("family", "general")
                    if fam in family_stats:
                        family_stats[fam]["diagnostic_cases_count"] += 1

        # 5. Vehicle coverage
        vehicles = dict(Counter(c.structured_facts.get("vehicle_type", "unknown") for c in all_cases))

        # 6. Diagnostic counts
        temporal_cases = [c for c in all_cases if "temporal_pair" in c.diagnostic_tags or "temporal_triplet" in c.diagnostic_tags]
        threshold_cases = [c for c in all_cases if "threshold_boundary" in c.diagnostic_tags]
        missing_fact_cases = [c for c in all_cases if c.expected.status == "insufficient_facts"]
        negative_cases = [c for c in all_cases if c.expected.status == "no_violation"]
        confusion_cases = [c for c in all_cases if "confusion_pair" in c.diagnostic_tags]
        multi_violation_cases = [c for c in all_cases if c.expected.status == "multiple_violations"]

        report = {
            "benchmark_name": "ViTrafficLawBench",
            "benchmark_version": "0.1",
            "total_cases": total_count,
            "origin_distribution": origins,
            "status_distribution": statuses,
            "ontology_coverage": {
                "total_canonical_concepts": len(self.concepts),
                "covered_concepts": len(covered_concepts),
                "missing_concepts": missing_concepts,
                "coverage_pct": round(len(covered_concepts) / len(self.concepts) * 100, 2),
            },
            "family_coverage": list(family_stats.values()),
            "vehicle_coverage": vehicles,
            "diagnostic_summary": {
                "temporal_cases": len(temporal_cases),
                "threshold_cases": len(threshold_cases),
                "missing_fact_cases": len(missing_fact_cases),
                "negative_cases": len(negative_cases),
                "confusion_cases": len(confusion_cases),
                "multi_violation_cases": len(multi_violation_cases),
            },
            "source_derived_gold_count": len(source_gold),
            "human_reviewed_gold_count": len(human_gold),
            "review_queue_count": len(review_queue),
        }

        return report

    def generate_markdown_report(self, report: Dict[str, Any]) -> str:
        """Generates readable GitHub Flavored Markdown report."""
        lines = [
            "# ViTrafficLawBench v0.1 Diagnostic Benchmark Audit Report",
            "",
            "## 1. Summary Metrics",
            f"- **Total Cases**: {report['total_cases']}",
            f"- **Generated Candidates (Layer A)**: {report['origin_distribution'].get('generated_candidate', 0)}",
            f"- **Source-Derived Gold (Layer B)**: {report['source_derived_gold_count']}",
            f"- **Human-Reviewed Gold (Layer C)**: {report['human_reviewed_gold_count']} *(0 initially, strictly non-fabricated)*",
            f"- **Review Queue**: {report['review_queue_count']}",
            "",
            "## 2. Status Distribution",
            "| Status | Count | Percentage |",
            "| :--- | :---: | :---: |",
        ]
        tot = report["total_cases"] or 1
        for st, cnt in report["status_distribution"].items():
            pct = round(cnt / tot * 100, 2)
            lines.append(f"| `{st}` | {cnt} | {pct}% |")

        lines.extend([
            "",
            "## 3. Ontology Concept Coverage",
            f"- **Total Concepts**: {report['ontology_coverage']['total_canonical_concepts']}",
            f"- **Covered Concepts**: {report['ontology_coverage']['covered_concepts']}/{report['ontology_coverage']['total_canonical_concepts']} ({report['ontology_coverage']['coverage_pct']}%)",
            f"- **Missing Concepts**: {', '.join(report['ontology_coverage']['missing_concepts']) if report['ontology_coverage']['missing_concepts'] else 'None (100% covered)'}",
            "",
            "## 4. Family Coverage",
            "| Family | Concepts | Total Cases | Source Gold | Diagnostics |",
            "| :--- | :---: | :---: | :---: | :---: |",
        ])
        for row in report["family_coverage"]:
            lines.append(
                f"| `{row['family']}` | {row['concepts_count']} | {row['cases_count']} | {row['source_gold_count']} | {row['diagnostic_cases_count']} |"
            )

        lines.extend([
            "",
            "## 5. Diagnostic Subsets",
            f"- **Temporal Cases**: {report['diagnostic_summary']['temporal_cases']}",
            f"- **Threshold Boundary Cases**: {report['diagnostic_summary']['threshold_cases']}",
            f"- **Missing-Fact Cases (Abstention)**: {report['diagnostic_summary']['missing_fact_cases']}",
            f"- **Negative (Non-violation) Cases**: {report['diagnostic_summary']['negative_cases']}",
            f"- **Confusion Pairs**: {report['diagnostic_summary']['confusion_cases']}",
            f"- **Multi-Violation Cases**: {report['diagnostic_summary']['multi_violation_cases']}",
            "",
            "## 6. Vehicle Distribution",
        ])
        for veh, cnt in report["vehicle_coverage"].items():
            lines.append(f"- `{veh}`: {cnt}")

        return "\n".join(lines)

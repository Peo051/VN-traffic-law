"""Benchmark reconciliation engine for ViTrafficLawBench v0.1.

Verifies 4-way alignment between benchmark cases, ViTrafficLaw Ontology,
Rule KB (violation rules & penalty versions), and the Temporal Graph.
"""

import json
from pathlib import Path
from typing import List, Dict, Any, Optional

from .models import ViTrafficLawCase

ROOT = Path(__file__).resolve().parents[3]


class BenchmarkReconciler:
    """Performs 4-way relational reconciliation across benchmark and upstream assets."""

    def __init__(self, base_dir: Optional[str] = None):
        self.base_dir = Path(base_dir) if base_dir else ROOT
        self._load_reference_assets()

    def _load_reference_assets(self):
        # 1. Ontology concepts
        c_file = self.base_dir / "ontology" / "violation_concepts.jsonl"
        self.concepts = {json.loads(line)["violation_id"] for line in c_file.read_text(encoding="utf-8").splitlines() if line.strip()}

        # 2. Rule KB
        r_file = self.base_dir / "rules" / "violation_rules.jsonl"
        self.rules = {json.loads(line)["rule_id"] for line in r_file.read_text(encoding="utf-8").splitlines() if line.strip()}

        pv_file = self.base_dir / "rules" / "penalty_rule_versions.jsonl"
        self.penalty_versions = {json.loads(line)["rule_version_id"] for line in pv_file.read_text(encoding="utf-8").splitlines() if line.strip()}

        # 3. Canonical provisions
        prov_file = self.base_dir / "normalized" / "legal_provisions.jsonl"
        self.provisions = {json.loads(line)["provision_id"] for line in prov_file.read_text(encoding="utf-8").splitlines() if line.strip()}

    def reconcile_cases(self, cases: List[ViTrafficLawCase]) -> Dict[str, Any]:
        """Reconciles all cases against upstream assets."""
        dangling_concepts = []
        dangling_rules = []
        dangling_versions = []
        dangling_provisions = []
        invalid_dates = []

        for c in cases:
            # Event date check
            if not c.event_date or len(c.event_date) != 10:
                invalid_dates.append({"case_id": c.case_id, "event_date": c.event_date})

            # Concept check
            for v_id in c.expected.violation_ids:
                if v_id not in self.concepts:
                    dangling_concepts.append({"case_id": c.case_id, "violation_id": v_id})

            # Sanctions check
            for s in c.expected.sanctions:
                if s.rule_id and s.rule_id not in self.rules:
                    dangling_rules.append({"case_id": c.case_id, "rule_id": s.rule_id})
                if s.rule_version_id and s.rule_version_id not in self.penalty_versions:
                    dangling_versions.append({"case_id": c.case_id, "rule_version_id": s.rule_version_id})

                for prov_id in s.legal_basis.sanction:
                    if prov_id not in self.provisions:
                        dangling_provisions.append({"case_id": c.case_id, "provision_id": prov_id})
                for prov_id in s.legal_basis.normative:
                    if prov_id not in self.provisions:
                        dangling_provisions.append({"case_id": c.case_id, "provision_id": prov_id})

        status = "PASS" if not (dangling_concepts or dangling_rules or dangling_versions or dangling_provisions or invalid_dates) else "FAIL"

        return {
            "status": status,
            "total_cases_audited": len(cases),
            "dangling_concepts_count": len(dangling_concepts),
            "dangling_rules_count": len(dangling_rules),
            "dangling_versions_count": len(dangling_versions),
            "dangling_provisions_count": len(dangling_provisions),
            "invalid_dates_count": len(invalid_dates),
            "issues": {
                "dangling_concepts": dangling_concepts,
                "dangling_rules": dangling_rules,
                "dangling_versions": dangling_versions,
                "dangling_provisions": dangling_provisions,
                "invalid_dates": invalid_dates,
            },
        }

"""Leakage and text contamination detector for ViTrafficLawBench v0.1.

Detects:
- Exact duplicate scenarios across splits
- Normalized text duplicates (whitespace, punctuation, lowercase)
- Minimal-pair group separation across train and test splits
- Label leakage (violation IDs, rule IDs, provision IDs exposed in scenario text)
- Unresolved template placeholders ({...} tokens in scenario)
"""

import re
import unicodedata
from typing import List, Dict, Any, Set
from .models import ViTrafficLawCase


FORBIDDEN_LABEL_PATTERNS = [
    re.compile(r"\bVIO_[A-Z0-9_]+\b"),
    re.compile(r"\bRULE_[A-Z0-9_]+\b"),
    re.compile(r"\bND_168_[A-Z0-9_]+\b"),
    re.compile(r"\bND_238_[A-Z0-9_]+\b"),
    re.compile(r"\bLAW_36_[A-Z0-9_]+\b"),
    re.compile(r"\bCASE_[A-Z0-9_]+\b"),
]

PLACEHOLDER_PATTERN = re.compile(r"\{[a-zA-Z0-9_]+\}")


def normalize_scenario_text(text: str) -> str:
    """Normalizes scenario text by removing punctuation, extra spaces, and lowercasing."""
    text = unicodedata.normalize("NFC", text.lower())
    text = re.sub(r"[^\w\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


class LeakageDetector:
    """Performs rigorous leakage and contamination audits on benchmark splits."""

    def __init__(self):
        self.findings: List[Dict[str, Any]] = []

    def audit_splits(
        self,
        train_cases: List[ViTrafficLawCase],
        dev_cases: List[ViTrafficLawCase],
        test_cases: List[ViTrafficLawCase],
    ) -> Dict[str, Any]:
        """Runs full leakage audit across train, dev, and test splits."""
        self.findings = []

        split_cases = {"train": train_cases, "dev": dev_cases, "test": test_cases}

        # 1-2. Exact and normalized duplicates across every split boundary.
        split_names = list(split_cases)
        for left_index, left_name in enumerate(split_names):
            for right_name in split_names[left_index + 1:]:
                left = split_cases[left_name]
                right = split_cases[right_name]
                left_texts = {c.case_id: c.scenario for c in left}
                right_texts = {c.case_id: c.scenario for c in right}
                left_norm = {c.case_id: normalize_scenario_text(c.scenario) for c in left}
                right_norm = {c.case_id: normalize_scenario_text(c.scenario) for c in right}
                for left_id, left_text in left_texts.items():
                    for right_id, right_text in right_texts.items():
                        if left_text == right_text:
                            self.findings.append({"issue_type": "exact_scenario_duplicate_across_splits", "left_split": left_name, "right_split": right_name, "left_case_id": left_id, "right_case_id": right_id, "severity": "error"})
                for left_id, left_text in left_norm.items():
                    for right_id, right_text in right_norm.items():
                        if left_text == right_text:
                            self.findings.append({"issue_type": "normalized_scenario_duplicate_across_splits", "left_split": left_name, "right_split": right_name, "left_case_id": left_id, "right_case_id": right_id, "severity": "error"})

        # Shared broad scenario families are expected in a stratified benchmark;
        # record them for transparency but do not treat the family label alone as
        # leakage. Exact/minimal-pair checks remain blocking.
        train_families = {c.generation.scenario_family_id for c in train_cases if c.generation.scenario_family_id}
        test_families = {c.generation.scenario_family_id for c in test_cases if c.generation.scenario_family_id}
        family_overlap = sorted(train_families.intersection(test_families))
        if family_overlap:
            self.findings.append({"issue_type": "scenario_family_overlap_allowed", "families": family_overlap, "severity": "warning", "blocking": False})

        # 3. Minimal-pair group separation violations
        # (Same minimal_pair_group_id must not appear in both train and test)
        train_groups = {c.minimal_pair_group_id for c in train_cases if c.minimal_pair_group_id}
        test_groups = {c.minimal_pair_group_id for c in test_cases if c.minimal_pair_group_id}
        leaked_groups = train_groups.intersection(test_groups)
        for g_id in leaked_groups:
            self.findings.append({
                "issue_type": "minimal_pair_split_violation",
                "minimal_pair_group_id": g_id,
                "description": f"Group {g_id} is present in both train and test splits.",
                "severity": "error",
            })

        # 4. Label leakage and unresolved placeholders in all cases
        all_cases = train_cases + dev_cases + test_cases
        for c in all_cases:
            # Check forbidden label patterns
            for pat in FORBIDDEN_LABEL_PATTERNS:
                matches = pat.findall(c.scenario)
                if matches:
                    self.findings.append({
                        "issue_type": "label_leakage_in_scenario",
                        "case_id": c.case_id,
                        "leaked_labels": matches,
                        "severity": "error",
                    })

            # Check unresolved template placeholders
            placeholders = PLACEHOLDER_PATTERN.findall(c.scenario)
            if placeholders:
                self.findings.append({
                    "issue_type": "unresolved_template_placeholder",
                    "case_id": c.case_id,
                    "placeholders": placeholders,
                    "severity": "error",
                })

        error_count = sum(1 for f in self.findings if f["severity"] == "error")
        blocking_count = sum(1 for f in self.findings if f["severity"] == "error" and f.get("blocking", True))
        status = "PASS" if error_count == 0 else "FAIL"

        return {
            "status": status,
            "total_findings": len(self.findings),
            "errors_count": error_count,
            "blocking_findings": blocking_count,
            "scenario_family_overlap_count": len(family_overlap),
            "checks": {
                "exact_duplicate": not any(f["issue_type"] == "exact_scenario_duplicate_across_splits" for f in self.findings),
                "normalized_duplicate": not any(f["issue_type"] == "normalized_scenario_duplicate_across_splits" for f in self.findings),
                "scenario_family_overlap_reviewed": True,
                "minimal_pair_grouping": not any(f["issue_type"] == "minimal_pair_split_violation" for f in self.findings),
                "label_leakage": not any(f["issue_type"] in {"label_leakage_in_scenario", "unresolved_template_placeholder"} for f in self.findings),
            },
            "findings": self.findings,
        }

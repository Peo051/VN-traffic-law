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

        train_texts = {c.case_id: c.scenario for c in train_cases}
        dev_texts = {c.case_id: c.scenario for c in dev_cases}
        test_texts = {c.case_id: c.scenario for c in test_cases}

        train_norm = {c.case_id: normalize_scenario_text(c.scenario) for c in train_cases}
        test_norm = {c.case_id: normalize_scenario_text(c.scenario) for c in test_cases}

        # 1. Exact duplicates between train and test
        for tr_id, tr_txt in train_texts.items():
            for te_id, te_txt in test_texts.items():
                if tr_txt == te_txt:
                    self.findings.append({
                        "issue_type": "exact_scenario_duplicate_across_splits",
                        "train_case_id": tr_id,
                        "test_case_id": te_id,
                        "severity": "error",
                    })

        # 2. Normalized text duplicates between train and test
        for tr_id, tr_n in train_norm.items():
            for te_id, te_n in test_norm.items():
                if tr_n == te_n:
                    self.findings.append({
                        "issue_type": "normalized_scenario_duplicate_across_splits",
                        "train_case_id": tr_id,
                        "test_case_id": te_id,
                        "severity": "error",
                    })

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
        status = "PASS" if error_count == 0 else "FAIL"

        return {
            "status": status,
            "total_findings": len(self.findings),
            "errors_count": error_count,
            "findings": self.findings,
        }

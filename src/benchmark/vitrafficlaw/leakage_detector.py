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
import json
from difflib import SequenceMatcher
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


def canonical_fact_signature(case: ViTrafficLawCase) -> Dict[str, Any]:
    """Return legally relevant facts, excluding rendering-only metadata."""
    ignored = {"evidence_source", "fact_confidence", "location_type", "generation_timestamp", "sentence_index"}
    return {
        key: value for key, value in sorted(case.structured_facts.items()) if key not in ignored
    }


def template_signature(case: ViTrafficLawCase) -> Dict[str, Any]:
    return {
        "scenario_family_id": case.generation.scenario_family_id,
        "template_id": case.generation.template_id,
    }


def template_fact_signature(case: ViTrafficLawCase) -> Dict[str, Any]:
    return {"template": template_signature(case), "facts": canonical_fact_signature(case)}


def semantic_case_signature(case: ViTrafficLawCase) -> Dict[str, Any]:
    return {
        "violation_ids": sorted(case.expected.violation_ids),
        "actor_type": case.structured_facts.get("actor_type"),
        "vehicle_type": case.structured_facts.get("vehicle_type"),
        "facts": canonical_fact_signature(case),
        "diagnostic_tags": sorted(case.diagnostic_tags),
        "event_date": case.event_date,
    }


def classify_surface_similarity(left: str, right: str, threshold: float = 0.85) -> Dict[str, Any]:
    left_normalized = unicodedata.normalize("NFKC", left).casefold()
    right_normalized = unicodedata.normalize("NFKC", right).casefold()
    left_normalized = re.sub(r"\s+", " ", left_normalized).strip()
    right_normalized = re.sub(r"\s+", " ", right_normalized).strip()
    score = SequenceMatcher(None, left_normalized, right_normalized).ratio()
    return {
        "method": "difflib.SequenceMatcher over NFKC/casefold/whitespace-normalized text",
        "threshold": threshold,
        "score": round(score, 4),
        "class": "exact_duplicate" if left == right else "normalized_duplicate" if normalize_scenario_text(left) == normalize_scenario_text(right) else "near_duplicate" if score >= threshold else "different_surface",
        "blocking": left == right or normalize_scenario_text(left) == normalize_scenario_text(right) or score >= threshold,
    }


class LeakageDetector:
    """Performs rigorous leakage and contamination audits on benchmark splits."""

    def __init__(self):
        self.findings: List[Dict[str, Any]] = []

    def audit_splits(
        self,
        train_cases: List[ViTrafficLawCase],
        dev_cases: List[ViTrafficLawCase],
        test_cases: List[ViTrafficLawCase],
        quarantine_cases: List[ViTrafficLawCase] | None = None,
    ) -> Dict[str, Any]:
        """Runs full leakage audit across train, dev, and test splits."""
        self.findings = []

        split_cases = {"train": train_cases, "dev": dev_cases, "test": test_cases}
        quarantine_cases = quarantine_cases or []

        # Quarantine is a research/analysis split and must never overlap a
        # model-eligible split or protected Source Gold.
        eligible_ids = {c.case_id for cases in split_cases.values() for c in cases}
        quarantine_ids = {c.case_id for c in quarantine_cases}
        for case_id in sorted(eligible_ids.intersection(quarantine_ids)):
            self.findings.append({"issue_type": "quarantine_case_in_eligible_split", "case_id": case_id, "severity": "error"})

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

        # Structured reconstruction audit.  Broad family overlap is only a
        # warning; template/fact overlap is a documented warning unless the
        # fixed surface threshold identifies a near duplicate.
        semantic_family_seen: set[tuple[str, str]] = set()
        for eligible_name, eligible_cases in (("train", train_cases), ("dev", dev_cases)):
            for eligible in eligible_cases:
                for source in test_cases:
                    template_match = template_signature(eligible) == template_signature(source)
                    fact_match = canonical_fact_signature(eligible) == canonical_fact_signature(source)
                    family_match = bool(eligible.generation.scenario_family_id) and eligible.generation.scenario_family_id == source.generation.scenario_family_id
                    if not (template_match or fact_match or family_match):
                        continue
                    surface = classify_surface_similarity(source.scenario, eligible.scenario)
                    if template_match and fact_match:
                        issue_type = "near_duplicate" if surface["blocking"] else "template_fact_overlap"
                        severity = "error" if surface["blocking"] else "warning"
                    elif template_match:
                        issue_type = "template_overlap"
                        severity = "warning"
                    elif fact_match:
                        issue_type = "fact_overlap"
                        severity = "warning"
                    else:
                        issue_type = "semantic_family_only"
                        severity = "warning"
                        family_key = (eligible_name, str(eligible.generation.scenario_family_id))
                        if family_key in semantic_family_seen:
                            continue
                        semantic_family_seen.add(family_key)
                    finding = {
                        "issue_type": issue_type,
                        "eligible_split": eligible_name,
                        "eligible_case_id": eligible.case_id,
                        "source_gold_case_id": source.case_id,
                        "surface_similarity": surface,
                        "template_overlap": template_match,
                        "fact_overlap": fact_match,
                        "temporal_reconstruction_overlap": template_match and fact_match and eligible.event_date == source.event_date,
                        "blocking": bool(surface["blocking"] and template_match and fact_match),
                        "severity": severity,
                    }
                    self.findings.append(finding)

        # 4. Label leakage and unresolved placeholders in all cases
        all_cases = train_cases + dev_cases + test_cases + quarantine_cases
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
                "quarantine_excluded": not any(f["issue_type"] == "quarantine_case_in_eligible_split" for f in self.findings),
            },
            "findings": self.findings,
        }

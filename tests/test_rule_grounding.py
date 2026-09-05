"""Tests for legal grounding and provenance verification of sanction rules."""

import json
from pathlib import Path
import pytest

from src.rules.models import ViolationRule, PenaltyRuleVersion, LicensePointRule
from src.rules.reconciliation import RuleReconciler

ROOT = Path(__file__).resolve().parents[1]


def _read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


@pytest.fixture
def base_kb():
    rules = [ViolationRule.from_dict(d) for d in _read_jsonl(ROOT / "rules" / "violation_rules.jsonl")]
    versions = [PenaltyRuleVersion.from_dict(d) for d in _read_jsonl(ROOT / "rules" / "penalty_rule_versions.jsonl")]
    point_rules = [LicensePointRule.from_dict(d) for d in _read_jsonl(ROOT / "rules" / "license_point_rules.jsonl")]
    return rules, versions, point_rules


def test_documents_exist_in_registry(base_kb):
    _, versions, point_rules = base_kb
    doc_meta = json.loads((ROOT / "metadata" / "documents.json").read_text(encoding="utf-8"))
    valid_doc_ids = {d["document_id"] for d in doc_meta["documents"]}

    for v in versions:
        assert v.legal_basis.document_id in valid_doc_ids

    for p in point_rules:
        assert p.document_id in valid_doc_ids


def test_provenance_files_exist(base_kb):
    _, versions, point_rules = base_kb
    for v in versions:
        src_path = ROOT / v.provenance.source_file
        assert src_path.exists(), f"Source file does not exist: {v.provenance.source_file}"

    for p in point_rules:
        src_path = ROOT / p.provenance.source_file
        assert src_path.exists(), f"Source file does not exist: {p.provenance.source_file}"


def test_three_way_reconciliation_pass(base_kb):
    rules, versions, point_rules = base_kb
    reconciler = RuleReconciler(base_dir=str(ROOT))
    report = reconciler.reconcile(rules, versions, point_rules)

    assert report["status"] == "PASS"
    assert report["summary"]["covered_concepts"] == 44
    assert report["summary"]["provenance_missing_count"] == 0
    assert report["summary"]["temporal_unaligned_count"] == 0

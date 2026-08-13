import json
import re
from pathlib import Path

from src.amendments.mapper import read_jsonl
from src.ontology.validator import validate_violation_ontology


ROOT = Path(__file__).resolve().parents[1]


def _concepts():
    return read_jsonl(ROOT / "ontology" / "violation_concepts.jsonl")


def test_legal_grounding_provisions_exist():
    canonical_ids = {
        row["provision_id"] for row in read_jsonl(ROOT / "normalized" / "legal_provisions.jsonl")
    }
    temporal_ids = {
        row["provision_id"] for row in read_jsonl(ROOT / "temporal" / "provision_versions.jsonl")
    }
    for concept in _concepts():
        for grounding in concept["legal_grounding"]:
            assert grounding["provision_id"] in canonical_ids | temporal_ids
            assert not re.search(r"_V\d+$", grounding["provision_id"])


def test_every_concept_has_normative_grounding_and_provenance():
    for concept in _concepts():
        assert any(row["source_role"] == "normative" for row in concept["legal_grounding"])
        assert all(row["provenance"]["source_files"] for row in concept["legal_grounding"])
        assert all(row["provenance"]["source_pages"] for row in concept["legal_grounding"])


def test_temporal_grounding_availability_passes_at_explicit_reference_date():
    coverage = json.loads(
        (ROOT / "metadata" / "violation_ontology_coverage.json").read_text(encoding="utf-8")
    )
    audit = coverage["temporal_availability_audit"]
    assert audit["reference_date"] == "2026-08-15"
    assert audit["unavailable"] == 0
    assert audit["status"] == "PASS"


def test_violation_ontology_validator_passes():
    result = validate_violation_ontology()
    assert result["status"] == "PASS", result["errors"]

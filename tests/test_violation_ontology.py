import json
from pathlib import Path

from src.ontology.concept_builder import build_ontology_data
from src.ontology.models import FORBIDDEN_PENALTY_FIELDS, recursive_keys, stable_sha256
from src.ontology.validator import validate_violation_ontology


ROOT = Path(__file__).resolve().parents[1]


def _read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def _concepts():
    return _read_jsonl(ROOT / "ontology" / "violation_concepts.jsonl")


def test_unique_violation_ids():
    ids = [row["violation_id"] for row in _concepts()]
    assert len(ids) == len(set(ids)) == 44


def test_all_families_defined():
    families = json.loads((ROOT / "ontology" / "violation_families.json").read_text(encoding="utf-8"))
    family_ids = {row["family_id"] for row in families["families"]}
    assert {row["family"] for row in _concepts()} <= family_ids


def test_all_actor_types_defined():
    actors = json.loads((ROOT / "ontology" / "actor_types.json").read_text(encoding="utf-8"))
    actor_ids = {row["actor_id"] for row in actors["actor_types"] if not row["abstract"]}
    assert all(set(row["actor"]["allowed"]) <= actor_ids for row in _concepts())


def test_all_vehicle_types_defined():
    vehicles = json.loads((ROOT / "ontology" / "vehicle_types.json").read_text(encoding="utf-8"))
    vehicle_ids = {row["vehicle_id"] for row in vehicles["vehicle_types"] if not row["abstract"]}
    assert all(set(row["vehicle_scope"]) <= vehicle_ids for row in _concepts())


def test_no_penalty_fields_in_ontology():
    assert all(not (recursive_keys(row) & FORBIDDEN_PENALTY_FIELDS) for row in _concepts())


def test_no_duplicate_semantic_signature():
    result = validate_violation_ontology()
    assert result["duplicate_semantic_signatures"] == 0, result["errors"]


def test_ontology_build_deterministic():
    first = build_ontology_data()
    second = build_ontology_data()
    assert stable_sha256(first) == stable_sha256(second)


def test_representative_source_backed_concepts_exist():
    ids = {row["violation_id"] for row in _concepts()}
    assert {
        "VIO_SPEED_EXCEED_LIMIT",
        "VIO_TRAFFIC_SIGNAL_NONCOMPLIANCE",
        "VIO_WRONG_DIRECTION",
        "VIO_ILLEGAL_STOPPING",
        "VIO_ILLEGAL_PARKING",
        "VIO_ILLEGAL_OVERTAKE",
        "VIO_DRIVE_WITH_ALCOHOL_CONCENTRATION",
        "VIO_MOTORCYCLE_HELMET_NONCOMPLIANCE",
        "VIO_PHONE_USE_WHILE_DRIVING",
    } <= ids

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def _json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _concepts():
    return [
        json.loads(line)
        for line in (ROOT / "ontology" / "violation_concepts.jsonl").read_text(encoding="utf-8").splitlines()
        if line
    ]


def test_all_required_fact_ids_exist():
    facts = _json(ROOT / "ontology" / "fact_types.json")
    fact_ids = {row["fact_id"] for row in facts["facts"]}
    for concept in _concepts():
        requirements = concept["fact_requirements"]
        referenced = set(requirements["required"]) | set(requirements["optional"])
        for conditional in requirements["conditional"]:
            referenced.add(conditional["when"]["fact"])
            referenced.update(conditional["require"])
        assert referenced <= fact_ids


def test_unknown_is_distinct_from_false():
    facts = _json(ROOT / "ontology" / "fact_types.json")
    boolean_facts = [row for row in facts["facts"] if row["data_type"] == "boolean"]
    assert boolean_facts
    assert all(row["nullable"] is True for row in boolean_facts)
    assert all(row["unknown_representation"] is None for row in boolean_facts)
    assert False is not None


def test_numeric_fact_units_are_not_mixed():
    facts = {row["fact_id"]: row for row in _json(ROOT / "ontology" / "fact_types.json")["facts"]}
    assert facts["alcohol_concentration_breath"]["unit"] == "mg/L breath"
    assert facts["alcohol_concentration_blood"]["unit"] == "mg/100mL blood"
    assert facts["measured_speed"]["unit"] == "km/h"


def test_every_concept_supports_abstention():
    for concept in _concepts():
        required = set(concept["fact_requirements"]["required"])
        abstain = set(concept["missing_fact_policy"]["abstain_if_missing"])
        assert required <= abstain

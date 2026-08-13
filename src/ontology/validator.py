#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validation for ontology identity, facts, grounding, and Phase 5 boundaries."""

from __future__ import annotations

import json
import re
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any, Mapping, Sequence

from src.amendments.mapper import ROOT, read_jsonl
from src.ontology.models import (
    FORBIDDEN_PENALTY_FIELDS,
    NORMATIVE_RELATIONSHIPS,
    recursive_keys,
    stable_sha256,
)


VIOLATION_ID_PATTERN = re.compile(r"^VIO_[A-Z0-9_]+$")
VERSION_SUFFIX_PATTERN = re.compile(r"_V\d+$")
REVIEW_ISSUE_TYPES = {
    "ambiguous_behavior_boundary",
    "duplicate_semantic_concept",
    "insufficient_normative_grounding",
    "vehicle_scope_ambiguous",
    "actor_scope_ambiguous",
    "missing_required_fact_definition",
    "unsupported_alias",
    "temporal_semantic_conflict",
    "source_provision_unresolved",
    "concept_too_broad",
    "concept_too_narrow",
}
RELATION_TYPES = {"parent", "related", "mutually_exclusive", "requires_context", "often_confused_with"}
CONDITIONAL_OPERATORS = {"equals", "not_equals", "in"}


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _taxonomy_ids(rows: Sequence[Mapping[str, Any]], id_field: str) -> tuple[set[str], int]:
    values = [str(row[id_field]) for row in rows]
    return set(values), len(values) - len(set(values))


def validate_violation_ontology(*, root: Path = ROOT) -> dict[str, Any]:
    ontology_dir = root / "ontology"
    metadata_dir = root / "metadata"
    concepts = read_jsonl(ontology_dir / "violation_concepts.jsonl")
    families_data = _load_json(ontology_dir / "violation_families.json")
    facts_data = _load_json(ontology_dir / "fact_types.json")
    actors_data = _load_json(ontology_dir / "actor_types.json")
    vehicles_data = _load_json(ontology_dir / "vehicle_types.json")
    context_data = _load_json(ontology_dir / "context_types.json")
    coverage = _load_json(metadata_dir / "violation_ontology_coverage.json")
    review = _load_json(metadata_dir / "violation_ontology_review_required.json")
    canonical = read_jsonl(root / "normalized" / "legal_provisions.jsonl")
    versions = read_jsonl(root / "temporal" / "provision_versions.jsonl")

    errors: list[str] = []
    warnings: list[str] = []
    ids = [str(row.get("violation_id")) for row in concepts]
    duplicate_ids = [value for value, count in Counter(ids).items() if count > 1]
    if duplicate_ids:
        errors.append(f"duplicate violation IDs: {duplicate_ids[:5]}")
    if any(not VIOLATION_ID_PATTERN.fullmatch(value) for value in ids):
        errors.append("one or more violation IDs are not stable uppercase semantic IDs")
    if any(re.search(r"(?:19|20)\d{2}", value) or VERSION_SUFFIX_PATTERN.search(value) for value in ids):
        errors.append("violation IDs contain a year or temporal-version suffix")
    if ids != sorted(ids):
        errors.append("canonical concepts are not in deterministic violation_id order")
    if not 30 <= len(concepts) <= 50:
        errors.append(f"canonical concept count {len(concepts)} is outside the Phase 5 target range")

    family_ids, duplicate_families = _taxonomy_ids(families_data["families"], "family_id")
    actor_ids, duplicate_actors = _taxonomy_ids(actors_data["actor_types"], "actor_id")
    vehicle_ids, duplicate_vehicles = _taxonomy_ids(vehicles_data["vehicle_types"], "vehicle_id")
    fact_ids, duplicate_facts = _taxonomy_ids(facts_data["facts"], "fact_id")
    if any((duplicate_families, duplicate_actors, duplicate_vehicles, duplicate_facts)):
        errors.append("one or more controlled taxonomies contain duplicate IDs")
    concrete_actors = {row["actor_id"] for row in actors_data["actor_types"] if not row["abstract"]}
    concrete_vehicles = {row["vehicle_id"] for row in vehicles_data["vehicle_types"] if not row["abstract"]}
    for row in actors_data["actor_types"]:
        if row["parent"] is not None and row["parent"] not in actor_ids:
            errors.append(f"actor parent is undefined: {row['actor_id']} -> {row['parent']}")
    for row in vehicles_data["vehicle_types"]:
        if row["parent"] is not None and row["parent"] not in vehicle_ids:
            errors.append(f"vehicle parent is undefined: {row['vehicle_id']} -> {row['parent']}")

    fact_map = {str(row["fact_id"]): row for row in facts_data["facts"]}
    for fact in facts_data["facts"]:
        if fact["data_type"] == "boolean":
            if fact["nullable"] is not True or fact.get("unknown_representation", "missing") is not None:
                errors.append(f"{fact['fact_id']}: boolean unknown must be represented by null, distinct from false")
        if fact.get("allowed_values") is not None and len(fact["allowed_values"]) != len(set(fact["allowed_values"])):
            errors.append(f"{fact['fact_id']}: duplicate enum values")
    if set(facts_data["evidence_sources"]) != set(context_data["context_enums"]["evidence_source"]):
        errors.append("evidence-source enum is inconsistent across taxonomy artifacts")
    if set(facts_data["confidence_levels"]) != set(context_data["context_enums"]["fact_confidence"]):
        errors.append("confidence enum is inconsistent across taxonomy artifacts")

    known_provisions = {str(row["provision_id"]): row for row in canonical}
    for row in versions:
        known_provisions.setdefault(str(row["provision_id"]), row)
    signatures: dict[str, str] = {}
    grounding_rows = 0
    normative_concepts = 0
    conditional_concepts = 0
    abstention_concepts = 0
    all_referenced_facts: set[str] = set()

    for concept in concepts:
        violation_id = str(concept["violation_id"])
        if concept.get("family") not in family_ids:
            errors.append(f"{violation_id}: undefined family {concept.get('family')!r}")
        invalid_actors = set(concept["actor"]["allowed"]) - concrete_actors
        if invalid_actors:
            errors.append(f"{violation_id}: undefined or abstract actor types {sorted(invalid_actors)}")
        invalid_vehicles = set(concept["vehicle_scope"]) - concrete_vehicles
        if invalid_vehicles:
            errors.append(f"{violation_id}: undefined or abstract vehicle types {sorted(invalid_vehicles)}")
        if concept.get("review_status") != "verified" or concept.get("status") != "active":
            errors.append(f"{violation_id}: canonical concept is not active and verified")
        if concept.get("provenance", {}).get("reviewed") is not True:
            errors.append(f"{violation_id}: source review is not recorded")

        requirements = concept["fact_requirements"]
        referenced_facts = set(requirements["required"]) | set(requirements["optional"])
        if requirements["conditional"]:
            conditional_concepts += 1
        for condition in requirements["conditional"]:
            when = condition["when"]
            referenced_facts.add(when["fact"])
            referenced_facts.update(condition["require"])
            if when["operator"] not in CONDITIONAL_OPERATORS:
                errors.append(f"{violation_id}: invalid conditional operator {when['operator']}")
            definition = fact_map.get(when["fact"])
            if definition and definition.get("allowed_values") is not None:
                value = when["value"]
                values = value if isinstance(value, list) else [value]
                if not set(values).issubset(set(definition["allowed_values"])):
                    errors.append(f"{violation_id}: undefined conditional enum value for {when['fact']}")
        for derived in concept["derived_facts"]:
            referenced_facts.add(derived["fact"])
            referenced_facts.update(derived["operands"])
        referenced_facts.update(concept["missing_fact_policy"]["abstain_if_missing"])
        referenced_facts.update(concept["abstention_contract"]["minimum_facts_for_candidate"])
        referenced_facts.update(concept["abstention_contract"]["minimum_facts_for_determination"])
        undefined = referenced_facts - fact_ids
        all_referenced_facts.update(referenced_facts)
        if undefined:
            errors.append(f"{violation_id}: undefined fact references {sorted(undefined)}")
        if not set(requirements["required"]).issubset(
            set(concept["missing_fact_policy"]["abstain_if_missing"])
        ):
            errors.append(f"{violation_id}: required facts are missing from abstention policy")
        if concept["missing_fact_policy"]["abstain_if_missing"]:
            abstention_concepts += 1

        concept_groundings: set[tuple[str, str, str]] = set()
        has_normative = False
        for grounding in concept["legal_grounding"]:
            grounding_rows += 1
            provision_id = str(grounding.get("provision_id"))
            if VERSION_SUFFIX_PATTERN.search(provision_id):
                errors.append(f"{violation_id}: grounding hardcodes temporal version {provision_id}")
            provision = known_provisions.get(provision_id)
            if not provision:
                errors.append(f"{violation_id}: dangling source provision {provision_id}")
                continue
            if grounding.get("document_id") != provision.get("document_id"):
                errors.append(f"{violation_id}: grounding document mismatch for {provision_id}")
            if grounding.get("relationship") not in NORMATIVE_RELATIONSHIPS | {"enforcement_reference"}:
                errors.append(f"{violation_id}: invalid grounding relationship {grounding.get('relationship')}")
            if grounding.get("source_role") not in {"normative", "supporting", "penalty_support"}:
                errors.append(f"{violation_id}: invalid grounding source role {grounding.get('source_role')}")
            key = (str(grounding.get("document_id")), provision_id, str(grounding.get("relationship")))
            if key in concept_groundings:
                errors.append(f"{violation_id}: duplicate grounding row {key}")
            concept_groundings.add(key)
            if not grounding.get("provenance", {}).get("source_files") or not grounding.get("provenance", {}).get("source_pages"):
                errors.append(f"{violation_id}: grounding lacks file/page provenance for {provision_id}")
            try:
                date.fromisoformat(str(grounding["effective_from"]))
            except (KeyError, ValueError):
                errors.append(f"{violation_id}: invalid grounding effective_from for {provision_id}")
            if grounding.get("source_role") == "normative" and grounding.get("relationship") in NORMATIVE_RELATIONSHIPS:
                has_normative = True
        if has_normative:
            normative_concepts += 1
        else:
            errors.append(f"{violation_id}: insufficient normative grounding")

        relation_targets = {row["target"] for row in concept["relations"]}
        if violation_id in relation_targets:
            errors.append(f"{violation_id}: self-referential concept relation")
        for relation in concept["relations"]:
            if relation["type"] not in RELATION_TYPES:
                errors.append(f"{violation_id}: invalid relation type {relation['type']}")
            if relation["target"] not in set(ids):
                errors.append(f"{violation_id}: relation target is undefined: {relation['target']}")
        if not concept["positive_signature"] or not concept["negative_signature"]:
            errors.append(f"{violation_id}: positive/negative semantic signatures are required")
        signature = stable_sha256(
            {
                "family": concept["family"],
                "required": sorted(requirements["required"]),
                "positive": concept["positive_signature"],
                "negative": concept["negative_signature"],
            }
        )
        if signature in signatures:
            errors.append(
                f"duplicate semantic signature: {signatures[signature]} and {violation_id}"
            )
        signatures[signature] = violation_id

        forbidden = recursive_keys(concept) & FORBIDDEN_PENALTY_FIELDS
        if forbidden:
            errors.append(f"{violation_id}: forbidden penalty fields {sorted(forbidden)}")

    unused_facts = fact_ids - all_referenced_facts
    if unused_facts:
        errors.append(f"fact definitions are unsupported by selected concepts: {sorted(unused_facts)}")

    review_errors = 0
    for issue in review.get("issues", []):
        if issue.get("issue_type") not in REVIEW_ISSUE_TYPES:
            errors.append(f"unknown ontology review issue type: {issue.get('issue_type')}")
        if issue.get("severity") == "ERROR":
            review_errors += 1
    if review_errors:
        errors.append(f"ontology review queue contains {review_errors} ERROR items")
    if coverage["concepts_without_normative_grounding"]:
        errors.append("coverage reports canonical concepts without normative grounding")
    temporal_failures = coverage["temporal_availability_audit"]["unavailable"]
    if temporal_failures:
        errors.append(f"temporal availability audit has {temporal_failures} unavailable groundings")

    return {
        "concepts": len(concepts),
        "unique_violation_ids": len(set(ids)),
        "families": len(family_ids),
        "facts": len(fact_ids),
        "actors": len(actor_ids),
        "vehicles": len(vehicle_ids),
        "grounding_rows": grounding_rows,
        "normative_concepts": normative_concepts,
        "conditional_fact_concepts": conditional_concepts,
        "abstention_concepts": abstention_concepts,
        "duplicate_semantic_signatures": len(concepts) - len(signatures),
        "review_errors": review_errors,
        "temporal_grounding_failures": temporal_failures,
        "warnings": warnings,
        "errors": errors,
        "status": "PASS" if not errors else "FAIL",
    }

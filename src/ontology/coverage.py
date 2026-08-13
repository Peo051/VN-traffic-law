#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Coverage aggregation for the canonical violation ontology."""

from __future__ import annotations

from collections import Counter
from typing import Any, Mapping, Sequence

from src.ontology.models import NORMATIVE_RELATIONSHIPS, ONTOLOGY_VERSION


def build_coverage(
    concepts: Sequence[Mapping[str, Any]],
    taxonomy: Mapping[str, Any],
    version_rows: Sequence[Mapping[str, Any]],
    temporal_audit: Mapping[str, Any],
) -> dict[str, Any]:
    versioned_ids = {str(row["provision_id"]) for row in version_rows}
    family_counts = Counter(row["family"] for row in concepts)
    vehicle_counts = Counter(vehicle for row in concepts for vehicle in row["vehicle_scope"])
    actor_counts = Counter(actor for row in concepts for actor in row["actor"]["allowed"])
    required_fact_counts = Counter(
        fact for row in concepts for fact in row["fact_requirements"]["required"]
    )
    source_counts = Counter(
        grounding["document_id"] for row in concepts for grounding in row["legal_grounding"]
    )
    concepts_with_normative = [
        row["violation_id"]
        for row in concepts
        if any(
            grounding["source_role"] == "normative"
            and grounding["relationship"] in NORMATIVE_RELATIONSHIPS
            for grounding in row["legal_grounding"]
        )
    ]
    concepts_with_penalty_support = [
        row["violation_id"]
        for row in concepts
        if any(grounding["source_role"] == "penalty_support" for grounding in row["legal_grounding"])
    ]
    temporally_amended = [
        row["violation_id"]
        for row in concepts
        if any(grounding["provision_id"] in versioned_ids for grounding in row["legal_grounding"])
    ]
    grounding_rows = sum(len(row["legal_grounding"]) for row in concepts)
    return {
        "ontology_version": ONTOLOGY_VERSION,
        "concepts": len(concepts),
        "families": {"count": len(family_counts), "concept_counts": dict(sorted(family_counts.items()))},
        "vehicles": dict(sorted(vehicle_counts.items())),
        "actors": dict(sorted(actor_counts.items())),
        "required_facts": dict(sorted(required_fact_counts.items())),
        "legal_sources": dict(sorted(source_counts.items())),
        "grounding_rows": grounding_rows,
        "normative_grounding_rows": sum(
            grounding["source_role"] == "normative"
            for row in concepts
            for grounding in row["legal_grounding"]
        ),
        "penalty_source_supporting_rows": sum(
            grounding["source_role"] == "penalty_support"
            for row in concepts
            for grounding in row["legal_grounding"]
        ),
        "concepts_with_normative_grounding": len(concepts_with_normative),
        "concepts_with_only_penalty_grounding": 0,
        "concepts_without_normative_grounding": sorted(
            set(row["violation_id"] for row in concepts) - set(concepts_with_normative)
        ),
        "concepts_with_penalty_support": sorted(concepts_with_penalty_support),
        "concepts_referencing_temporally_amended_provisions": sorted(temporally_amended),
        "temporal_availability_audit": dict(temporal_audit),
        "defined_fact_types": len(taxonomy["fact_types"]["facts"]),
        "defined_actor_types": len(taxonomy["actor_types"]["actor_types"]),
        "defined_vehicle_types": len(taxonomy["vehicle_types"]["vehicle_types"]),
    }

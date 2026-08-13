#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Exact hierarchy and preexistence-aware amendment target resolution."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, Mapping, Optional

from .reference_parser import canonical_provision_id


RESOLUTIONS = {"resolved", "partial", "external", "ambiguous", "missing"}
PREEXISTENCE = {"existing", "new", "noncanonical", "external"}


@dataclass(frozen=True)
class Resolution:
    target_provision_id: Optional[str]
    resolution: str
    resolution_basis: str
    proposed_provision_id: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "target_provision_id": self.target_provision_id,
            "resolution": self.resolution,
            "resolution_basis": self.resolution_basis,
            "proposed_provision_id": self.proposed_provision_id,
        }


class TargetResolver:
    def __init__(self, provisions: Iterable[Mapping[str, Any]]):
        self.provisions = {str(row["provision_id"]): row for row in provisions}

    def resolve(
        self,
        *,
        document_id: str,
        scope: Mapping[str, Any],
        preexistence: str,
        fragment: bool = False,
    ) -> Resolution:
        if preexistence not in PREEXISTENCE:
            raise ValueError(f"unsupported target preexistence: {preexistence}")
        if preexistence == "external":
            return Resolution(None, "external", "target_document_outside_corpus")
        if preexistence == "noncanonical":
            return Resolution(None, "partial", "noncanonical_target_surface")
        article = scope.get("article")
        if article is None:
            return Resolution(None, "ambiguous", "canonical_scope_has_no_article")
        candidate = canonical_provision_id(
            document_id,
            str(article),
            str(scope["clause"]) if scope.get("clause") is not None else None,
            str(scope["point"]) if scope.get("point") is not None else None,
        )
        exists = candidate in self.provisions
        if preexistence == "new":
            if exists:
                return Resolution(candidate, "ambiguous", "unexpected_preexisting_addition", candidate)
            return Resolution(candidate, "resolved", "deterministic_new_identity", candidate)
        if exists:
            return Resolution(
                candidate,
                "partial" if fragment else "resolved",
                "exact_existing_fragment_parent" if fragment else "exact_existing_hierarchy",
            )
        return Resolution(candidate, "missing", "expected_existing_target_absent")

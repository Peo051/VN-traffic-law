#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Date-boundary resolver for half-open legal-provision versions."""

from __future__ import annotations

import hashlib
from datetime import date
from pathlib import Path
from typing import Any, Mapping, Optional, Sequence

from src.amendments.mapper import ROOT, read_jsonl


RESOLVER_STATUSES = {"not_yet_effective", "effective", "repealed", "not_found", "ambiguous"}


def _as_date(value: str | date) -> date:
    return value if isinstance(value, date) else date.fromisoformat(value)


def _canonical_version(provision: Mapping[str, Any]) -> dict[str, Any] | None:
    """Expose an unaffected Phase 2 provision as its original temporal V1."""
    temporal = provision.get("temporal") or {}
    effective_from = temporal.get("effective_from")
    if not effective_from:
        return None
    text = str(provision["text"])
    provision_id = str(provision["provision_id"])
    text_sha256 = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return {
        "version_id": f"{provision_id}_V1",
        "provision_id": provision_id,
        "version_number": 1,
        "document_id": provision["document_id"],
        "provision_type": provision["provision_type"],
        "parent_provision_id": provision.get("parent_provision_id"),
        "hierarchy": provision["hierarchy"],
        "title": provision.get("title"),
        "text_scope": provision.get("text_scope", "full"),
        "text": text,
        "text_sha256": text_sha256,
        "effective_from": str(effective_from),
        "effective_to": temporal.get("effective_to"),
        "interval_semantics": "half_open",
        "source_kind": "phase2_original",
        "amendment_ids": [],
        "provenance": {
            "canonical_provision_id": provision_id,
            "canonical_text_sha256": text_sha256,
            "canonical_source_spans": provision.get("source_spans", []),
            "canonical_temporal_source": temporal.get("source"),
            "hierarchy_policy": "exact_target_only_no_implicit_child_propagation",
        },
    }


def resolve_provision(
    provision_id: str,
    on_date: str | date,
    versions: Optional[Sequence[Mapping[str, Any]]] = None,
    canonical_provisions: Optional[Sequence[Mapping[str, Any]]] = None,
) -> dict[str, Any]:
    query = _as_date(on_date)
    rows = list(versions) if versions is not None else read_jsonl(ROOT / "temporal" / "provision_versions.jsonl")
    candidates = sorted(
        (row for row in rows if row.get("provision_id") == provision_id),
        key=lambda row: (row["effective_from"], row["version_number"]),
    )
    if not candidates:
        canonical_rows = (
            list(canonical_provisions)
            if canonical_provisions is not None
            else read_jsonl(ROOT / "normalized" / "legal_provisions.jsonl")
        )
        matches = [row for row in canonical_rows if row.get("provision_id") == provision_id]
        if len(matches) > 1:
            return {
                "status": "ambiguous",
                "provision_id": provision_id,
                "on_date": query.isoformat(),
                "version": None,
            }
        canonical_version = _canonical_version(matches[0]) if matches else None
        if canonical_version is None:
            return {
                "status": "not_found",
                "provision_id": provision_id,
                "on_date": query.isoformat(),
                "version": None,
            }
        candidates = [canonical_version]
    active = [
        row for row in candidates
        if _as_date(str(row["effective_from"])) <= query
        and (row.get("effective_to") is None or query < _as_date(str(row["effective_to"])))
    ]
    if len(active) > 1:
        return {"status": "ambiguous", "provision_id": provision_id, "on_date": query.isoformat(), "version": None}
    if len(active) == 1:
        return {"status": "effective", "provision_id": provision_id, "on_date": query.isoformat(), "version": active[0]}
    first_from = _as_date(str(candidates[0]["effective_from"]))
    if query < first_from:
        return {"status": "not_yet_effective", "provision_id": provision_id, "on_date": query.isoformat(), "version": None}
    last = candidates[-1]
    if last.get("effective_to") is not None and query >= _as_date(str(last["effective_to"])):
        return {"status": "repealed", "provision_id": provision_id, "on_date": query.isoformat(), "version": None}
    return {"status": "not_found", "provision_id": provision_id, "on_date": query.isoformat(), "version": None}

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Date-boundary resolver for half-open legal-provision versions."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any, Mapping, Optional, Sequence

from src.amendments.mapper import ROOT, read_jsonl


RESOLVER_STATUSES = {"not_yet_effective", "effective", "repealed", "not_found", "ambiguous"}


def _as_date(value: str | date) -> date:
    return value if isinstance(value, date) else date.fromisoformat(value)


def resolve_provision(
    provision_id: str,
    on_date: str | date,
    versions: Optional[Sequence[Mapping[str, Any]]] = None,
) -> dict[str, Any]:
    rows = list(versions) if versions is not None else read_jsonl(ROOT / "temporal" / "provision_versions.jsonl")
    candidates = sorted(
        (row for row in rows if row.get("provision_id") == provision_id),
        key=lambda row: (row["effective_from"], row["version_number"]),
    )
    if not candidates:
        return {"status": "not_found", "provision_id": provision_id, "on_date": str(on_date), "version": None}
    query = _as_date(on_date)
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

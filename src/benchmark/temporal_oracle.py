#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Independent source-backed oracle for historical temporal benchmark cases.

This module deliberately does not import or call ``src.temporal.resolver``.
It evaluates half-open intervals directly from frozen Phase 2 and Phase 3
artifacts and verifies amendment lineage against the source event records.
"""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Mapping, Sequence

from src.amendments.mapper import ROOT, read_jsonl
from src.amendments.payload_parser import apply_fragment


ORACLE_METHOD = "independent_source_interval_oracle_v0.1"
ORACLE_STATUSES = {
    "not_yet_effective",
    "effective",
    "repealed",
    "not_found",
    "ambiguous",
    "not_applicable",
}


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def stable_sha256(value: Any) -> str:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _as_date(value: str | date) -> date:
    return value if isinstance(value, date) else date.fromisoformat(value)


def _canonical_oracle_version(provision: Mapping[str, Any]) -> dict[str, Any] | None:
    temporal = provision.get("temporal") or {}
    effective_from = temporal.get("effective_from")
    if not effective_from:
        return None
    provision_id = str(provision["provision_id"])
    text = str(provision["text"])
    digest = sha256_text(text)
    return {
        "version_id": f"{provision_id}_V1",
        "provision_id": provision_id,
        "version_number": 1,
        "document_id": provision["document_id"],
        "text": text,
        "text_sha256": digest,
        "effective_from": str(effective_from),
        "effective_to": temporal.get("effective_to"),
        "source_kind": "phase2_original",
        "amendment_ids": [],
        "provenance": {
            "canonical_provision_id": provision_id,
            "canonical_text_sha256": digest,
            "canonical_source_spans": provision.get("source_spans", []),
            "canonical_temporal_source": temporal.get("source"),
            "hierarchy_policy": "exact_target_only_no_implicit_child_propagation",
        },
    }


class TemporalOracle:
    """Evaluate legal state without invoking the production resolver path."""

    def __init__(
        self,
        canonical_provisions: Sequence[Mapping[str, Any]],
        versions: Sequence[Mapping[str, Any]],
        events: Sequence[Mapping[str, Any]],
    ) -> None:
        self.canonical = {str(row["provision_id"]): dict(row) for row in canonical_provisions}
        self.events = {str(row["amendment_id"]): dict(row) for row in events}
        grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for row in versions:
            grouped[str(row["provision_id"])].append(dict(row))
        self.versions = {
            provision_id: sorted(rows, key=lambda row: (row["effective_from"], row["version_number"]))
            for provision_id, rows in grouped.items()
        }

    @classmethod
    def from_repository(cls, root: Path = ROOT) -> "TemporalOracle":
        return cls(
            read_jsonl(root / "normalized" / "legal_provisions.jsonl"),
            read_jsonl(root / "temporal" / "provision_versions.jsonl"),
            read_jsonl(root / "temporal" / "amendment_events.jsonl"),
        )

    def candidate_versions(self, provision_id: str) -> list[dict[str, Any]]:
        stored = self.versions.get(provision_id)
        if stored:
            return [dict(row) for row in stored]
        canonical = self.canonical.get(provision_id)
        fallback = _canonical_oracle_version(canonical) if canonical else None
        return [fallback] if fallback else []

    def evaluate(self, provision_id: str, on_date: str | date) -> dict[str, Any]:
        query = _as_date(on_date)
        candidates = self.candidate_versions(provision_id)
        if not candidates:
            return self._result("not_found", provision_id, query, None)
        active = [
            row
            for row in candidates
            if _as_date(str(row["effective_from"])) <= query
            and (row.get("effective_to") is None or query < _as_date(str(row["effective_to"])))
        ]
        if len(active) > 1:
            return self._result("ambiguous", provision_id, query, None)
        if active:
            return self._result("effective", provision_id, query, active[0])
        if query < _as_date(str(candidates[0]["effective_from"])):
            return self._result("not_yet_effective", provision_id, query, None)
        last = candidates[-1]
        if last.get("effective_to") and query >= _as_date(str(last["effective_to"])):
            return self._result("repealed", provision_id, query, None)
        return self._result("not_found", provision_id, query, None)

    def _result(
        self,
        status: str,
        provision_id: str,
        query: date,
        version: Mapping[str, Any] | None,
    ) -> dict[str, Any]:
        return {
            "status": status,
            "provision_id": provision_id,
            "query_date": query.isoformat(),
            "version_id": version.get("version_id") if version else None,
            "effective_from": version.get("effective_from") if version else None,
            "effective_to": version.get("effective_to") if version else None,
            "text_sha256": version.get("text_sha256") if version else None,
            "amendment_ids": list(version.get("amendment_ids", [])) if version else [],
            "provenance": dict(version.get("provenance", {})) if version else None,
        }

    def provenance_is_valid(self, result: Mapping[str, Any]) -> bool:
        if result.get("status") != "effective":
            return True
        provision_id = str(result["provision_id"])
        version_id = result.get("version_id")
        candidates = self.candidate_versions(provision_id)
        version = next((row for row in candidates if row.get("version_id") == version_id), None)
        if not version or version.get("text_sha256") != result.get("text_sha256"):
            return False
        if version.get("source_kind") == "phase2_original":
            canonical = self.canonical.get(provision_id)
            spans = (version.get("provenance") or {}).get("canonical_source_spans")
            return bool(canonical and spans and sha256_text(str(canonical["text"])) == version["text_sha256"])
        amendment_ids = version.get("amendment_ids") or []
        if not amendment_ids:
            return False
        source_ids = set((version.get("provenance") or {}).get("source_provision_ids") or [])
        spans = (version.get("provenance") or {}).get("source_spans") or []
        for amendment_id in amendment_ids:
            event = self.events.get(str(amendment_id))
            if not event or event["source"]["provision_id"] not in source_ids:
                return False
            evidence_spans = event.get("evidence", {}).get("source_spans") or []
            if not evidence_spans or not all(span in spans for span in evidence_spans):
                return False
        return True

    def transition_semantics_are_valid(self, case: Mapping[str, Any]) -> bool:
        amendment_ids = case["basis"].get("amendment_ids") or []
        if not amendment_ids:
            return True
        provision_id = case.get("provision_id")
        if not provision_id:
            return True
        effective = _as_date(str(case["basis"]["amendment_effective_date"]))
        before = self.evaluate(str(provision_id), effective - timedelta(days=1))
        at_transition = self.evaluate(str(provision_id), effective)
        if any(self.events[str(amendment_id)]["operation"] == "repeal" for amendment_id in amendment_ids):
            return at_transition["status"] == "repealed"
        current_text = ""
        if before["status"] == "effective":
            previous = next(
                (
                    row
                    for row in self.candidate_versions(str(provision_id))
                    if row["version_id"] == before["version_id"]
                ),
                None,
            )
            if not previous:
                return False
            current_text = str(previous["text"])
        try:
            for amendment_id in amendment_ids:
                payload = self.events[str(amendment_id)]["payload"]
                kind = payload.get("kind")
                if kind in {"fragment_add", "fragment_replace", "fragment_delete"}:
                    current_text = apply_fragment(payload, current_text)
                elif kind in {"full_text", "new_text"}:
                    current_text = str(payload["text"])
                else:
                    return False
        except (KeyError, ValueError):
            return False
        return (
            at_transition["status"] == "effective"
            and sha256_text(current_text) == at_transition["text_sha256"]
        )

    def expected_record(self, case: Mapping[str, Any]) -> dict[str, Any]:
        if case["evaluation_mode"] == "artifact_integrity":
            expected = {
                "status": "not_applicable",
                "provision_id": None,
                "query_date": case["query_date"],
                "version_id": None,
                "effective_from": None,
                "effective_to": None,
                "text_sha256": None,
                "amendment_ids": [],
                "provenance": None,
            }
        else:
            expected = self.evaluate(str(case["provision_id"]), str(case["query_date"]))
        basis_hash = stable_sha256(case["basis"])
        return {
            "case_id": case["case_id"],
            "expected": expected,
            "oracle": {
                "method": ORACLE_METHOD,
                "resolver_used": False,
                "basis_sha256": basis_hash,
                "provenance_valid": self.provenance_is_valid(expected),
                "operation_semantics_valid": self.transition_semantics_are_valid(case),
            },
        }


def load_oracle_inputs(root: Path = ROOT) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    return (
        read_jsonl(root / "normalized" / "legal_provisions.jsonl"),
        read_jsonl(root / "temporal" / "provision_versions.jsonl"),
        read_jsonl(root / "temporal" / "amendment_events.jsonl"),
    )

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Construct half-open legal-provision versions and amendment edges."""

from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Mapping, Sequence

from src.amendments.mapper import ROOT, read_jsonl
from src.amendments.payload_parser import apply_fragment


RELATIONS = {
    "modify": "modifies",
    "replace": "replaces",
    "add": "adds",
    "repeal": "repeals",
    "rename": "renames",
    "renumber": "renumbers",
    "unresolved": "modifies",
}


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _parent_id(provision_id: str, scope: Mapping[str, Any]) -> str | None:
    if scope.get("point") is not None:
        return provision_id.rsplit("_PT_", 1)[0]
    if scope.get("clause") is not None:
        return provision_id.rsplit("_CL_", 1)[0]
    return None


def _new_identity_metadata(event: Mapping[str, Any]) -> dict[str, Any]:
    scope = event["target"]["scope"]
    provision_id = str(event["target"]["target_provision_id"])
    provision_type = "point" if scope.get("point") is not None else "clause" if scope.get("clause") is not None else "article"
    return {
        "document_id": event["target"]["document_id"],
        "provision_type": provision_type,
        "parent_provision_id": _parent_id(provision_id, scope),
        "hierarchy": {
            "part": None,
            "chapter": None,
            "section": None,
            "article": scope.get("article"),
            "clause": scope.get("clause"),
            "point": scope.get("point"),
        },
        "title": None,
        "text_scope": "self" if provision_type == "point" else "full",
    }


def _version(
    *,
    provision_id: str,
    number: int,
    metadata: Mapping[str, Any],
    text: str,
    effective_from: str,
    effective_to: str | None,
    source_kind: str,
    amendment_ids: Sequence[str],
    provenance: Mapping[str, Any],
) -> dict[str, Any]:
    return {
        "version_id": f"{provision_id}_V{number}",
        "provision_id": provision_id,
        "version_number": number,
        "document_id": metadata["document_id"],
        "provision_type": metadata["provision_type"],
        "parent_provision_id": metadata.get("parent_provision_id"),
        "hierarchy": metadata["hierarchy"],
        "title": metadata.get("title"),
        "text_scope": metadata.get("text_scope", "full"),
        "text": text,
        "text_sha256": sha256_text(text),
        "effective_from": effective_from,
        "effective_to": effective_to,
        "interval_semantics": "half_open",
        "source_kind": source_kind,
        "amendment_ids": list(amendment_ids),
        "provenance": dict(provenance),
    }


def _apply_event(text: str, event: Mapping[str, Any]) -> str:
    payload = event["payload"]
    kind = payload.get("kind")
    if kind in {"fragment_add", "fragment_replace", "fragment_delete"}:
        return apply_fragment(payload, text)
    if kind in {"full_text", "new_text"}:
        payload_text = payload.get("text")
        if not isinstance(payload_text, str) or not payload_text.strip():
            raise ValueError(f"{event['amendment_id']}: empty temporal payload")
        return payload_text
    if kind == "repeal":
        return text
    raise ValueError(f"{event['amendment_id']}: unsupported temporal payload {kind!r}")


def _edge(event: Mapping[str, Any]) -> dict[str, Any]:
    target = event["target"]
    target_node = target.get("target_provision_id") or target.get("proposed_provision_id")
    if not target_node:
        prefix = "EXTERNAL" if target["preexistence"] == "external" else "NONCANONICAL"
        target_node = f"{prefix}:{target['document_id']}:{event['amendment_id']}"
    return {
        "edge_id": f"EDGE_{event['amendment_id']}",
        "amendment_id": event["amendment_id"],
        "source_provision_id": event["source"]["provision_id"],
        "target_node_id": target_node,
        "target_document_id": target["document_id"],
        "relation": RELATIONS[event["operation"]],
        "effective_from": event["effective_from"],
        "resolution": target["resolution"],
        "preexistence": target["preexistence"],
        "provenance": {
            "source_spans": event["evidence"]["source_spans"],
            "source_text_sha256": event["evidence"]["source_text_sha256"],
        },
    }


def build_temporal_graph(
    events: Sequence[Mapping[str, Any]],
    canonical_provisions: Sequence[Mapping[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    canonical = {str(row["provision_id"]): row for row in canonical_provisions}
    applicable = [
        event
        for event in events
        if event["target"]["preexistence"] in {"existing", "new"}
        and event["target"]["resolution"] in {"resolved", "partial"}
    ]
    grouped: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for event in applicable:
        grouped[str(event["target"]["target_provision_id"])].append(event)

    versions: list[dict[str, Any]] = []
    repealed_ids: set[str] = set()
    for provision_id in sorted(grouped):
        target_events = sorted(
            grouped[provision_id],
            key=lambda row: (row["effective_from"], row["amendment_id"]),
        )
        by_date: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
        for event in target_events:
            by_date[str(event["effective_from"])].append(event)
        dates = sorted(by_date)
        first_event = target_events[0]
        existing = first_event["target"]["preexistence"] == "existing"
        if existing:
            original = canonical.get(provision_id)
            if not original:
                raise ValueError(f"expected-existing target missing during temporal build: {provision_id}")
            metadata = original
            current_text = str(original["text"])
            current_from = str(original["temporal"]["effective_from"])
            versions.append(_version(
                provision_id=provision_id,
                number=1,
                metadata=metadata,
                text=current_text,
                effective_from=current_from,
                effective_to=dates[0],
                source_kind="phase2_original",
                amendment_ids=[],
                provenance={
                    "canonical_provision_id": provision_id,
                    "canonical_text_sha256": sha256_text(current_text),
                    "canonical_source_spans": original.get("source_spans", []),
                    "canonical_temporal_source": original.get("temporal", {}).get("source"),
                    "hierarchy_policy": "exact_target_only_no_implicit_child_propagation",
                },
            ))
            version_number = 2
        else:
            metadata = _new_identity_metadata(first_event)
            current_text = ""
            version_number = 1

        for date_index, effective_date in enumerate(dates):
            date_events = by_date[effective_date]
            structural_repeals = [
                event for event in date_events
                if event["operation"] == "repeal" and event["payload"].get("kind") == "repeal"
            ]
            if structural_repeals:
                if len(structural_repeals) != len(date_events):
                    raise ValueError(f"{provision_id}: repeal conflicts with another same-date operation")
                repealed_ids.add(provision_id)
                break
            for event in date_events:
                current_text = _apply_event(current_text, event)
            next_date = dates[date_index + 1] if date_index + 1 < len(dates) else None
            versions.append(_version(
                provision_id=provision_id,
                number=version_number,
                metadata=metadata,
                text=current_text,
                effective_from=effective_date,
                effective_to=next_date,
                source_kind="amendment",
                amendment_ids=[str(event["amendment_id"]) for event in date_events],
                provenance={
                    "source_provision_ids": sorted({event["source"]["provision_id"] for event in date_events}),
                    "source_document_ids": sorted({event["source"]["document_id"] for event in date_events}),
                    "source_spans": [span for event in date_events for span in event["evidence"]["source_spans"]],
                    "hierarchy_policy": "exact_target_only_no_implicit_child_propagation",
                },
            ))
            version_number += 1

    edges = [_edge(event) for event in events]
    relation_counts = Counter(edge["relation"] for edge in edges)
    existing_ids = {
        event["target"]["target_provision_id"]
        for event in applicable if event["target"]["preexistence"] == "existing"
    }
    new_ids = {
        event["target"]["target_provision_id"]
        for event in applicable if event["target"]["preexistence"] == "new"
    }
    stats = {
        "events": len(events),
        "applicable_in_corpus_events": len(applicable),
        "existing_provisions_affected": len(existing_ids),
        "original_versions": sum(row["source_kind"] == "phase2_original" for row in versions),
        "amended_versions": sum(row["source_kind"] == "amendment" and row["version_number"] > 1 for row in versions),
        "new_provision_identities": len(new_ids),
        "repealed_provisions": len(repealed_ids),
        "fragment_modification_events": sum(
            str(event["payload"].get("kind", "")).startswith("fragment_")
            and event["target"]["preexistence"] == "existing"
            for event in events
        ),
        "versions": len(versions),
        "edges": len(edges),
        "edge_relations": dict(sorted(relation_counts.items())),
        "repealed_provision_ids": sorted(repealed_ids),
    }
    return versions, edges, stats


def _write_jsonl(path: Path, rows: Sequence[Mapping[str, Any]]) -> None:
    with path.open("w", encoding="utf-8") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def _file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_temporal_outputs(
    versions: Sequence[Mapping[str, Any]],
    edges: Sequence[Mapping[str, Any]],
    stats: Mapping[str, Any],
) -> dict[str, Any]:
    temporal = ROOT / "temporal"
    temporal.mkdir(exist_ok=True)
    versions_path = temporal / "provision_versions.jsonl"
    edges_path = temporal / "temporal_edges.jsonl"
    _write_jsonl(versions_path, versions)
    _write_jsonl(edges_path, edges)
    events_path = temporal / "amendment_events.jsonl"
    manifest = {
        "schema_version": "0.1",
        "build_method": "deterministic_half_open_temporal_graph",
        "interval_semantics": "[effective_from,effective_to)",
        "statistics": dict(stats),
        "artifacts": {
            "amendment_events.jsonl": {"records": stats["events"], "sha256": _file_sha256(events_path)},
            "provision_versions.jsonl": {"records": len(versions), "sha256": _file_sha256(versions_path)},
            "temporal_edges.jsonl": {"records": len(edges), "sha256": _file_sha256(edges_path)},
        },
        "status": "BUILT",
    }
    (ROOT / "metadata" / "temporal_graph_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (temporal / "README.md").write_text(
        "# Legal Temporal Graph v0.1\n\n"
        "This directory contains source-derived amendment events, half-open legal "
        "provision versions, and amendment edges. Existing targets retain an exact "
        "Phase 2 V1; added targets begin at their amendment effective date; repeals "
        "close the preceding version without creating empty text.\n\n"
        "Intervals use `[effective_from, effective_to)` semantics. The resolver returns "
        "`not_yet_effective`, `effective`, `repealed`, `not_found`, or `ambiguous`.\n",
        encoding="utf-8",
    )
    return manifest


def load_build_inputs() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    return (
        read_jsonl(ROOT / "temporal" / "amendment_events.jsonl"),
        read_jsonl(ROOT / "normalized" / "legal_provisions.jsonl"),
    )

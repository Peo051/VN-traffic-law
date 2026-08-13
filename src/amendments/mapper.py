#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Source-derived amendment event mapping and report generation."""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any, Iterable, Mapping, Optional, Sequence

from .operation_parser import operation_for_scope, parse_operation
from .payload_parser import fragment_match_count, parse_payload
from .reference_parser import (
    SIGNED_REFERENCE_CORRECTIONS,
    article_context,
    clause_context,
    is_noncanonical_reference,
    operation_header,
    parse_target_scopes,
    source_leaf_operations,
    split_lettered_suboperations,
)
from .target_resolver import TargetResolver


ROOT = Path(__file__).resolve().parents[2]
AMENDMENT_SOURCES = (
    "LAW_118_2025",
    "ND_238_2026",
    "ND_241_2026",
    "LAW_112_2025",
)

SOURCE_CONFIG: dict[str, dict[str, Any]] = {
    "ND_238_2026": {
        "target_document_id": "ND_168_2024",
        "operative_articles": range(1, 20),
    },
    "ND_241_2026": {
        "target_document_id": "ND_165_2024",
        "operative_articles": range(1, 26),
    },
}

LAW118_TARGETS: dict[int, dict[str, Optional[str]]] = {
    1: {"document_id": "EXT_LAW_CANH_VE", "number": None},
    2: {"document_id": "EXT_LAW_NHAP_XUAT_CANH_CU_TRU", "number": None},
    3: {"document_id": "EXT_LAW_XUAT_NHAP_CANH_CONG_DAN", "number": None},
    4: {"document_id": "EXT_LAW_CU_TRU", "number": None},
    5: {"document_id": "EXT_LAW_CAN_CUOC", "number": None},
    6: {"document_id": "EXT_LAW_AN_NINH_TRAT_TU_CO_SO", "number": None},
    7: {"document_id": "LAW_36_2024", "number": "36/2024/QH15"},
    8: {"document_id": "LAW_35_2024", "number": "35/2024/QH15"},
    9: {"document_id": "EXT_LAW_QUAN_LY_VU_KHI", "number": None},
    10: {"document_id": "EXT_LAW_PCCC_CNCH", "number": None},
}


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def _registry() -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    registry = json.loads((ROOT / "metadata" / "documents.json").read_text(encoding="utf-8"))
    return registry, {row["document_id"]: row for row in registry["documents"]}


def _source_records(document_id: str) -> list[dict[str, Any]]:
    return read_jsonl(ROOT / "normalized" / "documents" / f"{document_id}.jsonl")


def _target_number(document_id: str, documents: Mapping[str, Mapping[str, Any]]) -> Optional[str]:
    document = documents.get(document_id)
    return str(document.get("number")) if document and document.get("number") else None


def _effective(source: Mapping[str, Any], document: Mapping[str, Any]) -> tuple[str, str]:
    source_date = source.get("temporal", {}).get("effective_from")
    document_date = document.get("effective_from")
    if source_date:
        basis = (
            "source_provision_effective_exception"
            if source_date != document_date
            else "source_provision_document_default"
        )
        return str(source_date), basis
    return str(document_date), "document_effective_date"


def _source_page(source: Mapping[str, Any]) -> Optional[int]:
    spans = source.get("source_spans") or []
    return spans[0].get("page_start") if spans else None


def _preexistence(operation: str, external: bool, noncanonical: bool) -> str:
    if external:
        return "external"
    if noncanonical:
        return "noncanonical"
    return "new" if operation == "add" else "existing"


def _event(
    *,
    source_document: Mapping[str, Any],
    source: Mapping[str, Any],
    source_text: str,
    suboperation_index: Optional[int],
    operation: str,
    operation_basis: str,
    target_document_id: str,
    target_document_number: Optional[str],
    scope: Mapping[str, Any],
    preexistence: str,
    resolver: TargetResolver,
    reference_basis: str = "deterministic_source_grammar",
) -> dict[str, Any]:
    payload = parse_payload(source_text, operation, scope=scope)
    fragment = str(payload.get("kind", "")).startswith("fragment_")
    resolution = resolver.resolve(
        document_id=target_document_id,
        scope=scope,
        preexistence=preexistence,
        fragment=fragment,
    )
    effective_from, effective_basis = _effective(source, source_document)
    event = {
        "amendment_id": None,
        "source": {
            "document_id": source_document["document_id"],
            "provision_id": source["provision_id"],
        },
        "operation": operation,
        "target": {
            "document_id": target_document_id,
            "document_number": target_document_number,
            "scope": dict(scope),
            "target_provision_id": resolution.target_provision_id,
            "proposed_provision_id": resolution.proposed_provision_id,
            "resolution": resolution.resolution,
            "resolution_basis": resolution.resolution_basis,
            "preexistence": preexistence,
        },
        "effective_from": effective_from,
        "effective_date_basis": effective_basis,
        "payload": payload,
        "evidence": {
            "source_spans": source.get("source_spans", []),
            "source_page": _source_page(source),
            "source_text_sha256": hashlib.sha256(source_text.encode("utf-8")).hexdigest(),
            "reference_basis": reference_basis,
        },
        "parse": {
            "method": "deterministic_vietnamese_legal_grammar",
            "version": "0.1",
            "confidence": 1.0 if operation != "unresolved" else 0.0,
            "operation_basis": operation_basis,
            "suboperation_index": suboperation_index,
        },
    }
    target_id = resolution.target_provision_id
    target_record = resolver.provisions.get(str(target_id)) if target_id else None
    if fragment and target_record:
        match_count = fragment_match_count(
            event["payload"], str(target_record.get("text") or "")
        )
        if match_count == 0 and target_record.get("provision_type") == "point":
            original_target_id = str(target_id)
            candidates = [
                row
                for row in resolver.provisions.values()
                if row.get("provision_type") == "point"
                and row.get("parent_provision_id") == target_record.get("parent_provision_id")
                and fragment_match_count(event["payload"], str(row.get("text") or ""))
            ]
            referenced_point = str(scope.get("point") or "")
            preferred = [
                row for row in candidates
                if referenced_point == "đ" and row.get("hierarchy", {}).get("point") == "d"
            ]
            corrected = preferred[0] if len(preferred) == 1 else candidates[0] if len(candidates) == 1 else None
            if corrected:
                corrected_id = str(corrected["provision_id"])
                event["target"]["target_provision_id"] = corrected_id
                event["target"]["scope"] = dict(scope)
                event["target"]["scope"]["point"] = corrected.get("hierarchy", {}).get("point")
                event["target"]["resolution_basis"] = "unique_fragment_match_corrected_source_reference_ocr"
                event["evidence"]["source_referenced_target_id"] = original_target_id
                event["evidence"]["reference_basis"] += "+unique_fragment_match"
                target_record = corrected
                match_count = fragment_match_count(event["payload"], str(corrected.get("text") or ""))
        event["payload"]["fragment_match_count"] = match_count
    return event


def _context_article(
    article: Mapping[str, Any],
    source: Mapping[str, Any],
    parent_clause: Optional[Mapping[str, Any]],
) -> Optional[str]:
    return article_context(parent_clause) or article_context(source) or article_context(article)


def _map_nd(
    document_id: str,
    source_document: Mapping[str, Any],
    source_records: Sequence[Mapping[str, Any]],
    documents: Mapping[str, Mapping[str, Any]],
    resolver: TargetResolver,
) -> tuple[list[dict[str, Any]], int]:
    config = SOURCE_CONFIG[document_id]
    target_document_id = str(config["target_document_id"])
    events: list[dict[str, Any]] = []
    leaves = source_leaf_operations(source_records, config["operative_articles"])
    for article, source, parent_clause in leaves:
        header = operation_header(source)
        parsed = parse_operation(header, parent_context=operation_header(parent_clause) if parent_clause else None)
        noncanonical = is_noncanonical_reference(header)
        correction = SIGNED_REFERENCE_CORRECTIONS.get(str(source["provision_id"]))
        if correction:
            scopes = correction["scopes"]
            reference_basis = str(correction["basis"])
        elif noncanonical:
            scopes = [{"description": header}]
            reference_basis = "deterministic_noncanonical_grammar"
        else:
            scopes = parse_target_scopes(
                header,
                article_hint=_context_article(article, source, parent_clause),
                clause_hint=clause_context(parent_clause) or clause_context(article),
                new_structure=parsed.new_structure,
            )
            reference_basis = "deterministic_source_grammar"
        if not scopes:
            scopes = [{"description": header}]
        for scope in scopes:
            scoped_operation = operation_for_scope(parsed, header, scope)
            target_surface_noncanonical = noncanonical or scope.get("article") is None
            preexistence = _preexistence(
                scoped_operation.operation,
                external=False,
                noncanonical=target_surface_noncanonical,
            )
            events.append(_event(
                source_document=source_document,
                source=source,
                source_text=str(source.get("text") or header),
                suboperation_index=None,
                operation=scoped_operation.operation,
                operation_basis=scoped_operation.basis,
                target_document_id=target_document_id,
                target_document_number=_target_number(target_document_id, documents),
                scope=scope,
                preexistence=preexistence,
                resolver=resolver,
                reference_basis=reference_basis,
            ))
    return events, len(leaves)


def _map_law118(
    source_document: Mapping[str, Any],
    source_records: Sequence[Mapping[str, Any]],
    documents: Mapping[str, Mapping[str, Any]],
    resolver: TargetResolver,
) -> tuple[list[dict[str, Any]], int]:
    events: list[dict[str, Any]] = []
    leaves = source_leaf_operations(source_records, range(1, 11))
    for article, source, parent_clause in leaves:
        article_number = int(str(article["hierarchy"]["article"]))
        target_config = LAW118_TARGETS[article_number]
        target_document_id = str(target_config["document_id"])
        external = target_document_id.startswith("EXT_")
        header = operation_header(source)
        parsed = parse_operation(header, parent_context=operation_header(parent_clause) if parent_clause else None)
        scopes = parse_target_scopes(
            header,
            article_hint=_context_article(article, source, parent_clause),
            clause_hint=clause_context(parent_clause) or clause_context(article),
            new_structure=parsed.new_structure,
        )
        if not scopes:
            scopes = [{"description": header}]
        for scope in scopes:
            scoped_operation = operation_for_scope(parsed, header, scope)
            noncanonical = scope.get("article") is None
            events.append(_event(
                source_document=source_document,
                source=source,
                source_text=str(source.get("text") or header),
                suboperation_index=None,
                operation=scoped_operation.operation,
                operation_basis=scoped_operation.basis,
                target_document_id=target_document_id,
                target_document_number=(
                    target_config.get("number") or _target_number(target_document_id, documents)
                ),
                scope=scope,
                preexistence=_preexistence(scoped_operation.operation, external, noncanonical),
                resolver=resolver,
            ))

    # Article 11 Clause 3 independently amends the external fee-and-charge law.
    clause3 = next(
        row for row in source_records if row["provision_id"] == "LAW_118_2025_ART_11_CL_3"
    )
    parsed = parse_operation(str(clause3["text"]))
    events.append(_event(
        source_document=source_document,
        source=clause3,
        source_text=str(clause3["text"]),
        suboperation_index=None,
        operation=parsed.operation,
        operation_basis=parsed.basis,
        target_document_id="EXT_LAW_PHI_LE_PHI",
        target_document_number="97/2015/QH13",
        scope={"description": operation_header(clause3)},
        preexistence="external",
        resolver=resolver,
    ))
    return events, len(leaves) + 1


def _external_document_identity(text: str, clause_number: Any) -> tuple[str, Optional[str]]:
    number_match = re.search(r"số\s+(\d{1,3}/\d{4}/[A-ZĐ-]+)", text, re.IGNORECASE)
    number = number_match.group(1).upper() if number_match else None
    if number:
        slug = re.sub(r"[^A-Z0-9]+", "_", number.replace("Đ", "D")).strip("_")
        return f"EXT_{slug}", number
    return f"EXT_LAW112_ART55_CL_{clause_number}", None


def _map_law112(
    source_document: Mapping[str, Any],
    source_records: Sequence[Mapping[str, Any]],
    resolver: TargetResolver,
) -> tuple[list[dict[str, Any]], int]:
    clauses = [
        row
        for row in source_records
        if row.get("provision_type") == "clause"
        and str(row.get("hierarchy", {}).get("article")) == "55"
    ]
    events: list[dict[str, Any]] = []
    for clause in clauses:
        text = str(clause.get("text") or "")
        document_id, number = _external_document_identity(text, clause["hierarchy"]["clause"])
        suboperations = split_lettered_suboperations(text)
        if not suboperations:
            suboperations = [text]
        for sub_index, suboperation in enumerate(suboperations, start=1):
            parsed = parse_operation(suboperation, parent_context=operation_header(clause))
            scopes = parse_target_scopes(
                suboperation,
                article_hint=article_context(clause),
                clause_hint=clause_context(clause),
                new_structure=parsed.new_structure,
            )
            if not scopes:
                scopes = [{"description": suboperation}]
            for scope in scopes:
                scoped_operation = operation_for_scope(parsed, suboperation, scope)
                events.append(_event(
                    source_document=source_document,
                    source=clause,
                    source_text=suboperation,
                    suboperation_index=sub_index,
                    operation=scoped_operation.operation,
                    operation_basis=scoped_operation.basis,
                    target_document_id=document_id,
                    target_document_number=number,
                    scope=scope,
                    preexistence="external",
                    resolver=resolver,
                ))
    return events, len(clauses)


def _review_items(events: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    review: list[dict[str, Any]] = []
    for event in events:
        target = event["target"]
        payload = event["payload"]
        issue = None
        severity = "error"
        if event["operation"] == "unresolved" and target["preexistence"] != "external":
            issue = "unresolved_operation"
        elif target["resolution"] == "missing":
            issue = "missing_target_provision"
        elif target["resolution"] == "ambiguous":
            issue = (
                "unexpected_preexisting_addition"
                if target["resolution_basis"] == "unexpected_preexisting_addition"
                else "ambiguous_target"
            )
        elif payload.get("fragment_match_count") == 0:
            issue = "fragment_not_found"
        elif (
            isinstance(payload.get("fragment_match_count"), int)
            and payload["fragment_match_count"] > 1
            and payload.get("occurrence_policy") != "all_in_explicit_target_scope"
        ):
            issue = "fragment_multiple_matches"
        elif target["preexistence"] == "noncanonical":
            issue = "noncanonical_target"
            severity = "info"
        if issue:
            review.append({
                "amendment_id": event["amendment_id"],
                "source_document_id": event["source"]["document_id"],
                "source_provision_id": event["source"]["provision_id"],
                "issue_type": issue,
                "severity": severity,
                "target": target,
            })
    return review


def summarize_events(
    events: Sequence[Mapping[str, Any]],
    source_provisions_examined: Mapping[str, int],
) -> dict[str, Any]:
    def row_summary(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
        operations = Counter(str(row["operation"]) for row in rows)
        resolutions = Counter(str(row["target"]["resolution"]) for row in rows)
        preexistence = Counter(str(row["target"]["preexistence"]) for row in rows)
        existing = [row for row in rows if row["target"]["preexistence"] == "existing"]
        return {
            "events": len(rows),
            "source_provisions_examined": len({row["source"]["provision_id"] for row in rows}),
            "candidate_operations": len(rows),
            "operations": dict(sorted(operations.items())),
            "resolutions": dict(sorted(resolutions.items())),
            "preexistence": dict(sorted(preexistence.items())),
            "expected_existing": len(existing),
            "existing_resolved": sum(row["target"]["resolution"] in {"resolved", "partial"} for row in existing),
            "existing_missing": sum(row["target"]["resolution"] == "missing" for row in existing),
            "new_targets": preexistence.get("new", 0),
            "external": preexistence.get("external", 0),
            "noncanonical": preexistence.get("noncanonical", 0),
            "ambiguous": resolutions.get("ambiguous", 0),
            "missing": resolutions.get("missing", 0),
            "unresolved": operations.get("unresolved", 0),
        }

    by_source = {}
    for source_id in AMENDMENT_SOURCES:
        rows = [row for row in events if row["source"]["document_id"] == source_id]
        if rows:
            summary = row_summary(rows)
            summary["source_provisions_examined"] = source_provisions_examined.get(source_id, 0)
            by_source[source_id] = summary
    total = row_summary(events)
    total["source_provisions_examined"] = sum(source_provisions_examined.values())
    return {"total": total, "by_source_document": by_source}


def build_amendment_events(document_ids: Iterable[str]) -> tuple[list[dict[str, Any]], dict[str, Any], list[dict[str, Any]]]:
    selected = list(document_ids)
    invalid = sorted(set(selected) - set(AMENDMENT_SOURCES))
    if invalid:
        raise ValueError(f"unsupported amendment source(s): {', '.join(invalid)}")
    _, documents = _registry()
    provisions = read_jsonl(ROOT / "normalized" / "legal_provisions.jsonl")
    resolver = TargetResolver(provisions)
    all_events: list[dict[str, Any]] = []
    examined: dict[str, int] = {}
    for document_id in AMENDMENT_SOURCES:
        if document_id not in selected:
            continue
        source_document = documents[document_id]
        records = _source_records(document_id)
        if document_id in SOURCE_CONFIG:
            events, count = _map_nd(document_id, source_document, records, documents, resolver)
        elif document_id == "LAW_118_2025":
            events, count = _map_law118(source_document, records, documents, resolver)
        else:
            events, count = _map_law112(source_document, records, resolver)
        for index, event in enumerate(events, start=1):
            event["amendment_id"] = f"AMD_{document_id}_{index:04d}"
        all_events.extend(events)
        examined[document_id] = count

    review = _review_items(all_events)
    report = {
        "schema_version": "0.1",
        "mapping_method": "canonical_source_provisions_and_deterministic_legal_grammar",
        "qa_artifacts_used_for_construction": False,
        "sources_mapped": selected,
        "summary": summarize_events(all_events, examined),
        "review_summary": dict(sorted(Counter(row["severity"] for row in review).items())),
        "status": "PASS" if not any(row["severity"] == "error" for row in review) else "FAIL",
    }
    return all_events, report, review


def _mapping_markdown(report: Mapping[str, Any]) -> str:
    lines = [
        "# Amendment Mapping Report",
        "",
        f"Status: **{report['status']}**",
        "",
        "| source | events | existing resolved | new | partial | external | noncanonical | ambiguous | missing |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for source_id, row in report["summary"]["by_source_document"].items():
        lines.append(
            f"| {source_id} | {row['events']} | {row['existing_resolved']} | "
            f"{row['new_targets']} | {row['resolutions'].get('partial', 0)} | "
            f"{row['external']} | {row['noncanonical']} | {row['ambiguous']} | {row['missing']} |"
        )
    total = report["summary"]["total"]
    lines.extend([
        "",
        "## Totals",
        "",
        f"- Canonical amendment events: {total['events']}",
        f"- Missing expected-existing: {total['missing']}",
        f"- Ambiguous: {total['ambiguous']}",
        f"- Unresolved: {total['unresolved']}",
        f"- QA artifacts used for construction: {str(report['qa_artifacts_used_for_construction']).lower()}",
        "",
    ])
    return "\n".join(lines)


def write_mapping_outputs(
    events: Sequence[Mapping[str, Any]],
    report: Mapping[str, Any],
    review: Sequence[Mapping[str, Any]],
) -> None:
    temporal = ROOT / "temporal"
    metadata = ROOT / "metadata"
    temporal.mkdir(exist_ok=True)
    with (temporal / "amendment_events.jsonl").open("w", encoding="utf-8") as stream:
        for event in events:
            stream.write(json.dumps(event, ensure_ascii=False, separators=(",", ":")) + "\n")
    (metadata / "amendment_mapping_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (metadata / "amendment_mapping_report.md").write_text(
        _mapping_markdown(report), encoding="utf-8"
    )
    (metadata / "amendment_review_required.json").write_text(
        json.dumps(list(review), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

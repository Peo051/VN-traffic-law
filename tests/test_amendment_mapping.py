import json
from pathlib import Path

import pytest

from src.amendments.mapper import build_amendment_events
from src.amendments.operation_parser import parse_operation
from src.amendments.reference_parser import canonical_provision_id, parse_target_scopes
from src.amendments.target_resolver import TargetResolver


ROOT = Path(__file__).resolve().parents[1]


def _resolver_with_target():
    return TargetResolver([{"provision_id": "DOC_ART_1_CL_1"}])


def test_modify_requires_existing_target():
    result = TargetResolver([]).resolve(
        document_id="DOC", scope={"article": "1", "clause": "1"}, preexistence="existing"
    )
    assert result.resolution == "missing"


def test_replace_requires_existing_target():
    result = _resolver_with_target().resolve(
        document_id="DOC", scope={"article": "1", "clause": "1"}, preexistence="existing"
    )
    assert result.resolution == "resolved"


def test_repeal_requires_existing_target():
    result = TargetResolver([]).resolve(
        document_id="DOC", scope={"article": "1"}, preexistence="existing"
    )
    assert result.resolution == "missing"


def test_add_allows_missing_preexisting_target():
    result = TargetResolver([]).resolve(
        document_id="DOC", scope={"article": "1", "clause": "1a"}, preexistence="new"
    )
    assert result.resolution == "resolved"
    assert result.proposed_provision_id == "DOC_ART_1_CL_1A"


def test_noncanonical_target_does_not_fabricate_provision_id():
    result = TargetResolver([]).resolve(
        document_id="DOC", scope={"description": "Phụ lục I"}, preexistence="noncanonical"
    )
    assert result.resolution == "partial"
    assert result.target_provision_id is None
    assert result.proposed_provision_id is None


def test_uncertain_preexistence_blocks_in_corpus_mapping():
    with pytest.raises(ValueError, match="unsupported target preexistence"):
        TargetResolver([]).resolve(
            document_id="DOC", scope={"article": "1"}, preexistence="uncertain"
        )


def test_reference_parser_supports_multiple_points_and_article_suffix():
    scopes = parse_target_scopes(
        "Sửa đổi điểm a, điểm đ khoản 2 Điều 10a như sau:"
    )
    assert scopes == [
        {"article": "10a", "clause": "2", "point": "a"},
        {"article": "10a", "clause": "2", "point": "đ"},
    ]
    assert canonical_provision_id("DOC", "10a", "2", "đ") == "DOC_ART_10A_CL_2_PT_DD"


def test_operation_parser_distinguishes_fragment_delete_from_repeal():
    assert parse_operation('Bỏ cụm từ "cũ" tại khoản 1 Điều 2.').operation == "modify"
    assert parse_operation("Bãi bỏ khoản 1 Điều 2.").operation == "repeal"


def test_nd168_real_point_l_resolves_during_nd238_mapping():
    events, report, review = build_amendment_events(["ND_238_2026"])
    event = next(
        row for row in events
        if row["target"]["target_provision_id"] == "ND_168_2024_ART_3_CL_3_PT_L"
    )
    assert event["source"]["provision_id"] == "ND_238_2026_ART_1_CL_2"
    assert event["target"]["resolution"] == "resolved"
    assert report["status"] == "PASS"
    assert not [row for row in review if row["severity"] == "error"]


def test_nd238_source_parser_expands_two_independent_clause12_targets():
    events, _, _ = build_amendment_events(["ND_238_2026"])
    rows = [
        row for row in events
        if row["source"]["provision_id"] == "ND_238_2026_ART_19_CL_12"
    ]
    assert {row["target"]["target_provision_id"] for row in rows} == {
        "ND_168_2024_ART_32_CL_7_PT_B",
        "ND_168_2024_ART_32_CL_7_PT_D",
        "ND_168_2024_ART_32_CL_18_PT_DD",
    }


def test_nd241_noncanonical_count_and_no_canonical_ids():
    events, _, _ = build_amendment_events(["ND_241_2026"])
    rows = [row for row in events if row["target"]["preexistence"] == "noncanonical"]
    assert len(rows) == 7
    assert all(row["target"]["target_provision_id"] is None for row in rows)


def test_law112_never_maps_canonical_law35_events():
    events, report, review = build_amendment_events(["LAW_112_2025"])
    assert not [row for row in events if row["target"]["document_id"] == "LAW_35_2024"]
    assert report["status"] == "PASS"
    assert not [row for row in review if row["severity"] == "error"]


def test_amendment_event_schema_declares_required_semantics():
    schema = json.loads((ROOT / "metadata" / "amendment_event.schema.json").read_text(encoding="utf-8"))
    assert {"amendment_id", "source", "operation", "target", "effective_from", "payload", "evidence", "parse"} <= set(schema["required"])

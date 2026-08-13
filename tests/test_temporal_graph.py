import hashlib
import json
from datetime import date, timedelta
from pathlib import Path

from src.temporal.resolver import resolve_provision


ROOT = Path(__file__).resolve().parents[1]


def _read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def _events():
    return _read_jsonl(ROOT / "temporal" / "amendment_events.jsonl")


def _versions():
    return _read_jsonl(ROOT / "temporal" / "provision_versions.jsonl")


def test_add_target_becomes_temporal_identity():
    event = next(
        row for row in _events()
        if row["source"]["document_id"] == "ND_238_2026"
        and row["target"]["preexistence"] == "new"
    )
    provision_id = event["target"]["target_provision_id"]
    rows = [row for row in _versions() if row["provision_id"] == provision_id]
    assert len(rows) == 1
    assert rows[0]["source_kind"] == "amendment"
    assert rows[0]["effective_from"] == "2026-08-15"


def test_nd238_added_target_boundary_before_exact_after():
    event = next(
        row for row in _events()
        if row["source"]["document_id"] == "ND_238_2026"
        and row["target"]["preexistence"] == "new"
    )
    provision_id = event["target"]["target_provision_id"]
    effective = date.fromisoformat(event["effective_from"])
    statuses = [
        resolve_provision(provision_id, effective + timedelta(days=offset), _versions())["status"]
        for offset in (-1, 0, 1)
    ]
    assert statuses == ["not_yet_effective", "effective", "effective"]


def test_nd238_existing_target_boundary_before_exact_after():
    provision_id = "ND_168_2024_ART_3_CL_3_PT_L"
    effective = date(2026, 8, 15)
    results = [
        resolve_provision(provision_id, effective + timedelta(days=offset), _versions())
        for offset in (-1, 0, 1)
    ]
    assert [row["status"] for row in results] == ["effective", "effective", "effective"]
    assert [row["version"]["version_number"] for row in results] == [1, 2, 2]


def test_original_versions_preserve_phase2_text_hash():
    canonical = {row["provision_id"]: row for row in _read_jsonl(ROOT / "normalized" / "legal_provisions.jsonl")}
    originals = [row for row in _versions() if row["source_kind"] == "phase2_original"]
    assert originals
    for row in originals:
        text = canonical[row["provision_id"]]["text"]
        assert row["text"] == text
        assert row["text_sha256"] == hashlib.sha256(text.encode("utf-8")).hexdigest()


def test_repeal_closes_version_without_empty_replacement():
    event = next(
        row for row in _events()
        if row["operation"] == "repeal"
        and row["payload"]["kind"] == "repeal"
        and row["target"]["preexistence"] == "existing"
    )
    provision_id = event["target"]["target_provision_id"]
    effective = date.fromisoformat(event["effective_from"])
    assert resolve_provision(provision_id, effective, _versions())["status"] == "repealed"
    assert all(row["text"] for row in _versions() if row["provision_id"] == provision_id)


def test_temporal_intervals_are_half_open_and_nonoverlapping():
    grouped = {}
    for row in _versions():
        assert row["interval_semantics"] == "half_open"
        grouped.setdefault(row["provision_id"], []).append(row)
    for rows in grouped.values():
        rows.sort(key=lambda row: row["effective_from"])
        for before, after in zip(rows, rows[1:]):
            assert before["effective_to"] <= after["effective_from"]


def test_temporal_graph_manifest_is_validated():
    manifest = json.loads((ROOT / "metadata" / "temporal_graph_manifest.json").read_text(encoding="utf-8"))
    assert manifest["status"] == "PASS"
    assert manifest["validation"]["interval_overlaps"] == 0
    assert manifest["validation"]["v1_source_hash_errors"] == 0

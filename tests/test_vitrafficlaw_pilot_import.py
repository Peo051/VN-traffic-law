"""Import-only safeguards for raw pilot human-review evidence."""

from pathlib import Path

import pytest

from scripts.import_vitrafficlaw_pilot_reviews import (
    RawEvidenceConflict,
    import_reviews,
    validate_review_jsonl,
)


def _write_inputs(tmp_path: Path, *, count: int = 25, duplicate: bool = False):
    ids = [f"CASE_{index:02d}" for index in range(count)]
    if duplicate and ids:
        ids[-1] = ids[0]
    lines = [f'{{"review_case_id":"{case_id}","raw":"  keep spacing  "}}\r\n' for case_id in ids]
    r01 = tmp_path / "R01_reviewed.jsonl"
    r02 = tmp_path / "R02_filled.jsonl"
    r01.write_bytes("".join(lines).encode("utf-8"))
    r02.write_bytes("".join(lines).encode("utf-8"))
    summary = tmp_path / "R01_review_summary.md"
    summary.write_bytes(b"# R01 summary\r\n")
    alternate = tmp_path / "r02.txt"
    alternate.write_bytes(b"alternate R02 bytes\r\n")
    return r01, summary, r02, alternate


def test_import_preserves_bytes_and_alignment(tmp_path):
    r01, summary, r02, alternate = _write_inputs(tmp_path)
    result = import_reviews(r01_jsonl=r01, r01_summary=summary, r02_jsonl=r02, r02_alternate=alternate, repo_root=tmp_path)
    root = tmp_path / "benchmark" / "vitrafficlaw" / "human_review" / "pilot_v0.1_diagnostic"
    assert (root / "raw_annotations/R01/R01_first_pass.jsonl").read_bytes() == r01.read_bytes()
    assert (root / "raw_annotations/R01/R01_review_summary.md").read_bytes() == summary.read_bytes()
    assert (root / "raw_annotations/R02/R02_candidate_first_pass.jsonl").read_bytes() == r02.read_bytes()
    assert (root / "conflicting_artifacts/R02/R02_alternate_version.txt").read_bytes() == alternate.read_bytes()
    assert result["import_validation"]["pilot_case_alignment"] == "PASS"


def test_r01_requires_25_records(tmp_path):
    r01, summary, r02, alternate = _write_inputs(tmp_path, count=24)
    with pytest.raises(ValueError, match="requires 25 records"):
        import_reviews(r01_jsonl=r01, r01_summary=summary, r02_jsonl=r02, r02_alternate=alternate, repo_root=tmp_path)


def test_duplicate_case_id_detected(tmp_path):
    r01, _, _, _ = _write_inputs(tmp_path, duplicate=True)
    validation = validate_review_jsonl(r01, reviewer_label="R01")
    assert validation["record_count"] == 25
    assert validation["unique_case_id_count"] == 24
    assert validation["duplicate_case_ids"] == ["CASE_00"]


def test_existing_same_hash_is_idempotent_and_different_hash_blocks(tmp_path):
    r01, summary, r02, alternate = _write_inputs(tmp_path)
    import_reviews(r01_jsonl=r01, r01_summary=summary, r02_jsonl=r02, r02_alternate=alternate, repo_root=tmp_path)
    first = (tmp_path / "benchmark/vitrafficlaw/human_review/pilot_v0.1_diagnostic/raw_annotations/R01/R01_first_pass.jsonl").read_bytes()
    import_reviews(r01_jsonl=r01, r01_summary=summary, r02_jsonl=r02, r02_alternate=alternate, repo_root=tmp_path)
    assert first == r01.read_bytes()
    r01.write_bytes(r01.read_bytes().replace(b"CASE_00", b"CASE_XX", 1))
    with pytest.raises(RawEvidenceConflict, match="RAW_EVIDENCE_CONFLICT"):
        import_reviews(r01_jsonl=r01, r01_summary=summary, r02_jsonl=r02, r02_alternate=alternate, repo_root=tmp_path)


def test_human_gold_not_modified_and_adjudication_files_empty(tmp_path):
    r01, summary, r02, alternate = _write_inputs(tmp_path)
    gold = tmp_path / "benchmark/vitrafficlaw/cases/human_reviewed_gold.jsonl"
    gold.parent.mkdir(parents=True)
    gold.write_bytes(b"")
    import_reviews(r01_jsonl=r01, r01_summary=summary, r02_jsonl=r02, r02_alternate=alternate, repo_root=tmp_path)
    assert gold.read_bytes() == b""
    root = tmp_path / "benchmark/vitrafficlaw/human_review/pilot_v0.1_diagnostic"
    assert (root / "adjudication/adjudication_queue.jsonl").read_bytes() == b""
    assert (root / "adjudication/adjudication_decisions.jsonl").read_bytes() == b""

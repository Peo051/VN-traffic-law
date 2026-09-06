"""Unit tests for ViTrafficLawBench v0.1 missing-fact diagnostic pairs."""

import json
from pathlib import Path
import pytest

from src.benchmark.vitrafficlaw.models import ViTrafficLawCase

ROOT = Path(__file__).resolve().parents[1]


def _load_missing_fact_cases():
    fpath = ROOT / "benchmark" / "vitrafficlaw" / "diagnostics" / "missing_fact_pairs.jsonl"
    assert fpath.exists(), "missing_fact_pairs.jsonl missing"
    return {c.case_id: c for c in [ViTrafficLawCase.from_dict(json.loads(line)) for line in fpath.read_text(encoding="utf-8").splitlines() if line.strip()]}


def test_speed_missing_fact_requires_abstention():
    cases = _load_missing_fact_cases()

    c_full = cases.get("CASE_MISSING_SPEED_COMPLETE")
    assert c_full is not None
    assert c_full.expected.status == "violation"
    assert len(c_full.expected.sanctions) == 1

    c_miss = cases.get("CASE_MISSING_SPEED_INCOMPLETE")
    assert c_miss is not None
    assert c_miss.expected.status == "insufficient_facts"
    assert "speed_excess" in c_miss.expected.missing_facts
    # Must not hallucinate a penalty tier when exact excess is missing
    assert len(c_miss.expected.sanctions) == 0


def test_alcohol_missing_metric_requires_abstention():
    cases = _load_missing_fact_cases()

    c_miss = cases.get("CASE_MISSING_ALCOHOL_INCOMPLETE")
    assert c_miss is not None
    assert c_miss.expected.status == "insufficient_facts"
    assert len(c_miss.expected.missing_facts) > 0
    assert len(c_miss.expected.sanctions) == 0


def test_child_restraint_missing_specs_requires_abstention():
    cases = _load_missing_fact_cases()

    c_miss = cases.get("CASE_MISSING_CHILD_INCOMPLETE")
    assert c_miss is not None
    assert c_miss.expected.status == "insufficient_facts"
    assert "child_age" in c_miss.expected.missing_facts
    assert "child_height" in c_miss.expected.missing_facts
    assert len(c_miss.expected.sanctions) == 0

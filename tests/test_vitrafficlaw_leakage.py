"""Unit tests for ViTrafficLawBench v0.1 leakage detection and split integrity."""

import json
from pathlib import Path
import pytest

from src.benchmark.vitrafficlaw.models import ViTrafficLawCase
from src.benchmark.vitrafficlaw.leakage_detector import LeakageDetector

ROOT = Path(__file__).resolve().parents[1]


def _load_split(name: str):
    fpath = ROOT / "benchmark" / "vitrafficlaw" / "splits" / f"{name}.jsonl"
    assert fpath.exists(), f"Split {name}.jsonl missing"
    return [ViTrafficLawCase.from_dict(json.loads(line)) for line in fpath.read_text(encoding="utf-8").splitlines() if line.strip()]


def test_baseline_splits_have_zero_leakage():
    train = _load_split("train")
    dev = _load_split("dev")
    test = _load_split("test_source_gold")

    detector = LeakageDetector()
    report = detector.audit_splits(train, dev, test)
    assert report["status"] == "PASS", f"Leakage audit failed: {report['findings']}"
    assert report["errors_count"] == 0


def test_leakage_detector_catches_duplicate_scenario():
    train = _load_split("train")
    dev = _load_split("dev")
    test = _load_split("test_source_gold")

    # Inject duplicate scenario into test
    mutated_test = [ViTrafficLawCase.from_dict(c.to_dict()) for c in test]
    mutated_test[0].scenario = train[0].scenario

    detector = LeakageDetector()
    report = detector.audit_splits(train, dev, mutated_test)
    assert report["status"] == "FAIL"
    assert any("duplicate" in f["issue_type"] for f in report["findings"])


def test_leakage_detector_catches_label_leakage():
    train = _load_split("train")
    dev = _load_split("dev")
    test = _load_split("test_source_gold")

    # Inject VIO_WRONG_LANE into a train scenario
    mutated_train = [ViTrafficLawCase.from_dict(c.to_dict()) for c in train]
    mutated_train[0].scenario += " Hành vi này phạm lỗi VIO_WRONG_LANE theo quy định."

    detector = LeakageDetector()
    report = detector.audit_splits(mutated_train, dev, test)
    assert report["status"] == "FAIL"
    assert any(f["issue_type"] == "label_leakage_in_scenario" for f in report["findings"])

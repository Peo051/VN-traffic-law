"""Validate the Phase 7.2a split and quarantine invariants."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.benchmark.vitrafficlaw.review_protocol import (  # noqa: E402
    METADATA,
    SPLITS,
    load_split_cases,
    validate_family_terminology,
    validate_split_integrity,
)


def main() -> int:
    splits = load_split_cases()
    split_manifest = json.loads((SPLITS / "split_manifest.json").read_text(encoding="utf-8"))
    review_manifest = json.loads((METADATA / "vitrafficlaw_human_review_manifest.json").read_text(encoding="utf-8"))
    errors = validate_split_integrity(splits, split_manifest=split_manifest)
    errors.extend(validate_family_terminology(review_manifest))
    result = {
        "status": "PASS" if not errors else "FAIL",
        "split_counts": {name: len(rows) for name, rows in splits.items()},
        "quarantine_case_count": len(splits["quarantine"]),
        "canonical_violation_family_count": review_manifest.get("canonical_violation_family_count"),
        "canonical_violation_families_represented": review_manifest.get("canonical_violation_families_represented"),
        "errors": errors,
    }
    print(json.dumps(result, ensure_ascii=False))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())

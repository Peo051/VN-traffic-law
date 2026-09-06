"""Validate Phase 7.2 annotation records and human-gold promotion gates."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.benchmark.vitrafficlaw.review_protocol import (  # noqa: E402
    CASES,
    HUMAN_REVIEW,
    validate_annotation_records,
    read_jsonl,
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--annotations", type=Path, default=None)
    parser.add_argument("--adjudicators", type=Path, default=None)
    args = parser.parse_args()
    records = read_jsonl(args.annotations) if args.annotations else []
    adjudicators = read_jsonl(args.adjudicators) if args.adjudicators else read_jsonl(HUMAN_REVIEW / "adjudication_queue.jsonl")
    cases = {row["case_id"]: row for path in (CASES / "generated_candidates.jsonl", CASES / "source_derived_gold.jsonl") for row in read_jsonl(path)}
    errors = validate_annotation_records(records, cases=cases, adjudicator_records=adjudicators)
    human_gold = sum(1 for row in records if row.get("workflow_state") == "human_gold")
    result = {"status": "PASS" if not errors else "FAIL", "annotation_count": len(records), "human_gold_count": human_gold, "errors": errors}
    print(json.dumps(result, ensure_ascii=False))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())


"""Calculate agreement when independent annotations are supplied."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.benchmark.vitrafficlaw.review_protocol import agreement_report, read_jsonl  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--reviewer-a", type=Path)
    parser.add_argument("--reviewer-b", type=Path)
    args = parser.parse_args()
    report = agreement_report(read_jsonl(args.reviewer_a) if args.reviewer_a else [], read_jsonl(args.reviewer_b) if args.reviewer_b else [])
    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


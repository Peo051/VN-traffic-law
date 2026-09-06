"""Build an empty adjudication queue until two real annotations exist."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QUEUE = ROOT / "benchmark" / "vitrafficlaw" / "human_review" / "adjudication_queue.jsonl"


def main() -> None:
    QUEUE.parent.mkdir(parents=True, exist_ok=True)
    # No machine disagreement decisions are fabricated in Phase 7.2.
    QUEUE.write_text("", encoding="utf-8")
    print(json.dumps({"status": "PASS", "queued_cases": 0, "human_review_completed": False}))


if __name__ == "__main__":
    main()


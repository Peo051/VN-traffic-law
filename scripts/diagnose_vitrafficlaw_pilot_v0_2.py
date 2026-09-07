"""Recompute Pilot v0.2 reviewer-vs-reviewer diagnostics from derived files."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.benchmark.vitrafficlaw.human_review.pilot_v0_2 import (  # noqa: E402
    PILOT_REL,
    diagnostic_markdown,
    diagnose_v02,
    read_jsonl_bytes,
    write_json,
    write_jsonl,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Build diagnostic-only Pilot v0.2 agreement artifacts")
    parser.add_argument("--base-dir", type=Path, default=ROOT)
    args = parser.parse_args()
    root = args.base_dir.resolve()
    pilot = root / PILOT_REL
    normalized = {
        reviewer: read_jsonl_bytes((pilot / "normalized_annotations" / f"{reviewer}_normalized.jsonl").read_bytes())
        for reviewer in ("R01", "R02")
    }
    comparison, candidates = diagnose_v02(normalized)
    write_json(pilot / "diagnostic/pilot_v0.2_diagnostic_comparison.json", comparison)
    (pilot / "diagnostic/pilot_v0.2_diagnostic_comparison.md").write_text(diagnostic_markdown(comparison), encoding="utf-8")
    write_jsonl(pilot / "diagnostic/disagreement_candidates.jsonl", candidates)
    write_json(root / "metadata/vitrafficlaw_pilot_v0_2_diagnostic_agreement.json", comparison)
    (root / "metadata/vitrafficlaw_pilot_v0_2_diagnostic_agreement.md").write_text(diagnostic_markdown(comparison), encoding="utf-8")
    print({"status": "PASS", "diagnostic_only": comparison["diagnostic_only"], "cases": comparison["case_count"], "human_gold": comparison["human_gold"]})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


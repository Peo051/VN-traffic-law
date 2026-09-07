"""Freeze the already-prepared Pilot v0.2 package.

This command is deliberately not a sampler.  It validates the existing
sample, creates the two empty annotation directories, records immutable hashes,
and writes an auditable freeze report.  Once a freeze manifest exists, any
change to a protected benchmark or pilot artifact fails closed.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import subprocess
from pathlib import Path
from typing import Any

try:
    from scripts.validate_vitrafficlaw_pilot_v0_2_freeze import (
        CASE_COUNT,
        GUIDELINE_VERSION,
        PILOT_REL,
        REVIEWERS,
        ROOT,
        sha256_file,
        validate_freeze,
    )
except ModuleNotFoundError:  # Direct ``python scripts/<command>.py`` execution.
    from validate_vitrafficlaw_pilot_v0_2_freeze import (
        CASE_COUNT,
        GUIDELINE_VERSION,
        PILOT_REL,
        REVIEWERS,
        ROOT,
        sha256_file,
        validate_freeze,
    )


MANIFEST_NAME = "pilot_freeze_manifest.json"
VALIDATION_METADATA = Path("metadata/vitrafficlaw_pilot_v0_2_freeze_validation.json")
REPORT_PATH = Path("metadata/vitrafficlaw_pilot_v0_2_freeze_report.md")


def _git_value(root: Path, *args: str) -> str:
    try:
        return subprocess.check_output(["git", *args], cwd=root, text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def _write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _ensure_empty_annotation_dirs(root: Path) -> None:
    pilot = root / PILOT_REL
    for reviewer in REVIEWERS:
        directory = pilot / "raw_annotations" / reviewer
        directory.mkdir(parents=True, exist_ok=True)
        # A README keeps an otherwise empty directory in Git while making the
        # no-annotation state explicit.  Annotation JSONL files are forbidden.
        readme = directory / "README.md"
        if not readme.exists() and not list(directory.iterdir()):
            readme.write_text(
                "# Empty annotation directory\n\n"
                "Pilot v0.2 is frozen for human review. No annotation has started.\n",
                encoding="utf-8",
            )


def _short(value: str) -> str:
    return value[:7] if value and value != "unknown" else value


def _report(
    root: Path,
    validation: dict[str, Any],
    manifest: dict[str, Any],
    *,
    final_sha: str,
    pytest_status: str,
) -> str:
    commit_known = final_sha not in {"", "PENDING_COMMIT", "unknown"}
    ready = validation["status"] == "PASS" and commit_known
    push_status = "origin/main (verified after freeze commit)" if commit_known else "pending freeze commit"
    working_tree = "must be clean after documentation commit" if commit_known else "pending freeze commit"
    return f"""# Pilot v0.2 Freeze

Initial SHA: `{_short(str(manifest['benchmark_commit']))}`
Final SHA: `{final_sha}`

Cases:
25

Guideline:
0.2

Freshness:
{validation['freshness']['status']}

Generation defects included:
{len(validation['generation_defect_intersection'])}

Source-review defects included:
{len(validation['source_defect_intersection'])}

Semantic IDs exposed:
{validation['semantic_case_ids_exposed']}

Expected labels exposed:
{validation['expected_labels_exposed']}

R01 form SHA256:
{manifest['form_hashes']['R01']}

R02 form SHA256:
{manifest['form_hashes']['R02']}

Internal mapping SHA256:
{manifest['artifact_hashes']['internal_mapping']}

R01 annotations:
{validation['raw_annotation_counts']['R01']}

R02 annotations:
{validation['raw_annotation_counts']['R02']}

Pytest:
{pytest_status}

Commit:
chore: freeze ViTrafficLaw Pilot v0.2 review package

Push:
{push_status}

Working tree:
{working_tree}

READY_FOR_PILOT_V0_2 = {str(ready).lower()}
PILOT_V0_2_STARTED = false
PILOT_V0_2_COMPLETED = false
READY_FOR_FULL_HUMAN_REVIEW = false
HUMAN_GOLD = 0
FINAL_BENCHMARK_FROZEN = false

NEXT ACTION:
REAL R01/R02 HUMAN ANNOTATION

The reviewer forms are frozen and identical in opaque ID, scenario, and
event-date content. Do not alter the sample or begin annotation automatically.
"""


def freeze(root: Path = ROOT, *, final_sha: str = "PENDING_COMMIT", pytest_status: str = "PENDING_FINAL_GATE") -> dict[str, Any]:
    root = Path(root)
    pilot = root / PILOT_REL
    manifest_path = pilot / MANIFEST_NAME
    _ensure_empty_annotation_dirs(root)

    existing_manifest = manifest_path.exists()
    validation = validate_freeze(root, require_manifest=existing_manifest)
    if validation["status"] != "PASS":
        raise RuntimeError("Pilot v0.2 freeze gates failed:\n- " + "\n- ".join(validation["errors"]))

    if existing_manifest:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    else:
        benchmark_commit = _git_value(root, "rev-parse", "HEAD")
        mapping_path = pilot / "internal/pilot_case_mapping.json"
        form_hashes = {
            reviewer: sha256_file(pilot / "reviewer_forms" / f"{reviewer}.jsonl")
            for reviewer in REVIEWERS
        }
        manifest = {
            "benchmark_commit": benchmark_commit,
            "benchmark_commit_short": _short(benchmark_commit),
            "benchmark_version": validation["benchmark_version"],
            "pilot_version": "0.2",
            "guideline_version": GUIDELINE_VERSION,
            "sampling_seed": json.loads((pilot / "internal/sampling_manifest.json").read_text(encoding="utf-8")).get("selection_seed"),
            "case_count": CASE_COUNT,
            "opaque_ids": validation["opaque_ids"],
            "form_hashes": form_hashes,
            "artifact_hashes": {
                "R01": form_hashes["R01"],
                "R02": form_hashes["R02"],
                "internal_mapping": sha256_file(mapping_path),
                "freshness_audit": sha256_file(pilot / "internal/freshness_audit.json"),
                "sampling_manifest": sha256_file(pilot / "internal/sampling_manifest.json"),
                "guideline": sha256_file(root / "benchmark/vitrafficlaw/annotation/annotation_guideline_v0.2.md"),
            },
            "protected_artifact_hashes": validation["protected_artifact_hashes"],
            "freshness_audit_sha256": sha256_file(pilot / "internal/freshness_audit.json"),
            "internal_mapping_sha256": sha256_file(mapping_path),
            "source_defect_exclusion": {
                "source_review_defect_case_count": validation["source_review_defect_case_count"],
                "included_case_ids": validation["source_defect_intersection"],
                "included_count": len(validation["source_defect_intersection"]),
                "status": "PASS" if not validation["source_defect_intersection"] else "FAIL",
            },
            "raw_annotation_counts": validation["raw_annotation_counts"],
            "human_gold": 0,
            "created_at": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        }
        _write_json(manifest_path, manifest)
        validation = validate_freeze(root, require_manifest=True)
        if validation["status"] != "PASS":
            raise RuntimeError("Freeze manifest failed self-validation:\n- " + "\n- ".join(validation["errors"]))

    # Keep the validation record deterministic so rerunning the freeze command
    # cannot rewrite the frozen sample or alter its evidence hashes.
    _write_json(root / VALIDATION_METADATA, validation)
    report = _report(root, validation, manifest, final_sha=final_sha, pytest_status=pytest_status)
    (root / REPORT_PATH).write_text(report, encoding="utf-8")
    return {"status": validation["status"], "manifest": str(manifest_path), "report": str(root / REPORT_PATH), **validation}


def main() -> int:
    parser = argparse.ArgumentParser(description="Freeze and validate ViTrafficLaw Pilot v0.2")
    parser.add_argument("--base-dir", type=Path, default=ROOT)
    parser.add_argument("--final-sha", default="PENDING_COMMIT")
    parser.add_argument("--pytest-status", default="PENDING_FINAL_GATE")
    args = parser.parse_args()
    try:
        result = freeze(args.base_dir, final_sha=args.final_sha, pytest_status=args.pytest_status)
    except RuntimeError as exc:
        print(str(exc))
        return 1
    print(json.dumps({"status": result["status"], "manifest": result["manifest"], "report": result["report"], "cases": result["case_count"], "source_defect_intersection": result["source_defect_intersection"], "generation_defect_intersection": result["generation_defect_intersection"], "freshness": result["freshness"]["status"]}, ensure_ascii=False))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())

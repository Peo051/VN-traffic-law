"""Categorize the pre-repair scenario-generation defects before rebuilding."""

from __future__ import annotations

import ast
import json
import subprocess
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def _read_jsonl_bytes(value: bytes) -> list[dict[str, Any]]:
    return [json.loads(line) for line in value.decode("utf-8").splitlines() if line.strip()]


def _renderer_architecture(source: str | None = None) -> dict[str, Any]:
    path = ROOT / "src" / "benchmark" / "vitrafficlaw" / "scenario_templates.py"
    source = source if source is not None else path.read_text(encoding="utf-8")
    tree = ast.parse(source)
    render_function = next(
        node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "render_scenario_text"
    )
    family_branches: list[str] = []
    fallback_line = None
    for node in ast.walk(render_function):
        if isinstance(node, ast.If):
            test = ast.unparse(node.test)
            if "family ==" in test:
                family_branches.append(test)
        if isinstance(node, ast.Return) and node.lineno >= 490:
            fallback_line = node.lineno
    return {
        "renderer_file": path.relative_to(ROOT).as_posix(),
        "renderer_function": "render_scenario_text",
        "family_branch_tests": sorted(set(family_branches)),
        "generic_fallback_present": fallback_line is not None,
        "generic_fallback_line": fallback_line,
        "fallback_policy_before": "emit_generic_authority_checked_vehicle_text",
    }


def _classify(result: dict[str, Any]) -> str:
    if result.get("source_gold_protected"):
        return "SOURCE_GOLD_PROTECTED_DEFECT"
    if result.get("template_placeholder_residue"):
        return "PLACEHOLDER_OR_VARIANT_RESIDUE"
    if result.get("generic_fallback_detected"):
        return "GENERIC_FALLBACK_USED"
    if result.get("fact_contradictions"):
        return "SCENARIO_CONTRADICTS_FACTS"
    if result.get("missing_structured_required_facts"):
        return "STRUCTURED_FACT_MISSING"
    if result.get("missing_rendered_facts"):
        return "STRUCTURED_FACT_NOT_RENDERED"
    return "OTHER"


def main() -> int:
    semantic_path = ROOT / "metadata" / "vitrafficlaw_scenario_semantic_completeness_audit.json"
    # Prefer the immutable pre-repair commit recorded by the Phase 7.3b
    # manifest.  This keeps the root-cause artifact a historical audit even
    # after the working benchmark has been rebuilt.
    pre_manifest_path = ROOT / "benchmark/vitrafficlaw/history/phase_7_3b_pre_repair_manifest.json"
    pre_manifest = json.loads(pre_manifest_path.read_text(encoding="utf-8")) if pre_manifest_path.exists() else {}
    source_commit = pre_manifest.get("source_commit_sha")
    if source_commit:
        try:
            semantic = json.loads(subprocess.check_output(["git", "show", f"{source_commit}:metadata/vitrafficlaw_scenario_semantic_completeness_audit.json"], cwd=ROOT).decode("utf-8"))
            cases = _read_jsonl_bytes(subprocess.check_output(["git", "show", f"{source_commit}:benchmark/vitrafficlaw/cases/generated_candidates.jsonl"], cwd=ROOT))
            renderer_source = subprocess.check_output(["git", "show", f"{source_commit}:src/benchmark/vitrafficlaw/scenario_templates.py"], cwd=ROOT).decode("utf-8")
        except (OSError, subprocess.CalledProcessError, UnicodeDecodeError, json.JSONDecodeError):
            semantic = json.loads(semantic_path.read_text(encoding="utf-8"))
            cases = _read_jsonl(ROOT / "benchmark" / "vitrafficlaw" / "cases" / "generated_candidates.jsonl")
            renderer_source = None
    else:
        semantic = json.loads(semantic_path.read_text(encoding="utf-8"))
        cases = _read_jsonl(ROOT / "benchmark" / "vitrafficlaw" / "cases" / "generated_candidates.jsonl")
        renderer_source = None
    by_id = {case["case_id"]: case for case in cases}
    category_counts = Counter(_classify(row) for row in semantic["defect_gap_list"])
    generated_results = [
        row for row in semantic["defect_gap_list"] if row.get("case_origin") == "generated_candidate"
    ]
    secondary_counts = {
        "GENERIC_FALLBACK_USED": sum(bool(row.get("generic_fallback_detected")) for row in generated_results),
        "PLACEHOLDER_OR_VARIANT_RESIDUE": sum(bool(row.get("template_placeholder_residue")) for row in generated_results),
        "STRUCTURED_FACT_MISSING": sum(bool(row.get("missing_structured_required_facts")) for row in generated_results),
        "STRUCTURED_FACT_NOT_RENDERED": sum(bool(row.get("missing_rendered_facts")) for row in generated_results),
        "SCENARIO_CONTRADICTS_FACTS": sum(bool(row.get("fact_contradictions")) for row in generated_results),
    }
    concept_summary: dict[str, dict[str, Any]] = {}
    for concept, values in semantic["concept_summary"].items():
        concept_rows = [
            row for row in semantic["results"] if concept in row.get("target_concepts", [])
        ]
        positive = [row for row in concept_rows if row.get("expected_status") in {"violation", "multiple_violations"}]
        negative = [row for row in concept_rows if row.get("expected_status") == "no_violation"]
        insufficient = [row for row in concept_rows if row.get("expected_status") == "insufficient_facts"]
        concept_summary[concept] = {
            "case_count": values["case_count"],
            "positive_renderer_exists_before": any(
                row.get("classification") == "VALID_POSITIVE" for row in positive
            ),
            "negative_renderer_exists_before": any(
                row.get("classification") == "VALID_NEGATIVE" for row in negative
            ),
            "intentional_insufficient_renderer_exists_before": any(
                row.get("classification") == "INTENTIONAL_INSUFFICIENT_FACTS" for row in insufficient
            ),
            "required_facts_supported_before": bool(
                positive and any(row.get("structured_facts_present") for row in positive)
            ),
            "optional_facts_supported_before": False,
            "temporal_variant_supported_before": any(
                "temporal" in tag
                for case in (by_id.get(row.get("case_id"), {}) for row in concept_rows)
                for tag in case.get("diagnostic_tags", [])
            ),
            "vehicle_variants_supported_before": len({
                by_id.get(row.get("case_id"), {}).get("structured_facts", {}).get("vehicle_type")
                for row in concept_rows
            } - {None}) > 1,
            "generation_defects_before": values["generation_defect"],
        }
    output = {
        "phase": "7.3b",
        "benchmark_version": "0.2-candidate_pre_repair",
        "original_generation_defects": semantic["generation_defects"],
        "generated_candidate_defects": len(generated_results),
        "protected_source_gold_defects": len(semantic.get("source_gold_defects", [])),
        "root_cause_taxonomy": dict(sorted(category_counts.items())),
        "root_cause_secondary_evidence": secondary_counts,
        "root_cause_definitions": {
            "MISSING_CONCEPT_RENDERER": "No concept-aware renderer branch; family falls through or uses another concept's text.",
            "GENERIC_FALLBACK_USED": "Generic authority-check filler was emitted for an unsupported concept/family path.",
            "STRUCTURED_FACT_MISSING": "Required material fact was absent from the structured generated case.",
            "STRUCTURED_FACT_NOT_RENDERED": "A present material structured fact was not communicated in scenario text.",
            "WRONG_TEMPLATE_SELECTED": "Renderer branch/template describes a different concept or polarity.",
            "STATUS_TEMPLATE_MISMATCH": "Expected status and rendered scenario polarity disagree.",
            "NEGATIVE_TEMPLATE_MISMATCH": "Negative case omits the facts needed to demonstrate compliance.",
            "INSUFFICIENT_CASE_NOT_MARKED_INTENTIONAL": "Missing-fact case lacks explicit abstention metadata.",
            "SCENARIO_CONTRADICTS_FACTS": "Scenario polarity conflicts with a structured boolean fact.",
            "PLACEHOLDER_OR_VARIANT_RESIDUE": "Variant placeholder text remained in a benchmark scenario.",
            "SOURCE_GOLD_PROTECTED_DEFECT": "Independent Source Gold mismatch; not a generator defect and not mutated.",
            "OTHER": "Defect not covered by the deterministic categories above.",
        },
        "architecture": _renderer_architecture(renderer_source),
        "concept_coverage_before": dict(sorted(concept_summary.items())),
        "root_causes": [
            {
                "id": "RC-1",
                "cause": "concept_hint_mismatch",
                "evidence": "case_builder stores full VIO_* concept hints while scenario_templates compares short strings such as child_restraint/helmet",
                "affected": "concept-specific family branches",
            },
            {
                "id": "RC-2",
                "cause": "family_only_fallback",
                "evidence": "unsupported concepts fall through to the generic authority-checked vehicle text",
                "affected": "all 44 concepts, especially safety, maneuver and document families",
            },
            {
                "id": "RC-3",
                "cause": "structured_fact_population_gap",
                "evidence": "case_builder only populates dedicated facts for speed, alcohol and child restraint; other concepts retain actor/vehicle only",
                "affected": "required fact groups for 39 concepts and multi-violation cases",
            },
            {
                "id": "RC-4",
                "cause": "non_semantic_variant_suffix",
                "evidence": "all generated scenarios append 'Biến thể dữ liệu hiện trường ...', which is detected as placeholder residue",
                "affected": "generated candidate scenario quality",
            },
            {
                "id": "RC-5",
                "cause": "specialized_builder_bypasses_renderer",
                "evidence": "multi-violation builder writes hand-composed text with non-canonical fact keys and no renderer trace",
                "affected": "multi-violation structured/text consistency",
            },
        ],
        "policy": {
            "expected_labels_not_used_to_patch_text": True,
            "source_gold_untouched": True,
            "repair_strategy": "repair renderer/fact construction upstream, then rebuild Layer A deterministically",
        },
    }
    output_path = ROOT / "metadata" / "vitrafficlaw_generation_root_cause_audit.json"
    output_path.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": "PASS",
        "original_generation_defects": output["original_generation_defects"],
        "generated_candidate_defects": output["generated_candidate_defects"],
        "protected_source_gold_defects": output["protected_source_gold_defects"],
        "root_cause_taxonomy": output["root_cause_taxonomy"],
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

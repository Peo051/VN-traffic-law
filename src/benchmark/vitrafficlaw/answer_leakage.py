"""Deterministic scenario wording audit for ViTrafficLawBench.

The audit deliberately examines only the scenario text when deciding whether
wording is observational.  Expected answers, target concepts and split labels
are attached to the report as provenance after classification and never drive
the match decision.  Keeping the matcher in a dependency-free module also
lets the generation renderer fail closed before a prohibited sentence reaches
the benchmark artifacts.
"""

from __future__ import annotations

import hashlib
import re
from collections import Counter
from typing import Any, Iterable, Mapping


# Pattern ids are stable report/provenance identifiers.  The expressions are
# intentionally conservative: ordinary factual phrases such as "được kiểm
# tra" or a measured speed are observational and must not be blocked.
LEAKAGE_PATTERNS: tuple[tuple[str, str, str], ...] = (
    (
        "MATERIALITY_META_LANGUAGE",
        r"(?:thông tin|dữ kiện|sự việc)[^.;]{0,100}vật chất[^.;]{0,100}(?:kết luận|quyết định)",
        "materiality is asserted in the scenario rather than left for the reviewer",
    ),
    (
        "DIRECT_LEGAL_CONCLUSION",
        r"(?:chưa|không)\s+(?:(?:phát sinh|có)\s+)?vi\s+phạm|(?:không|chưa)\s+(?:có|đủ)\s+căn\s+cứ|cấu\s+thành\s+vi\s+phạm|vi\s+phạm\s+theo\s+(?:chế\s+độ|quy\s+định)",
        "the scenario states a legal outcome that should be inferred from facts and law",
    ),
    (
        "ANSWER_DIRECTION_HINT",
        r"(?:chưa|không)\s+đủ\s+(?:dữ\s+kiện|thông\s+tin|căn\s+cứ)[^.;]{0,80}(?:kết\s+luận|quyết\s+định|xác\s+định)|(?:đủ|thiếu)\s+(?:dữ\s+kiện|thông\s+tin|căn\s+cứ)[^.;]{0,80}(?:để|cho\s+phép)\s+(?:kết\s+luận|quyết\s+định|xác\s+định)|(?:là|được\s+xác\s+định\s+là)\s+thông\s+tin\s+vật\s+chất",
        "wording directs the reviewer toward insufficient-facts or another answer",
    ),
    (
        "TARGET_CONCEPT_HINT",
        r"\b(?:VIO|RULE|CASE)_[A-Z0-9_]+\b|target[_ -]?concept|expected[_ -]?status",
        "internal benchmark labels are visible in a reviewer scenario",
    ),
    (
        "SANCTION_HINT",
        r"(?:mức\s+phạt|phạt\s+tiền|phạt\s+từ|trừ\s+\d+\s*điểm|tước\s+quyền\s+sử\s+dụng\s+giấy\s+phép)",
        "the scenario supplies a sanction/evaluator cue instead of only the event facts",
    ),
    (
        "EVALUATOR_COMMENTARY",
        r"(?:theo\s+guideline|theo\s+hướng\s+dẫn|đáp\s+án|reviewer|evaluator|người\s+chấm|scenario[_ -]?quality|đánh\s+giá\s+scenario)",
        "review or evaluation commentary is embedded in the scenario",
    ),
)


_COMPILED = tuple((pid, re.compile(expr, re.IGNORECASE), why) for pid, expr, why in LEAKAGE_PATTERNS)


def scenario_sha256(text: str) -> str:
    """Return the canonical UTF-8 hash used by lineage and freshness audits."""

    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def find_prohibited_patterns(text: str) -> list[dict[str, str]]:
    """Find all prohibited wording occurrences in *text*.

    Results are sorted by pattern declaration order and match position so the
    output is deterministic across Python versions.
    """

    findings: list[dict[str, str]] = []
    for pattern_id, pattern, why in _COMPILED:
        for match in pattern.finditer(text or ""):
            findings.append(
                {
                    "pattern_id": pattern_id,
                    "matched_text": match.group(0),
                    "reason": why,
                }
            )
    return findings


def classify_scenario(text: str) -> dict[str, Any]:
    """Classify wording without consulting any expected answer fields."""

    findings = find_prohibited_patterns(text)
    pattern_ids = [item["pattern_id"] for item in findings]
    if "MATERIALITY_META_LANGUAGE" in pattern_ids or "ANSWER_DIRECTION_HINT" in pattern_ids:
        category = "ANSWER_LIKE_LEAKAGE"
    elif "DIRECT_LEGAL_CONCLUSION" in pattern_ids:
        category = "LEGAL_CONCLUSION_LEAKAGE"
    elif findings:
        category = "POTENTIAL_META_LANGUAGE"
    else:
        category = "CLEAN_OBSERVATIONAL"
    return {
        "category": category,
        "matched_patterns": pattern_ids,
        "matches": findings,
        "prohibited": bool(findings),
    }


def _concepts(row: Mapping[str, Any]) -> list[str]:
    expected = row.get("expected") or {}
    concepts = list(expected.get("violation_ids") or [])
    hint = str((row.get("structured_facts") or {}).get("concept_hint") or "")
    # This is report provenance only; it is intentionally not used by
    # classify_scenario/find_prohibited_patterns.
    if hint and hint not in concepts:
        concepts.append(hint)
    return sorted(set(concepts))


def audit_cases(cases: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """Audit every case and return a JSON-serialisable report.

    ``expected`` and generation metadata are copied only after the wording has
    been classified.  This keeps the audit boundary explicit and reviewable.
    """

    results: list[dict[str, Any]] = []
    for row in cases:
        wording = classify_scenario(str(row.get("scenario") or ""))
        quality = (row.get("generation") or {}).get("scenario_quality_status")
        origin = row.get("case_origin", "unknown")
        flagged = wording["category"] != "CLEAN_OBSERVATIONAL"
        # A generated case with prohibited wording is fail-closed regardless
        # of its expected status.  Source Gold is reported, but remains
        # protected evidence and is not silently rewritten.
        generation_defect = origin == "generated_candidate" and flagged
        if generation_defect:
            quality = "generation_defect"
        results.append(
            {
                "case_id": row.get("case_id"),
                "case_origin": origin,
                "scenario": row.get("scenario", ""),
                "scenario_sha256": scenario_sha256(str(row.get("scenario") or "")),
                "event_date": row.get("event_date"),
                "category": wording["category"],
                "matched_patterns": wording["matched_patterns"],
                "matches": wording["matches"],
                "flagged": flagged,
                "scenario_quality_status": quality,
                "generator_template_origin": {
                    "renderer_id": (row.get("generation") or {}).get("scenario_renderer_id"),
                    "renderer_version": (row.get("generation") or {}).get("renderer_version"),
                    "template_id": (row.get("generation") or {}).get("template_id"),
                    "scenario_family_id": (row.get("generation") or {}).get("scenario_family_id"),
                },
                "concept": _concepts(row),
                "status": (row.get("expected") or {}).get("status"),
                "recommended_action": (
                    "rebuild upstream renderer/template before eligibility"
                    if generation_defect
                    else "flag for source review; preserve protected evidence"
                    if flagged and origin == "source_derived_gold"
                    else "retain"
                ),
                "generation_defect": generation_defect,
            }
        )

    counts = Counter(row["category"] for row in results)
    generated = [row for row in results if row["case_origin"] == "generated_candidate"]
    source = [row for row in results if row["case_origin"] == "source_derived_gold"]
    return {
        "audit_version": "0.3",
        "audit_scope": "scenario_text_only_for_classification",
        "benchmark_cases_audited": len(results),
        "category_counts": {
            key: counts.get(key, 0)
            for key in (
                "CLEAN_OBSERVATIONAL",
                "POTENTIAL_META_LANGUAGE",
                "ANSWER_LIKE_LEAKAGE",
                "LEGAL_CONCLUSION_LEAKAGE",
            )
        },
        "generated_cases_audited": len(generated),
        "source_gold_cases_audited": len(source),
        "generated_eligible_leakage_count": sum(row["flagged"] for row in generated),
        "generated_generation_defect_count": sum(row["generation_defect"] for row in generated),
        "source_gold_flagged_count": sum(row["flagged"] for row in source),
        "taxonomy": [
            {
                "pattern_id": pattern_id,
                "regex": expression,
                "definition": definition,
            }
            for pattern_id, expression, definition in LEAKAGE_PATTERNS
        ],
        "results": results,
    }


def markdown_report(report: Mapping[str, Any], *, title: str = "ViTrafficLawBench answer-leakage audit") -> str:
    """Render the audit in a compact, human-reviewable Markdown form."""

    lines = [
        f"# {title}",
        "",
        "Classification uses scenario text only; expected answers are provenance, not matching input.",
        "",
        f"- Cases audited: **{report.get('benchmark_cases_audited', 0)}**",
        f"- Generated eligible leakage: **{report.get('generated_eligible_leakage_count', 0)}**",
        f"- Generated defects: **{report.get('generated_generation_defect_count', 0)}**",
        f"- Protected Source Gold flagged: **{report.get('source_gold_flagged_count', 0)}**",
        "",
        "## Category counts",
        "",
        "| Category | Cases |",
        "|---|---:|",
    ]
    for key, value in (report.get("category_counts") or {}).items():
        lines.append(f"| {key} | {value} |")
    flagged = [row for row in report.get("results", []) if row.get("flagged")]
    lines.extend(["", "## Flagged cases", ""])
    if not flagged:
        lines.append("No flagged scenario wording.")
    else:
        lines.extend(
            [
                "| Case | Origin | Category | Pattern(s) | Action |",
                "|---|---|---|---|---|",
            ]
        )
        for row in flagged:
            patterns = ", ".join(row.get("matched_patterns", []))
            lines.append(
                f"| {row.get('case_id')} | {row.get('case_origin')} | {row.get('category')} | {patterns} | {row.get('recommended_action')} |"
            )
    return "\n".join(lines) + "\n"

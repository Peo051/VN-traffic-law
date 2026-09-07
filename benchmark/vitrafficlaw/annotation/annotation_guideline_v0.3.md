# ViTrafficLawBench annotation guideline v0.3

This is a methodology correction after the Pilot v0.2 diagnostic. It is a
new guideline; `annotation_guideline_v0.2.md` and every v0.2 raw annotation
remain immutable. The v0.3 confirmation pilot is prepared but must not be
started automatically.

## 1. Primary task: `OPEN_WORLD_FULL_CASE_LEGAL_DECISION`

Read only the scenario and event date. Identify **all** traffic-law
violations supported by the stated facts. Do not assume that an unseen
generator target is the only issue, and do not add unstated facts. A reviewer
may record a legal-source check without deciding the source question.

### Exact status algorithm

1. Count legally supported violations in the complete case. If the count is
   two or more, use `multiple_violations`; if it is exactly one, use
   `violation`.
2. If the count is zero, ask whether a material unresolved issue is directly
   raised by the stated facts and could change whether a violation exists. If
   yes, use `insufficient_facts`; otherwise use `no_violation`.

Do not use `insufficient_facts` for merely hypothetical information. The
status is about existence of a violation, not about whether every sanction
detail is available.

## 2. Scenario quality and materiality

Record `scenario_quality_status` as `valid`, `ambiguous_but_reviewable`, or
`generation_defect`. Use `generation_defect` for a placeholder, internal
label, answer-like/evaluator language, semantically empty fallback, or a
structured fact that the scenario contradicts or silently omits. Do not
invent a legal answer for a generation defect.

A missing fact is **material** only when it is directly implicated by the
facts stated in the scenario and different plausible values would change the
legal conclusion about existence of a violation. A fact that would merely
improve confidence or determine a sanction tier is not automatically material.
List such facts in `material_missing_facts` only when the direct test is met.

## 3. Supported violations and sources

List every supported canonical concept in `supported_violations`. Keep
normative and sanction citations separate and mark `needs_source_check` when a
source, location classification, or legal branch is unresolved. Never infer
an expressway or emergency-lane classification solely from a place name.
Apply the provision effective on the event date and report
`temporal_applicability` as `applicable`, `not_yet_effective`, `expired`, or
`insufficient_temporal_information`.

## 4. Positive license policy

Treat an asserted attribute such as “GPLX còn hiệu lực” as true for that
attribute only. Unstated remaining points and the correct licence class are
`UNKNOWN`, not false. Unknown triggers `insufficient_facts` only when licence
compliance is directly raised and a different plausible value could change
whether the violation exists. An ordinary mention of a licence does not by
itself require abstention.

Keep `license_points_status` (`resolved`, `unknown`, or `not_applicable`)
separate from the numeric `license_points` value. Keep deprivation,
suspension, revocation, or withdrawal in separate fields
(`license_deprivation_months`, `license_suspension`, and `revocation` where
applicable); never convert those sanctions into points.

## 5. Violation versus sanction resolution

A violation may be established even when its exact sanction is conditional or
unknown. Record both fields:

- `violation_status`: the open-world case status above;
- `sanction_resolution_status`: `resolved`, `conditional`,
  `insufficient_facts`, or `not_applicable`.

For each supported violation, `fine_resolution` must state `exact`,
`conditional`, `insufficient_facts`, or `not_applicable`. For a conditional
fine, preserve every plausible `conditional_ranges` branch and the condition;
never force one branch and never aggregate fines across violations.

## 6. Reviewer fields and quality flags

The v0.3 annotation record contains `scenario_quality_status`,
`violation_status`, `sanction_resolution_status`, `supported_violations`, `material_missing_facts`,
`temporal_applicability`, `fine_resolution`, `license_points`,
`license_points_status`, `license_deprivation_months`, `license_suspension`,
`revocation`, `needs_source_check`, and
`guideline_issue_categories`. Use issue categories
`GUIDELINE_AMBIGUITY`, `FACT_INTERPRETATION`, `LEGAL_SOURCE_DIFFERENCE`,
`NORMALIZATION`, and `OTHER`. Do not write semantic case IDs, expected
answers, split/origin labels, target concepts, Rule KB outputs, or another
reviewer's decision into a blinded form.

## 7. Pilot governance and acceptance criteria

Pilot v0.3 has 20 fresh cases and two independent reviewers. Before review
starts, preregister: structural generation-defect consensus = 0,
answer-like scenario language = 0, reviewer-input leakage = 0; status exact
agreement >= 85% with Cohen's kappa >= 0.80; violation-set exact agreement >=
85%; temporal agreement >= 90%. Sanction-resolution agreement is reported
separately. No annotation, adjudication, Human Gold promotion, or full human
review is implied by a prepared package.

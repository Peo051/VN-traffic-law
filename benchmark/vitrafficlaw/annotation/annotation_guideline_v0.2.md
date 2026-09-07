# ViTrafficLawBench annotation guideline v0.2

This guideline defines the corrected diagnostic review protocol. Pilot v0.1
remains linked to guideline v0.1 and is not retroactively relabelled.

## Primary task: open-world full-case legal decision

Given only the scenario and event date, list **all legally supported traffic
violations in benchmark scope**. Reviewers must not assume that an internal
generator target is the only possible issue. `target_concept` is internal
metadata for sampling and diagnostics; it is never shown to a reviewer or a
model.

## Decision statuses

- `violation`: at least one violation is supported by the stated facts.
- `multiple_violations`: two or more supported violations; record each one
  separately.
- `no_violation`: no violation is supported by the scenario within the legal
  scope of this benchmark. It does not mean merely that one hidden target was
  not violated.
- `insufficient_facts`: a material fact is missing or genuinely ambiguous and
  prevents a reliable full-case decision.

A fact is **material** only when changing it could change the legal decision
for a plausible interpretation directly supported by the scenario. Do not ask
for hypothetical facts unrelated to the event. Unknown is distinct from false:
absence of a statement is not a negative fact.

## Scenario quality

Record one of `valid`, `ambiguous_but_reviewable`, or `generation_defect`.
Use `generation_defect` when the scenario is a semantically empty fallback,
contains a template placeholder, or drops a legally material structured fact.
Do not manufacture a violation decision for a generation defect; explain the
missing or contradictory fact instead.

## Violations, citations, and temporal applicability

Record canonical `VIO_*` concepts only when the scenario supports them. Record
normative and sanction provisions independently, with document/article/clause/
point components when known. Leave a citation unresolved rather than guessing.
Apply the law effective on the event date and mark temporal status explicitly
(`applicable`, `not_yet_effective`, `expired`, or
`insufficient_temporal_information`).

## Multi-violation sanctions

Each violation receives its own fine range, points, and sanction basis. Never
sum ranges to create a canonical aggregate fine. If an export contains an
aggregate amount, preserve it as a raw claim for adjudication only; it is not
scored as the canonical fine.

## Points versus suspension

`0` points means the applicable rule deducts zero points. `null` means unknown
or not supplied. A licence suspension, revocation, or withdrawal is a separate
sanction and must not be converted into points; preserve its text separately.

## Blind review IDs and evidence handling

Reviewer forms use opaque IDs such as `HR2_0001`. Do not write semantic case
IDs, split/origin names, expected labels, rule IDs, or target concepts into a
form. Raw pilot v0.1 evidence is immutable; normalization is a separate,
traceable layer and never Human Gold.

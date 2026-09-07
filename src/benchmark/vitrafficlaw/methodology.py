"""Small, deterministic helpers implementing the v0.3 review policy."""

from __future__ import annotations

from typing import Any, Mapping


def resolve_open_world_status(violation_count: int, *, material_unresolved: bool = False) -> str:
    """Apply the exact v0.3 status algorithm to a counted violation set."""

    if violation_count >= 2:
        return "multiple_violations"
    if violation_count == 1:
        return "violation"
    return "insufficient_facts" if material_unresolved else "no_violation"


def is_material_missing_fact(*, directly_implicated: bool, plausible_values_change_conclusion: bool) -> bool:
    """A fact is material only when both v0.3 conditions are satisfied."""

    return bool(directly_implicated and plausible_values_change_conclusion)


def resolve_sanction_resolution(*, violation_established: bool, exact: bool = False, conditional: bool = False, insufficient_facts: bool = False) -> str:
    """Keep violation existence independent from exact/conditional sanction."""

    if not violation_established:
        return "not_applicable"
    if exact:
        return "resolved"
    if conditional:
        return "conditional"
    if insufficient_facts:
        return "insufficient_facts"
    return "insufficient_facts"


def license_points_state(*, applicable: bool, value: Any = None) -> str:
    """Return a distinct state for zero, unknown and non-applicable points."""

    if not applicable:
        return "not_applicable"
    if value is None:
        return "unknown"
    return "resolved"


def positive_license_attributes(facts: Mapping[str, Any]) -> dict[str, Any]:
    """Retain only asserted license attributes; never invent remaining points/class."""

    allowed = {"driver_license_present", "driver_license_valid", "driver_license_class", "required_license_class"}
    return {key: facts[key] for key in allowed if key in facts and facts[key] is not None}

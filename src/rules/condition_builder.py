#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Declarative Condition Builder using ViTrafficLaw Ontology Fact Types.
Phase 6: Temporal Violation Rule Knowledge Base v0.1.
"""

from typing import Dict, Any, List, Union, Optional


class ConditionBuilder:
    """
    Constructs standardized condition trees using only verified
    ontology fact types and declarative DSL operators.
    """

    @staticmethod
    def leaf(fact: str, operator: str, value: Any = None) -> Dict[str, Any]:
        """Creates a leaf comparison condition."""
        cond = {"fact": fact, "operator": operator}
        if value is not None:
            cond["value"] = value
        return cond

    @staticmethod
    def all_of(conditions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Combines conditions with logical AND (all)."""
        return {"all": conditions}

    @staticmethod
    def any_of(conditions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Combines conditions with logical OR (any)."""
        return {"any": conditions}

    @staticmethod
    def not_of(condition: Dict[str, Any]) -> Dict[str, Any]:
        """Inverts a condition with logical NOT."""
        return {"not": condition}

    @classmethod
    def build_speed_condition(cls, min_val: float, max_val: Optional[float], inclusive_max: bool = True) -> Dict[str, Any]:
        """Builds standardized speed excess tier condition."""
        conds = [cls.leaf("speed_excess", "gte" if min_val == 5 or min_val == 10 else "gt", min_val)]
        if max_val is not None:
            conds.append(cls.leaf("speed_excess", "lte" if inclusive_max else "lt", max_val))
        return cls.all_of(conds)

    @classmethod
    def build_alcohol_breath_condition(cls, min_val: float, max_val: Optional[float]) -> Dict[str, Any]:
        """Builds standardized breath alcohol tier condition."""
        conds = [cls.leaf("alcohol_concentration_breath", "gt", min_val)]
        if max_val is not None:
            conds.append(cls.leaf("alcohol_concentration_breath", "lte", max_val))
        return cls.all_of(conds)

    @classmethod
    def build_alcohol_blood_condition(cls, min_val: float, max_val: Optional[float]) -> Dict[str, Any]:
        """Builds standardized blood alcohol tier condition."""
        conds = [cls.leaf("alcohol_concentration_blood", "gt", min_val)]
        if max_val is not None:
            conds.append(cls.leaf("alcohol_concentration_blood", "lte", max_val))
        return cls.all_of(conds)

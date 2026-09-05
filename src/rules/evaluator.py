#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Declarative Condition Evaluator supporting Three-Valued Logic (TRUE / FALSE / UNKNOWN).
Phase 6: Temporal Violation Rule Knowledge Base v0.1.
"""

from typing import Dict, Any, List, Tuple, Set, Optional
from decimal import Decimal
from src.rules.models import ThreeValuedLogic, EvaluationResult, EvaluationStatus


class ConditionEvaluator:
    """
    Evaluates declarative rule condition trees using three-valued logic:
    TRUE, FALSE, UNKNOWN.
    Tracks missing facts when evaluation cannot proceed deterministically.
    """

    @classmethod
    def evaluate(
        cls,
        condition: Dict[str, Any],
        facts: Dict[str, Any]
    ) -> Tuple[ThreeValuedLogic, Set[str]]:
        """
        Evaluate a condition tree against given facts.
        Returns: (result: ThreeValuedLogic, missing_facts: Set[str])
        """
        missing: Set[str] = set()

        if not condition:
            return ThreeValuedLogic.TRUE, missing

        # Logical operator: all
        if "all" in condition:
            sub_conds = condition["all"]
            if not isinstance(sub_conds, list) or len(sub_conds) == 0:
                return ThreeValuedLogic.TRUE, missing

            has_unknown = False
            for sc in sub_conds:
                res, sc_missing = cls.evaluate(sc, facts)
                if res == ThreeValuedLogic.FALSE:
                    return ThreeValuedLogic.FALSE, missing
                elif res == ThreeValuedLogic.UNKNOWN:
                    has_unknown = True
                    missing.update(sc_missing)

            if has_unknown:
                return ThreeValuedLogic.UNKNOWN, missing
            return ThreeValuedLogic.TRUE, missing

        # Logical operator: any
        if "any" in condition:
            sub_conds = condition["any"]
            if not isinstance(sub_conds, list) or len(sub_conds) == 0:
                return ThreeValuedLogic.FALSE, missing

            has_unknown = False
            all_false = True
            for sc in sub_conds:
                res, sc_missing = cls.evaluate(sc, facts)
                if res == ThreeValuedLogic.TRUE:
                    return ThreeValuedLogic.TRUE, set()
                elif res == ThreeValuedLogic.UNKNOWN:
                    has_unknown = True
                    all_false = False
                    missing.update(sc_missing)
                elif res == ThreeValuedLogic.FALSE:
                    pass

            if has_unknown:
                return ThreeValuedLogic.UNKNOWN, missing
            return ThreeValuedLogic.FALSE, missing

        # Logical operator: not
        if "not" in condition:
            sub_cond = condition["not"]
            res, sc_missing = cls.evaluate(sub_cond, facts)
            missing.update(sc_missing)
            if res == ThreeValuedLogic.TRUE:
                return ThreeValuedLogic.FALSE, missing
            elif res == ThreeValuedLogic.FALSE:
                return ThreeValuedLogic.TRUE, missing
            else:
                return ThreeValuedLogic.UNKNOWN, missing

        # Leaf predicate: { "fact": "...", "operator": "...", "value": ... }
        fact_name = condition.get("fact")
        operator = condition.get("operator")
        target_value = condition.get("value")

        if not fact_name or not operator:
            return ThreeValuedLogic.FALSE, missing

        # Special operators: exists, not_exists
        if operator == "exists":
            if fact_name in facts and facts[fact_name] is not None:
                return ThreeValuedLogic.TRUE, missing
            return ThreeValuedLogic.FALSE, missing

        if operator == "not_exists":
            if fact_name not in facts or facts[fact_name] is None:
                return ThreeValuedLogic.TRUE, missing
            return ThreeValuedLogic.FALSE, missing

        # For other operators, if fact is missing or None, status is UNKNOWN
        if fact_name not in facts or facts[fact_name] is None:
            missing.add(fact_name)
            return ThreeValuedLogic.UNKNOWN, missing

        actual_value = facts[fact_name]

        # Evaluate comparison operators
        try:
            return cls._evaluate_comparison(operator, actual_value, target_value), missing
        except Exception:
            return ThreeValuedLogic.FALSE, missing

    @classmethod
    def _evaluate_comparison(
        cls,
        operator: str,
        actual: Any,
        target: Any
    ) -> ThreeValuedLogic:
        if operator == "eq":
            if cls._normalize_val(actual) == cls._normalize_val(target):
                return ThreeValuedLogic.TRUE
            return ThreeValuedLogic.FALSE

        if operator == "neq":
            if cls._normalize_val(actual) != cls._normalize_val(target):
                return ThreeValuedLogic.TRUE
            return ThreeValuedLogic.FALSE

        if operator == "in":
            if isinstance(target, list):
                norm_target = [cls._normalize_val(x) for x in target]
                if cls._normalize_val(actual) in norm_target:
                    return ThreeValuedLogic.TRUE
            return ThreeValuedLogic.FALSE

        if operator == "not_in":
            if isinstance(target, list):
                norm_target = [cls._normalize_val(x) for x in target]
                if cls._normalize_val(actual) not in norm_target:
                    return ThreeValuedLogic.TRUE
            return ThreeValuedLogic.FALSE

        # Numeric comparisons
        act_num = cls._to_numeric(actual)
        if act_num is None:
            return ThreeValuedLogic.FALSE

        if operator == "gt":
            tgt_num = cls._to_numeric(target)
            if tgt_num is not None and act_num > tgt_num:
                return ThreeValuedLogic.TRUE
            return ThreeValuedLogic.FALSE

        if operator == "gte":
            tgt_num = cls._to_numeric(target)
            if tgt_num is not None and act_num >= tgt_num:
                return ThreeValuedLogic.TRUE
            return ThreeValuedLogic.FALSE

        if operator == "lt":
            tgt_num = cls._to_numeric(target)
            if tgt_num is not None and act_num < tgt_num:
                return ThreeValuedLogic.TRUE
            return ThreeValuedLogic.FALSE

        if operator == "lte":
            tgt_num = cls._to_numeric(target)
            if tgt_num is not None and act_num <= tgt_num:
                return ThreeValuedLogic.TRUE
            return ThreeValuedLogic.FALSE

        if operator == "between":
            if isinstance(target, list) and len(target) == 2:
                low = cls._to_numeric(target[0])
                high = cls._to_numeric(target[1])
                if low is not None and high is not None and low <= act_num <= high:
                    return ThreeValuedLogic.TRUE
            return ThreeValuedLogic.FALSE

        return ThreeValuedLogic.FALSE

    @staticmethod
    def _normalize_val(val: Any) -> Any:
        if isinstance(val, str):
            return val.strip().lower()
        return val

    @staticmethod
    def _to_numeric(val: Any) -> Optional[Decimal]:
        if val is None:
            return None
        if isinstance(val, (int, float, Decimal)):
            return Decimal(str(val))
        if isinstance(val, str):
            try:
                # Remove common separators
                clean_str = val.strip().replace(",", ".").replace(" ", "")
                return Decimal(clean_str)
            except Exception:
                return None
        return None


class RuleEvaluator:
    """Evaluates declarative conditions and returns structured EvaluationResult."""

    @classmethod
    def evaluate(cls, condition: Dict[str, Any], facts: Dict[str, Any]) -> EvaluationResult:
        res, missing = ConditionEvaluator.evaluate(condition, facts)
        status = EvaluationStatus.MATCHED if res == ThreeValuedLogic.TRUE else (
            EvaluationStatus.INSUFFICIENT_FACTS if res == ThreeValuedLogic.UNKNOWN else EvaluationStatus.NOT_MATCHED
        )
        return EvaluationResult(
            status=status,
            result=res,
            missing_facts=sorted(list(missing)),
        )

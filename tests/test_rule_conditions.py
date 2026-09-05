"""Tests for declarative rule condition evaluation and three-valued logic."""

import pytest
from decimal import Decimal

from src.rules.models import ThreeValuedLogic, EvaluationStatus
from src.rules.evaluator import ConditionEvaluator, RuleEvaluator


def test_three_valued_logic_all():
    cond = {
        "all": [
            {"fact": "speed_excess", "operator": "gt", "value": 10},
            {"fact": "vehicle_type", "operator": "eq", "value": "car"},
        ]
    }
    # Both true
    res, missing = ConditionEvaluator.evaluate(cond, {"speed_excess": 15, "vehicle_type": "car"})
    assert res == ThreeValuedLogic.TRUE
    assert len(missing) == 0

    # One false -> FALSE immediately
    res, missing = ConditionEvaluator.evaluate(cond, {"speed_excess": 5, "vehicle_type": "car"})
    assert res == ThreeValuedLogic.FALSE

    # One true, one missing -> UNKNOWN with missing fact
    res, missing = ConditionEvaluator.evaluate(cond, {"speed_excess": 15})
    assert res == ThreeValuedLogic.UNKNOWN
    assert "vehicle_type" in missing


def test_three_valued_logic_any():
    cond = {
        "any": [
            {"fact": "helmet_worn", "operator": "eq", "value": False},
            {"fact": "helmet_fastened", "operator": "eq", "value": False},
        ]
    }
    # One true -> TRUE
    res, missing = ConditionEvaluator.evaluate(cond, {"helmet_worn": False})
    assert res == ThreeValuedLogic.TRUE

    # All false -> FALSE
    res, missing = ConditionEvaluator.evaluate(cond, {"helmet_worn": True, "helmet_fastened": True})
    assert res == ThreeValuedLogic.FALSE

    # All unknown -> UNKNOWN
    res, missing = ConditionEvaluator.evaluate(cond, {})
    assert res == ThreeValuedLogic.UNKNOWN
    assert {"helmet_worn", "helmet_fastened"} <= missing


def test_three_valued_logic_not():
    cond = {"not": {"fact": "seatbelt_fastened", "operator": "eq", "value": True}}
    # When inner is true -> FALSE
    res, _ = ConditionEvaluator.evaluate(cond, {"seatbelt_fastened": True})
    assert res == ThreeValuedLogic.FALSE

    # When inner is false -> TRUE
    res, _ = ConditionEvaluator.evaluate(cond, {"seatbelt_fastened": False})
    assert res == ThreeValuedLogic.TRUE

    # When inner is unknown -> UNKNOWN
    res, missing = ConditionEvaluator.evaluate(cond, {})
    assert res == ThreeValuedLogic.UNKNOWN
    assert "seatbelt_fastened" in missing


def test_between_operator():
    cond = {"fact": "speed_excess", "operator": "between", "value": [10, 20]}
    assert ConditionEvaluator.evaluate(cond, {"speed_excess": 10})[0] == ThreeValuedLogic.TRUE
    assert ConditionEvaluator.evaluate(cond, {"speed_excess": 15})[0] == ThreeValuedLogic.TRUE
    assert ConditionEvaluator.evaluate(cond, {"speed_excess": 20})[0] == ThreeValuedLogic.TRUE
    assert ConditionEvaluator.evaluate(cond, {"speed_excess": 9.9})[0] == ThreeValuedLogic.FALSE
    assert ConditionEvaluator.evaluate(cond, {"speed_excess": 20.1})[0] == ThreeValuedLogic.FALSE


def test_in_and_not_in_operator():
    cond_in = {"fact": "traffic_signal_state", "operator": "in", "value": ["red", "yellow"]}
    assert ConditionEvaluator.evaluate(cond_in, {"traffic_signal_state": "red"})[0] == ThreeValuedLogic.TRUE
    assert ConditionEvaluator.evaluate(cond_in, {"traffic_signal_state": "green"})[0] == ThreeValuedLogic.FALSE

    cond_not_in = {"fact": "traffic_signal_state", "operator": "not_in", "value": ["green"]}
    assert ConditionEvaluator.evaluate(cond_not_in, {"traffic_signal_state": "red"})[0] == ThreeValuedLogic.TRUE
    assert ConditionEvaluator.evaluate(cond_not_in, {"traffic_signal_state": "green"})[0] == ThreeValuedLogic.FALSE


def test_exists_and_not_exists():
    cond_ex = {"fact": "driver_license_id", "operator": "exists", "value": True}
    assert ConditionEvaluator.evaluate(cond_ex, {"driver_license_id": "B2-12345"})[0] == ThreeValuedLogic.TRUE
    assert ConditionEvaluator.evaluate(cond_ex, {"driver_license_id": None})[0] == ThreeValuedLogic.FALSE
    assert ConditionEvaluator.evaluate(cond_ex, {})[0] == ThreeValuedLogic.FALSE


def test_rule_evaluator_wrapper():
    cond = {"fact": "speed_excess", "operator": "gt", "value": 20}
    eval_res = RuleEvaluator.evaluate(cond, {"speed_excess": 25})
    assert eval_res.status == EvaluationStatus.MATCHED
    assert eval_res.result == ThreeValuedLogic.TRUE
    assert len(eval_res.missing_facts) == 0

    eval_unknown = RuleEvaluator.evaluate(cond, {})
    assert eval_unknown.status == EvaluationStatus.INSUFFICIENT_FACTS
    assert eval_unknown.result == ThreeValuedLogic.UNKNOWN
    assert eval_unknown.missing_facts == ["speed_excess"]

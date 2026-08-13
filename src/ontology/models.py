#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Shared constants and deterministic serialization helpers for Phase 5."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping, Sequence


ONTOLOGY_VERSION = "0.1"
SOURCE_COMMIT = "a48366be31c6492de30869a0a22a87297f49cf35"
DEFAULT_REFERENCE_DATE = "2026-08-15"
BUILD_METHOD = "source_grounded_manual_deterministic_v0.1"

NORMATIVE_RELATIONSHIPS = {
    "defines_behavior",
    "prohibits_behavior",
    "requires_behavior",
    "defines_condition",
    "defines_actor",
    "defines_vehicle_scope",
}

FORBIDDEN_PENALTY_FIELDS = {
    "fine_min",
    "fine_max",
    "penalty_amount",
    "license_points",
    "suspension_duration",
    "penalty_tier",
    "administrative_measure",
}


def stable_sha256(value: Any) -> str:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_jsonl(path: Path, rows: Sequence[Mapping[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def recursive_keys(value: Any) -> set[str]:
    if isinstance(value, Mapping):
        return set(value) | {key for child in value.values() for key in recursive_keys(child)}
    if isinstance(value, list):
        return {key for child in value for key in recursive_keys(child)}
    return set()

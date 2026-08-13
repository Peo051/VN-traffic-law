"""Deterministic legal-amendment mapping for the Phase 3 temporal corpus."""

from .mapper import AMENDMENT_SOURCES, build_amendment_events
from .target_resolver import TargetResolver

__all__ = ["AMENDMENT_SOURCES", "TargetResolver", "build_amendment_events"]

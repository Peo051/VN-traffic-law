"""Integrity-preserving human-review utilities for ViTrafficLawBench.

The package keeps raw reviewer exports separate from normalized annotations and
never promotes diagnostic annotations to Human Gold.
"""

from .annotation_normalizer import NormalizationResult, normalize_record
from .pilot_v0_2 import diagnose_v02, normalize_v02_jsonl, normalize_v02_record

__all__ = ["NormalizationResult", "normalize_record", "normalize_v02_record", "normalize_v02_jsonl", "diagnose_v02"]

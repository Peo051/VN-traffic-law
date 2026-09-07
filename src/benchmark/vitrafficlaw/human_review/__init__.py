"""Integrity-preserving human-review utilities for ViTrafficLawBench.

The package keeps raw reviewer exports separate from normalized annotations and
never promotes diagnostic annotations to Human Gold.
"""

from .annotation_normalizer import NormalizationResult, normalize_record

__all__ = ["NormalizationResult", "normalize_record"]

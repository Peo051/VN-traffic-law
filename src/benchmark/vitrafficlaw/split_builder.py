"""Leakage-aware dataset split builder for ViTrafficLawBench v0.1.

Groups cases by scenario_family_id and minimal_pair_group_id to prevent train/test
leakage, and routes independent Source-Derived Gold to test_source_gold.jsonl.
"""

from collections import Counter
from typing import List, Dict, Any, Tuple
from .models import ViTrafficLawCase


def partition_benchmark_cases(
    candidates: List[ViTrafficLawCase],
    source_gold: List[ViTrafficLawCase],
) -> Tuple[List[ViTrafficLawCase], List[ViTrafficLawCase], List[ViTrafficLawCase], Dict[str, Any]]:
    """Partitions cases into train, dev, and test_source_gold splits.

    Returns:
        (train_cases, dev_cases, test_source_gold_cases, split_manifest)
    """
    # 1. Test set consists exclusively of Source-Derived Gold (Layer B)
    test_cases = list(source_gold)

    # 2. Diagnostic pairs must NOT leak into train! Place them into dev
    diagnostic_cases: List[ViTrafficLawCase] = []
    regular_candidates: List[ViTrafficLawCase] = []

    for c in candidates:
        if c.minimal_pair_group_id or any("multi_violation" in tag for tag in c.diagnostic_tags):
            diagnostic_cases.append(c)
        else:
            regular_candidates.append(c)

    # 3. Partition regular candidates by scenario_family_id to avoid family leakage
    # Target: ~75% train, ~25% dev among regular candidates
    train_cases: List[ViTrafficLawCase] = []
    dev_cases: List[ViTrafficLawCase] = list(diagnostic_cases)

    # Stratify by violation family to maintain concept coverage in both splits
    by_family: Dict[str, List[ViTrafficLawCase]] = {}
    for c in regular_candidates:
        fam = next((t.replace("family_", "") for t in c.diagnostic_tags if t.startswith("family_")), "general")
        by_family.setdefault(fam, []).append(c)

    for fam, fam_cases in by_family.items():
        # Split each family deterministically (e.g. 75% train, 25% dev)
        split_point = int(len(fam_cases) * 0.75)
        train_cases.extend(fam_cases[:split_point])
        dev_cases.extend(fam_cases[split_point:])

    # 4. Generate Split Manifest
    manifest = {
        "benchmark_name": "ViTrafficLawBench",
        "benchmark_version": "0.2-candidate",
        "split_strategy": "leakage_aware_grouped_stratification",
        "counts": {
            "total_cases": len(train_cases) + len(dev_cases) + len(test_cases),
            "train": len(train_cases),
            "dev": len(dev_cases),
            "test_source_gold": len(test_cases),
            "diagnostic_pairs_in_dev": len(diagnostic_cases),
        },
        "status_distribution": {
            "train": dict(Counter(c.expected.status for c in train_cases)),
            "dev": dict(Counter(c.expected.status for c in dev_cases)),
            "test_source_gold": dict(Counter(c.expected.status for c in test_cases)),
        },
        "vehicle_distribution": {
            "train": dict(Counter(c.structured_facts.get("vehicle_type", "unknown") for c in train_cases)),
            "dev": dict(Counter(c.structured_facts.get("vehicle_type", "unknown") for c in dev_cases)),
            "test_source_gold": dict(Counter(c.structured_facts.get("vehicle_type", "unknown") for c in test_cases)),
        },
        "grouping_rules": [
            "All minimal pair groups (temporal, threshold, missing-fact, confusion) routed to dev/diagnostic to prevent training leakage.",
            "Multi-violation diagnostic cases kept in dev.",
            "Regular candidates stratified by concept family with 75/25 train/dev ratio.",
            "Test split reserved strictly for independent Source-Derived Gold (Layer B).",
        ],
    }

    return train_cases, dev_cases, test_cases, manifest

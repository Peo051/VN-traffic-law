import ast
import inspect
from datetime import date, timedelta

from src.benchmark.temporal_oracle import TemporalOracle
from src.temporal.resolver import resolve_provision


def test_oracle_is_genuinely_separate_from_production_resolver():
    module_source = inspect.getsource(inspect.getmodule(TemporalOracle))
    tree = ast.parse(module_source)
    imported_modules = {
        node.module
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom)
    }
    called_names = {
        node.func.id
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
    }
    assert "src.temporal.resolver" not in imported_modules
    assert "resolve_provision" not in called_names


def test_oracle_handles_mandatory_nd238_existing_boundary():
    oracle = TemporalOracle.from_repository()
    provision_id = "ND_168_2024_ART_3_CL_3_PT_L"
    effective = date(2026, 8, 15)
    results = [oracle.evaluate(provision_id, effective + timedelta(days=offset)) for offset in (-1, 0, 1)]
    assert [row["version_id"] for row in results] == [
        f"{provision_id}_V1",
        f"{provision_id}_V2",
        f"{provision_id}_V2",
    ]
    assert results[0]["text_sha256"] != results[1]["text_sha256"]
    assert oracle.provenance_is_valid(results[1])


def test_resolver_canonical_fallback_fixes_confirmed_exception_defect():
    provision_id = "LAW_35_2024_ART_42_CL_2_PT_A"
    results = [resolve_provision(provision_id, value) for value in ("2024-09-30", "2024-10-01", "2024-10-02")]
    assert [row["status"] for row in results] == ["not_yet_effective", "effective", "effective"]
    assert results[1]["version"]["version_id"] == f"{provision_id}_V1"
    assert results[1]["version"]["effective_from"] == "2024-10-01"

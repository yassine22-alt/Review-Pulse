"""A validly compiled generated rule must still be caught as semantically wrong."""
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from semantic_regression import run  # noqa: E402

from reviewpulse.xeval.behavior import verdict_counts  # noqa: E402


@pytest.fixture(scope="module")
def benchmark():
    return run()


def test_known_generated_failure_remains_structurally_valid_but_not_equivalent(benchmark):
    assert benchmark["structural_validity"] and benchmark["compiler_acceptance"]
    assert benchmark["approved"] is False
    assert benchmark["minimal_counterexample"]["reference"] == "SATISFIED"
    assert benchmark["minimal_counterexample"]["candidate"] == "VIOLATED"
    worlds = benchmark["generated_64_worlds"]["verdict_counts"]
    assert worlds["semantic_agreement"] == [52, 64]
    assert worlds["false_satisfaction"] == 0
    assert worlds["false_violation"] == 9
    assert worlds["uncertainty_disagreement"] == 3


def test_reviewed_count_boundaries_and_inventory_uncertainty(benchmark):
    assert all(r["reference"] == r["expected"] for r in benchmark["boundary_scenarios"])
    scenarios = {r["scenario"]: r for r in benchmark["boundary_scenarios"]}
    assert scenarios["two_incomplete"]["reference"] == "SATISFIED"
    assert scenarios["two_incomplete"]["candidate"] == "UNRESOLVED"
    assert scenarios["incomplete_over_upper_limit"]["reference"] == "VIOLATED"
    assert scenarios["unknown_only"]["reference"] == "UNRESOLVED"


def test_existing_scoped_references_without_fabricated_missing_properties(benchmark):
    for checks in benchmark["reference_only_checks"].values():
        assert all(r["reference"] == r["expected"] for r in checks)


def test_metric_categories_do_not_hide_uncertainty_or_matching_errors():
    result = verdict_counts([("SATISFIED", "VIOLATED"), ("VIOLATED", "SATISFIED"),
                             ("UNRESOLVED", "VIOLATED"), ("ERROR", "ERROR")])
    assert result["semantic_agreement"] == [0, 3]
    assert result["false_satisfaction"] == result["false_violation"] == 1
    assert result["uncertainty_disagreement"] == result["evaluation_errors"] == 1

from __future__ import annotations

import pytest

from app.contracts import EvalCaseResult, ThresholdConfig
from app.evaluators.comparison import (
    classify_status,
    compare_runs,
    determine_run_status,
)


def make_result(
    case_id: str,
    category: str = "billing",
    passed: bool = True,
    faithfulness: float = 0.9,
    latency_ms: float = 1000.0,
    tokens: int = 100,
    difficulty: str = "easy",
) -> EvalCaseResult:
    return EvalCaseResult(
        case_id=case_id,
        category=category,
        expected_category=category,
        predicted_category=category,
        exact_category_match=passed,
        summary_expected="Expected summary here",
        summary_actual="Actual summary here",
        summary_faithfulness=faithfulness,
        latency_ms=latency_ms,
        total_tokens=tokens,
        passed=passed,
        difficulty=difficulty,
    )


class TestCompareRuns:
    def test_no_previous(self):
        current = [make_result("sec_0001"), make_result("sec_0002")]
        diff = compare_runs(current, current)
        assert diff.pass_rate_delta == 0.0
        assert diff.regressions == []
        assert diff.improvements == []

    def test_regression(self):
        current = [make_result("sec_0001", passed=False)]
        previous = [make_result("sec_0001", passed=True)]
        diff = compare_runs(current, previous)
        assert diff.pass_rate_delta == -1.0
        assert diff.regressions == ["sec_0001"]
        assert diff.improvements == []

    def test_improvement(self):
        current = [make_result("sec_0001", passed=True)]
        previous = [make_result("sec_0001", passed=False)]
        diff = compare_runs(current, previous)
        assert diff.pass_rate_delta == 1.0
        assert diff.regressions == []
        assert diff.improvements == ["sec_0001"]

    def test_mixed_cases(self):
        current = [
            make_result("sec_0001", passed=True),
            make_result("sec_0002", passed=False),
        ]
        previous = [
            make_result("sec_0001", passed=True),
            make_result("sec_0002", passed=True),
        ]
        diff = compare_runs(current, previous)
        assert diff.pass_rate_delta == -0.5
        assert diff.regressions == ["sec_0002"]

    def test_new_case_in_current(self):
        current = [
            make_result("sec_0001", passed=True),
            make_result("sec_0002", passed=False),
        ]
        previous = [make_result("sec_0001", passed=True)]
        diff = compare_runs(current, previous)
        assert diff.regressions == []

    def test_per_category_delta(self):
        current = [
            make_result("sec_0001", category="billing", passed=True),
            make_result("sec_0002", category="billing", passed=False),
            make_result("sec_0003", category="account_access", passed=True),
        ]
        previous = [
            make_result("sec_0001", category="billing", passed=True),
            make_result("sec_0002", category="billing", passed=True),
            make_result("sec_0003", category="account_access", passed=True),
        ]
        diff = compare_runs(current, previous)
        assert diff.per_category_delta["billing"] == -0.5
        assert diff.per_category_delta["account_access"] == 0.0

    def test_faithfulness_delta(self):
        current = [make_result("sec_0001", faithfulness=0.8)]
        previous = [make_result("sec_0001", faithfulness=0.9)]
        diff = compare_runs(current, previous)
        assert diff.faithfulness_delta == pytest.approx(-0.1)

    def test_latency_delta(self):
        current = [make_result("sec_0001", latency_ms=2000.0)]
        previous = [make_result("sec_0001", latency_ms=1000.0)]
        diff = compare_runs(current, previous)
        assert diff.latency_delta == 1000.0


class TestClassifyStatus:
    def test_pass(self):
        assert classify_status(-0.02, ThresholdConfig()) == "pass"
        assert classify_status(0.05, ThresholdConfig()) == "pass"

    def test_warn(self):
        assert classify_status(-0.05, ThresholdConfig()) == "warn"
        assert classify_status(-0.03, ThresholdConfig()) == "warn"

    def test_critical(self):
        assert classify_status(-0.10, ThresholdConfig()) == "critical"
        assert classify_status(-0.08, ThresholdConfig()) == "critical"


class TestDetermineRunStatus:
    def test_pass_status(self):
        diff = compare_runs(
            [make_result("sec_0001", passed=True)],
            [make_result("sec_0001", passed=True)],
        )
        status = determine_run_status(diff, ThresholdConfig())
        assert status == "pass"

    def test_warn_status(self):
        current = [make_result(f"sec_{i:04d}", passed=False) for i in range(3)]
        current += [make_result(f"sec_{i:04d}", passed=True) for i in range(3, 100)]
        previous = [make_result(f"sec_{i:04d}", passed=True) for i in range(100)]
        diff = compare_runs(current, previous)
        status = determine_run_status(diff, ThresholdConfig())
        assert status == "warn"

    def test_critical_priority_category(self):
        current = [
            make_result("sec_0001", category="billing", passed=False),
            make_result("sec_0002", category="billing", passed=False),
            make_result("sec_0003", category="billing", passed=False),
            make_result("sec_0004", category="billing", passed=False),
        ]
        previous = [
            make_result("sec_0001", category="billing", passed=True),
            make_result("sec_0002", category="billing", passed=True),
            make_result("sec_0003", category="billing", passed=True),
            make_result("sec_0004", category="billing", passed=True),
        ]
        diff = compare_runs(current, previous)
        status = determine_run_status(diff, ThresholdConfig())
        assert status == "critical"

    def test_critical_regression_count(self):
        current = [make_result(f"sec_{i:04d}", passed=False) for i in range(6)]
        previous = [make_result(f"sec_{i:04d}", passed=True) for i in range(6)]
        diff = compare_runs(current, previous)
        status = determine_run_status(diff, ThresholdConfig())
        assert status == "critical"

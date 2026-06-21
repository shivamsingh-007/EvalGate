from __future__ import annotations

from app.reporting.report_models import (
    CategoryDeltaRow,
    DriftStatus,
    ImprovementCard,
    RegressionCard,
    ReportModel,
    Scorecard,
    TrendPoint,
)


def make_report_model() -> ReportModel:
    sc = Scorecard(
        pass_rate=0.88,
        baseline_pass_rate=0.92,
        pass_rate_delta=-0.04,
        avg_faithfulness=0.86,
        baseline_faithfulness=0.91,
        faithfulness_delta=-0.05,
        avg_latency_ms=1800.0,
        baseline_latency_ms=1500.0,
        latency_delta=300.0,
        total_tokens=15000,
        baseline_tokens=14000,
        token_delta=1000,
        regression_count=6,
        improvement_count=2,
        status="warn",
    )

    cat_deltas = [
        CategoryDeltaRow("billing", 0.8, 0.95, -0.15),
        CategoryDeltaRow("account_access", 0.85, 0.9, -0.05),
    ]

    regs = [
        RegressionCard(
            case_id="sec_0001",
            category="billing",
            difficulty="easy",
            expected_category="billing",
            expected_summary="Customer reports duplicate charge",
            baseline_category="billing",
            baseline_summary="Customer was charged twice",
            baseline_faithfulness=0.94,
            baseline_latency_ms=812.0,
            baseline_passed=True,
            current_category="general_inquiry",
            current_summary="Customer is asking for help",
            current_faithfulness=0.58,
            current_latency_ms=901.0,
            current_passed=False,
        ),
    ]

    imps = [
        ImprovementCard(
            case_id="sec_0042",
            category="account_access",
            difficulty="medium",
            expected_category="account_access",
            expected_summary="Customer locked out after password reset",
            baseline_category="general_inquiry",
            baseline_summary="Customer needs help",
            baseline_faithfulness=0.6,
            baseline_passed=False,
            current_category="account_access",
            current_summary="Customer cannot access account after password reset",
            current_faithfulness=0.92,
            current_passed=True,
        ),
    ]

    trends = [
        TrendPoint("run_001", "abc123def456", 0.9, 0.92, 1500.0),
        TrendPoint("run_002", "abc789def012", 0.88, 0.86, 1800.0),
    ]

    drift = DriftStatus(
        ma7_pass_rate=0.87,
        baseline_pass_rate=0.92,
        warning=True,
        critical=False,
    )

    return ReportModel(
        run_id="test-run-001",
        commit_sha="abc123",
        prompt_version="v1.0.0",
        model_name="claude-sonnet-4-20250514",
        dataset_version="v1.0.0",
        timestamp="2026-06-21T13:40:00Z",
        scorecard=sc,
        category_deltas=cat_deltas,
        regressions=regs,
        improvements=imps,
        trends=trends,
        drift=drift,
        artifact_path="artifacts/deepeval/run_test-run-001.json",
    )


class TestScores:
    def test_scorecard_values(self):
        rm = make_report_model()
        assert rm.scorecard.pass_rate == 0.88
        assert rm.scorecard.pass_rate_delta == -0.04
        assert rm.scorecard.regression_count == 6
        assert rm.scorecard.status == "warn"

    def test_category_deltas(self):
        rm = make_report_model()
        assert len(rm.category_deltas) == 2
        assert rm.category_deltas[0].category == "billing"
        assert rm.category_deltas[0].delta == -0.15

    def test_regression_card(self):
        rm = make_report_model()
        assert len(rm.regressions) == 1
        r = rm.regressions[0]
        assert r.case_id == "sec_0001"
        assert r.baseline_passed is True
        assert r.current_passed is False
        assert r.difficulty == "easy"

    def test_improvement_card(self):
        rm = make_report_model()
        assert len(rm.improvements) == 1
        i = rm.improvements[0]
        assert i.case_id == "sec_0042"
        assert i.baseline_passed is False
        assert i.current_passed is True

    def test_trends(self):
        rm = make_report_model()
        assert len(rm.trends) == 2
        assert rm.trends[0].pass_rate == 0.9
        assert rm.trends[1].pass_rate == 0.88

    def test_drift(self):
        rm = make_report_model()
        assert rm.drift.ma7_pass_rate == 0.87
        assert rm.drift.warning is True
        assert rm.drift.critical is False

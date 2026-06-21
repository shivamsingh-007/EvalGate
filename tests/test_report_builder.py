from __future__ import annotations

from app.contracts import EvalCaseResult, RunDiff
from app.reporting.report_builder import build_report


def make_result(case_id: str, category: str = "billing", passed: bool = True,
                faithfulness: float = 0.9, latency: float = 1000.0,
                tokens: int = 100, difficulty: str = "easy",
                predicted: str | None = None) -> EvalCaseResult:
    return EvalCaseResult(
        case_id=case_id,
        category=category,
        expected_category=category,
        predicted_category=predicted or category,
        exact_category_match=passed,
        summary_expected=f"Expected {case_id}",
        summary_actual=f"Actual {case_id}",
        summary_faithfulness=faithfulness,
        latency_ms=latency,
        total_tokens=tokens,
        passed=passed,
        difficulty=difficulty,
    )


def make_diff(regressions: list | None = None, improvements: list | None = None) -> RunDiff:
    return RunDiff(
        pass_rate_delta=-0.04,
        per_category_delta={"billing": -0.1, "account_access": 0.0},
        regressions=regressions or [],
        improvements=improvements or [],
        faithfulness_delta=-0.03,
        latency_delta=100.0,
        token_delta=200,
    )


class TestBuildReport:
    def test_basic_structure(self):
        results = [make_result("sec_0001"), make_result("sec_0002")]
        diff = make_diff()
        report = build_report(
            run_id="test-run",
            commit_sha="abc123",
            prompt_version="v1.0.0",
            model_name="claude",
            dataset_version="v1.0.0",
            timestamp="2026-06-21T13:40:00Z",
            results=results,
            diff=diff,
            status="warn",
            artifact_path="artifacts/run.json",
        )
        assert report.run_id == "test-run"
        assert report.scorecard.pass_rate == 1.0
        assert report.scorecard.pass_rate_delta == -0.04
        assert report.scorecard.status == "warn"
        assert len(report.trends) >= 0

    def test_with_regressions(self):
        current = [make_result("sec_0001", passed=False)]
        diff = make_diff(regressions=["sec_0001"])
        report = build_report(
            run_id="test",
            commit_sha="a",
            prompt_version="v1",
            model_name="m",
            dataset_version="v1",
            timestamp="now",
            results=current,
            diff=diff,
            status="critical",
            artifact_path="x",
        )
        assert len(report.regressions) == 1
        assert report.regressions[0].case_id == "sec_0001"

    def test_without_diff(self):
        results = [make_result("sec_0001")]
        report = build_report(
            run_id="test",
            commit_sha="a",
            prompt_version="v1",
            model_name="m",
            dataset_version="v1",
            timestamp="now",
            results=results,
            diff=None,
            status="pass",
            artifact_path="x",
        )
        assert report.scorecard.pass_rate_delta is None
        assert report.scorecard.baseline_pass_rate is None
        assert len(report.regressions) == 0
        assert len(report.improvements) == 0

    def test_category_deltas(self):
        results = [
            make_result("sec_0001", category="billing", passed=True),
            make_result("sec_0002", category="billing", passed=False),
        ]
        diff = make_diff()
        report = build_report(
            run_id="test",
            commit_sha="a",
            prompt_version="v1",
            model_name="m",
            dataset_version="v1",
            timestamp="now",
            results=results,
            diff=diff,
            status="warn",
            artifact_path="x",
        )
        cats = {cd.category: cd for cd in report.category_deltas}
        assert "billing" in cats
        assert cats["billing"].pass_rate == 0.5

from __future__ import annotations

from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.contracts import (
    EvalCaseResult,
    EvalRunSummary,
    GoldenCase,
    ProducerUsage,
    RunDiff,
    ThresholdConfig,
)


class TestGoldenCase:
    def test_valid_case(self):
        case = GoldenCase(
            id="sec_0001",
            email_text="I was charged twice",
            expected_output={"category": "billing", "summary": "Duplicate charge report"},
            expected_difficulty="easy",
            tags=["billing"],
        )
        assert case.id == "sec_0001"
        assert case.expected_output.category == "billing"

    def test_extra_fields_forbidden(self):
        with pytest.raises(ValidationError):
            GoldenCase(
                id="sec_0001",
                email_text="test",
                expected_output={"category": "billing", "summary": "Test summary here"},
                expected_difficulty="easy",
                extra_field="x",
            )


class TestThresholdConfig:
    def test_defaults(self):
        cfg = ThresholdConfig()
        assert cfg.warn_delta == 0.03
        assert cfg.critical_delta == 0.08
        assert cfg.min_faithfulness == 0.85
        assert cfg.max_regression_count == 5

    def test_immutable(self):
        cfg = ThresholdConfig()
        with pytest.raises(ValidationError):
            cfg.warn_delta = 0.5


class TestEvalCaseResult:
    def test_valid_result(self):
        result = EvalCaseResult(
            case_id="sec_0001",
            category="billing",
            expected_category="billing",
            predicted_category="billing",
            exact_category_match=True,
            summary_expected="Expected summary here",
            summary_actual="Actual summary here",
            summary_faithfulness=0.92,
            latency_ms=1500.0,
            input_tokens=120,
            output_tokens=80,
            total_tokens=200,
            passed=True,
            difficulty="easy",
        )
        assert result.passed is True
        assert result.exact_category_match is True

    def test_minimal_result(self):
        result = EvalCaseResult(
            case_id="sec_0002",
            category="technical_issue",
            expected_category="technical_issue",
            predicted_category="technical_issue",
            exact_category_match=True,
            summary_expected="short",
            summary_actual="short",
            summary_faithfulness=0.0,
            latency_ms=0.0,
            passed=False,
            difficulty="hard",
        )
        assert result.input_tokens is None
        assert result.total_tokens is None


class TestEvalRunSummary:
    def test_valid_summary(self):
        summary = EvalRunSummary(
            run_id="abc123-20260621",
            created_at=datetime(2026, 6, 21, tzinfo=timezone.utc),
            prompt_version="v1.0.0",
            model_name="claude-sonnet-4-20250514",
            total_cases=75,
            passed_cases=68,
            pass_rate=0.9067,
            avg_faithfulness=0.91,
            avg_latency_ms=1800.0,
            total_tokens=15000,
            status="pass",
        )
        assert summary.pass_rate == 0.9067

    def test_invalid_status(self):
        with pytest.raises(ValidationError):
            EvalRunSummary(
                run_id="r1",
                created_at=datetime(2026, 6, 21, tzinfo=timezone.utc),
                prompt_version="v1",
                model_name="m",
                total_cases=1,
                passed_cases=1,
                pass_rate=1.0,
                avg_faithfulness=1.0,
                avg_latency_ms=0.0,
                total_tokens=0,
                status="invalid_status",
            )


class TestProducerUsage:
    def test_valid_usage(self):
        u = ProducerUsage(input_tokens=100, output_tokens=50, total_tokens=150)
        assert u.total_tokens == 150

    def test_extra_fields_forbidden(self):
        with pytest.raises(ValidationError):
            ProducerUsage(input_tokens=1, output_tokens=1, total_tokens=2, bad="x")


class TestRunDiff:
    def test_valid_diff(self):
        diff = RunDiff(
            pass_rate_delta=-0.04,
            per_category_delta={"billing": -0.1},
            regressions=["sec_0001", "sec_0002"],
            improvements=["sec_0003"],
            faithfulness_delta=-0.02,
            latency_delta=100.0,
            token_delta=500,
        )
        assert diff.pass_rate_delta == -0.04
        assert diff.regressions == ["sec_0001", "sec_0002"]

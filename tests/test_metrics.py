from __future__ import annotations

import pytest

from app.contracts import EmailClassifierOutput, GoldenCase, ProducerUsage
from app.evaluators.metrics import compute_case_result, extract_usage


@pytest.fixture
def sample_case() -> GoldenCase:
    return GoldenCase(
        id="sec_0001",
        email_text="I was charged twice",
        expected_output={"category": "billing", "summary": "Duplicate charge report"},
        expected_difficulty="easy",
        tags=["billing"],
    )


@pytest.fixture
def correct_output() -> EmailClassifierOutput:
    return EmailClassifierOutput(category="billing", summary="Customer reports duplicate charge")


@pytest.fixture
def wrong_output() -> EmailClassifierOutput:
    return EmailClassifierOutput(category="technical_issue", summary="Customer has a technical problem")


class TestComputeCaseResult:
    def test_passed(self, sample_case, correct_output):
        result = compute_case_result(
            case=sample_case,
            output=correct_output,
            usage=ProducerUsage(input_tokens=100, output_tokens=50, total_tokens=150),
            latency_ms=1200.0,
            faithfulness=0.95,
        )
        assert result.passed is True
        assert result.exact_category_match is True
        assert result.total_tokens == 150

    def test_wrong_category(self, sample_case, wrong_output):
        result = compute_case_result(
            case=sample_case,
            output=wrong_output,
            usage=None,
            latency_ms=500.0,
            faithfulness=0.9,
        )
        assert result.passed is False
        assert result.exact_category_match is False
        assert result.input_tokens is None

    def test_low_faithfulness(self, sample_case, correct_output):
        result = compute_case_result(
            case=sample_case,
            output=correct_output,
            usage=None,
            latency_ms=100.0,
            faithfulness=0.5,
            min_faithfulness=0.85,
        )
        assert result.passed is False
        assert result.exact_category_match is True

    def test_custom_threshold(self, sample_case, correct_output):
        result = compute_case_result(
            case=sample_case,
            output=correct_output,
            usage=None,
            latency_ms=100.0,
            faithfulness=0.8,
            min_faithfulness=0.75,
        )
        assert result.passed is True


class TestExtractUsage:
    def test_none(self):
        assert extract_usage(None) is None

    def test_valid_object(self):
        class FakeUsage:
            input_tokens = 50
            output_tokens = 30
            total_tokens = 80

        usage = extract_usage(FakeUsage())
        assert usage is not None
        assert usage.input_tokens == 50
        assert usage.total_tokens == 80

    def test_invalid_object(self):
        class BadUsage:
            input_tokens = "abc"

        usage = extract_usage(BadUsage())
        assert usage is None

from __future__ import annotations

from app.contracts import EvalCaseResult, EmailClassifierOutput, GoldenCase, ProducerUsage


def compute_case_result(
    case: GoldenCase,
    output: EmailClassifierOutput,
    usage: ProducerUsage | None,
    latency_ms: float,
    faithfulness: float,
    min_faithfulness: float = 0.85,
) -> EvalCaseResult:
    exact_match = output.category == case.expected_output.category
    passed = exact_match and faithfulness >= min_faithfulness

    return EvalCaseResult(
        case_id=case.id,
        category=case.expected_output.category,
        expected_category=case.expected_output.category,
        predicted_category=output.category,
        exact_category_match=exact_match,
        summary_expected=case.expected_output.summary,
        summary_actual=output.summary,
        summary_faithfulness=faithfulness,
        latency_ms=latency_ms,
        input_tokens=usage.input_tokens if usage else None,
        output_tokens=usage.output_tokens if usage else None,
        total_tokens=usage.total_tokens if usage else None,
        passed=passed,
        difficulty=case.expected_difficulty,
    )


def extract_usage(response_usage: object | None) -> ProducerUsage | None:
    if response_usage is None:
        return None
    try:
        return ProducerUsage(
            input_tokens=int(getattr(response_usage, "input_tokens", 0)),
            output_tokens=int(getattr(response_usage, "output_tokens", 0)),
            total_tokens=int(getattr(response_usage, "total_tokens", 0)),
        )
    except (ValueError, TypeError):
        return None

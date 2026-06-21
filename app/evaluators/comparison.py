from __future__ import annotations

from app.contracts import EvalCaseResult, RunDiff, ThresholdConfig


def compare_runs(
    current: list[EvalCaseResult],
    previous: list[EvalCaseResult],
) -> RunDiff:
    prev_map = {r.case_id: r for r in previous}
    curr_map = {r.case_id: r for r in current}

    regressions: list[str] = []
    improvements: list[str] = []

    for case_id, curr in curr_map.items():
        prev = prev_map.get(case_id)
        if not prev:
            continue
        if prev.passed and not curr.passed:
            regressions.append(case_id)
        elif not prev.passed and curr.passed:
            improvements.append(case_id)

    def pass_rate(rows: list[EvalCaseResult]) -> float:
        return sum(r.passed for r in rows) / len(rows) if rows else 0.0

    overall_delta = pass_rate(current) - pass_rate(previous)

    categories = sorted({r.expected_category for r in current + previous})
    category_delta: dict[str, float] = {}
    for category in categories:
        curr_rows = [r for r in current if r.expected_category == category]
        prev_rows = [r for r in previous if r.expected_category == category]
        category_delta[category] = pass_rate(curr_rows) - pass_rate(prev_rows)

    faithfulness_delta = (
        (sum(r.summary_faithfulness for r in current) / len(current))
        - (sum(r.summary_faithfulness for r in previous) / len(previous))
        if current and previous
        else 0.0
    )

    latency_delta = (
        (sum(r.latency_ms for r in current) / len(current))
        - (sum(r.latency_ms for r in previous) / len(previous))
        if current and previous
        else 0.0
    )

    token_delta = (
        (sum((r.total_tokens or 0) for r in current))
        - (sum((r.total_tokens or 0) for r in previous))
        if current and previous
        else 0
    )

    return RunDiff(
        pass_rate_delta=overall_delta,
        per_category_delta=category_delta,
        regressions=regressions,
        improvements=improvements,
        faithfulness_delta=faithfulness_delta,
        latency_delta=latency_delta,
        token_delta=token_delta,
    )


def classify_status(delta: float, cfg: ThresholdConfig) -> str:
    if delta <= -cfg.critical_delta:
        return "critical"
    if delta <= -cfg.warn_delta:
        return "warn"
    return "pass"


def determine_run_status(
    diff: RunDiff,
    cfg: ThresholdConfig,
    high_priority_categories: set[str] | None = None,
) -> str:
    high_priority_categories = high_priority_categories or {"billing", "account_access"}

    status = classify_status(diff.pass_rate_delta, cfg)

    for cat in high_priority_categories:
        cat_delta = diff.per_category_delta.get(cat, 0.0)
        if cat_delta <= -cfg.critical_delta:
            return "critical"

    if len(diff.regressions) >= cfg.max_regression_count:
        return "critical"

    return status

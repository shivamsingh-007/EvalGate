from __future__ import annotations

from datetime import datetime
from pathlib import Path

from app.contracts import EvalCaseResult, RunDiff
from app.reporting.chart_data import moving_average
from app.reporting.report_models import (
    CategoryDeltaRow,
    DriftStatus,
    ImprovementCard,
    RegressionCard,
    ReportModel,
    Scorecard,
    TrendPoint,
)
from app.storage.sqlite import get_connection, load_previous_run


def _load_history_runs(db_path: str | Path = "artifacts/eval.db") -> list[dict]:
    conn = get_connection(db_path)
    rows = conn.execute(
        "SELECT * FROM eval_runs ORDER BY created_at ASC"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def build_report(
    run_id: str,
    commit_sha: str,
    prompt_version: str,
    model_name: str,
    dataset_version: str,
    timestamp: str,
    results: list[EvalCaseResult],
    diff: RunDiff | None,
    status: str,
    artifact_path: str,
    db_path: str | Path = "artifacts/eval.db",
) -> ReportModel:
    passed = sum(1 for r in results if r.passed)
    pass_rate = passed / len(results) if results else 0.0
    avg_faithfulness = sum(r.summary_faithfulness for r in results) / len(results) if results else 0.0
    avg_latency = sum(r.latency_ms for r in results) / len(results) if results else 0.0
    total_tokens = sum((r.total_tokens or 0) for r in results)

    baseline_pass_rate: float | None = None
    baseline_faithfulness: float | None = None
    baseline_latency: float | None = None
    baseline_tokens: int | None = None
    pass_rate_delta: float | None = None
    faithfulness_delta: float | None = None
    latency_delta: float | None = None
    token_delta: int | None = None
    regression_count = 0
    improvement_count = 0

    if diff is not None:
        baseline_pass_rate = pass_rate - diff.pass_rate_delta
        baseline_faithfulness = avg_faithfulness - diff.faithfulness_delta
        baseline_latency = avg_latency - diff.latency_delta
        baseline_tokens = total_tokens - diff.token_delta
        pass_rate_delta = diff.pass_rate_delta
        faithfulness_delta = diff.faithfulness_delta
        latency_delta = diff.latency_delta
        token_delta = diff.token_delta
        regression_count = len(diff.regressions)
        improvement_count = len(diff.improvements)

    scorecard = Scorecard(
        pass_rate=round(pass_rate, 4),
        baseline_pass_rate=round(baseline_pass_rate, 4) if baseline_pass_rate is not None else None,
        pass_rate_delta=round(pass_rate_delta, 4) if pass_rate_delta is not None else None,
        avg_faithfulness=round(avg_faithfulness, 4),
        baseline_faithfulness=round(baseline_faithfulness, 4) if baseline_faithfulness is not None else None,
        faithfulness_delta=round(faithfulness_delta, 4) if faithfulness_delta is not None else None,
        avg_latency_ms=round(avg_latency, 2),
        baseline_latency_ms=round(baseline_latency, 2) if baseline_latency is not None else None,
        latency_delta=round(latency_delta, 2) if latency_delta is not None else None,
        total_tokens=total_tokens,
        baseline_tokens=baseline_tokens,
        token_delta=token_delta,
        regression_count=regression_count,
        improvement_count=improvement_count,
        status=status,
    )

    categories = sorted({r.expected_category for r in results})
    prev_results_map: dict[str, EvalCaseResult] = {}
    try:
        prev_run = load_previous_run(get_connection(db_path))
        if prev_run:
            for pr in prev_run["results"]:
                prev_results_map[pr["case_id"]] = EvalCaseResult.model_validate(pr)
    except Exception:
        prev_run = None

    category_deltas: list[CategoryDeltaRow] = []
    for cat in categories:
        cat_results = [r for r in results if r.expected_category == cat]
        cat_pass = sum(1 for r in cat_results if r.passed)
        cat_rate = cat_pass / len(cat_results) if cat_results else 0.0

        if prev_run:
            prev_cat = [pr for pr in prev_run["results"] if pr["category"] == cat]
            prev_cat_pass = sum(1 for pr in prev_cat if pr["passed"])
            prev_cat_rate = prev_cat_pass / len(prev_cat) if prev_cat else 0.0
            cat_delta = cat_rate - prev_cat_rate
        else:
            prev_cat_rate = 0.0
            cat_delta = None

        category_deltas.append(CategoryDeltaRow(
            category=cat,
            pass_rate=round(cat_rate, 4),
            baseline_pass_rate=round(prev_cat_rate, 4) if prev_run else None,
            delta=round(cat_delta, 4) if cat_delta is not None else None,
        ))

    regression_cards: list[RegressionCard] = []
    improvement_cards: list[ImprovementCard] = []
    if diff:
        for case_id in diff.regressions:
            curr = next(r for r in results if r.case_id == case_id)
            prev = prev_results_map.get(case_id)
            regression_cards.append(RegressionCard(
                case_id=case_id,
                category=curr.category,
                difficulty=curr.difficulty,
                expected_category=curr.expected_category,
                expected_summary=curr.summary_expected,
                baseline_category=prev.predicted_category if prev else curr.expected_category,
                baseline_summary=prev.summary_actual if prev else curr.summary_expected,
                baseline_faithfulness=prev.summary_faithfulness if prev else 1.0,
                baseline_latency_ms=prev.latency_ms if prev else 0.0,
                baseline_passed=prev.passed if prev else True,
                current_category=curr.predicted_category,
                current_summary=curr.summary_actual,
                current_faithfulness=curr.summary_faithfulness,
                current_latency_ms=curr.latency_ms,
                current_passed=curr.passed,
            ))

        for case_id in diff.improvements:
            curr = next(r for r in results if r.case_id == case_id)
            prev = prev_results_map.get(case_id)
            improvement_cards.append(ImprovementCard(
                case_id=case_id,
                category=curr.category,
                difficulty=curr.difficulty,
                expected_category=curr.expected_category,
                expected_summary=curr.summary_expected,
                baseline_category=prev.predicted_category if prev else curr.expected_category,
                baseline_summary=prev.summary_actual if prev else curr.summary_expected,
                baseline_faithfulness=prev.summary_faithfulness if prev else 0.0,
                baseline_passed=prev.passed if prev else False,
                current_category=curr.predicted_category,
                current_summary=curr.summary_actual,
                current_faithfulness=curr.summary_faithfulness,
                current_passed=curr.passed,
            ))

    trends: list[TrendPoint] = []
    try:
        history = _load_history_runs(db_path)
    except Exception:
        history = []
    for h in history:
        trends.append(TrendPoint(
            run_id=h["run_id"],
            label=h["run_id"][:12],
            pass_rate=h["pass_rate"],
            faithfulness=h["avg_faithfulness"],
            latency_ms=h["avg_latency_ms"],
        ))

    pass_rates = [t.pass_rate for t in trends]
    ma7 = moving_average(pass_rates, 7)
    current_ma7 = ma7[-1] if ma7 else None

    drift_baseline = pass_rate - (diff.pass_rate_delta if diff else 0.0)
    drift_warning = False
    drift_critical = False
    if current_ma7 is not None and baseline_pass_rate is not None:
        drift_warning = current_ma7 <= baseline_pass_rate - 0.03
        drift_critical = current_ma7 <= baseline_pass_rate - 0.08

    drift = DriftStatus(
        ma7_pass_rate=round(current_ma7, 4) if current_ma7 is not None else None,
        baseline_pass_rate=round(baseline_pass_rate, 4) if baseline_pass_rate is not None else None,
        warning=drift_warning,
        critical=drift_critical,
    )

    return ReportModel(
        run_id=run_id,
        commit_sha=commit_sha,
        prompt_version=prompt_version,
        model_name=model_name,
        dataset_version=dataset_version,
        timestamp=timestamp,
        scorecard=scorecard,
        category_deltas=category_deltas,
        regressions=regression_cards,
        improvements=improvement_cards,
        trends=trends,
        drift=drift,
        artifact_path=artifact_path,
    )

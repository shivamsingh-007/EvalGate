from __future__ import annotations

import asyncio
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from app.contracts import (
    EvalCaseResult,
    EvalRunSummary,
    GoldenCase,
    ThresholdConfig,
)
from app.evaluators.async_runner import run_evaluation
from app.evaluators.comparison import compare_runs, determine_run_status
from app.evaluators.deepeval_runner import persist_run
from app.prompt_loader import load_prompt_config
from app.reporting.report_builder import build_report
from app.reporting.report_renderer import render_html
from app.reporting.slack_notifier import (
    format_slack_payload,
    get_slack_webhook_url,
    send_slack_webhook,
)
from app.storage.repositories import load_golden_dataset, load_previous_results
from app.storage.sqlite import ensure_schema, get_connection, load_previous_run, save_run


def _validate_path(path: str | Path, label: str = "path") -> Path:
    p = Path(path)
    if p.is_absolute():
        raise ValueError(f"{label} must be a relative path, got absolute: '{path}'")
    if ".." in p.parts:
        raise ValueError(f"{label} '{path}' contains parent directory traversal ('..')")
    return p


def _get_git_sha() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], text=True
        ).strip()
    except (subprocess.SubprocessError, FileNotFoundError):
        return "unknown"


def _save_html_report(html: str, run_id: str, folder: str = "artifacts/reports") -> str:
    path = Path(folder)
    path.mkdir(parents=True, exist_ok=True)

    report_path = path / f"run-{run_id}.html"
    report_path.write_text(html, encoding="utf-8")

    latest = path / "latest.html"
    latest.write_text(html, encoding="utf-8")

    return str(report_path)


async def execute_eval_run(
    dataset_path: str | Path = "datasets/golden/support_email_classifier/v1.0.0.jsonl",
    prompt_path: str | Path = "prompts/support_email_classifier/v1.0.0.yaml",
    max_concurrent: int = 8,
    min_faithfulness: float = 0.85,
    db_path: str | Path = "artifacts/eval.db",
    deepeval_folder: str = "artifacts/deepeval",
    report_folder: str = "artifacts/reports",
    threshold_config: ThresholdConfig | None = None,
    high_priority_categories: set[str] | None = None,
    slack_webhook_url: str | None = None,
    dataset_version: str = "v1.0.0",
) -> dict:
    cfg = threshold_config or ThresholdConfig()
    high_priority_categories = high_priority_categories or {"billing", "account_access"}

    _validate_path(dataset_path, "dataset_path")
    _validate_path(prompt_path, "prompt_path")
    _validate_path(db_path, "db_path")
    _validate_path(deepeval_folder, "deepeval_folder")
    _validate_path(report_folder, "report_folder")

    prompt_config = load_prompt_config(prompt_path)
    cases = load_golden_dataset(dataset_path)

    commit_sha = _get_git_sha()
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    run_id = f"{commit_sha}-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}"

    results = await run_evaluation(
        cases=cases,
        prompt_path=prompt_path,
        max_concurrent=max_concurrent,
        min_faithfulness=min_faithfulness,
    )

    passed = sum(1 for r in results if r.passed)
    pass_rate = passed / len(results) if results else 0.0
    avg_faithfulness = sum(r.summary_faithfulness for r in results) / len(results) if results else 0.0
    avg_latency = sum(r.latency_ms for r in results) / len(results) if results else 0.0
    total_tokens = sum((r.total_tokens or 0) for r in results)

    previous_results = load_previous_results(deepeval_folder)
    previous_sqlite = load_previous_run(get_connection(db_path))

    diff = None
    if previous_results:
        diff = compare_runs(results, previous_results)

    diff_from_sqlite = None
    if previous_sqlite:
        prev_results = [EvalCaseResult.model_validate(r) for r in previous_sqlite["results"]]
        diff_from_sqlite = compare_runs(results, prev_results)

    active_diff = diff or diff_from_sqlite

    status = determine_run_status(
        active_diff or compare_runs(results, results),
        cfg,
        high_priority_categories,
    )

    summary = EvalRunSummary(
        run_id=run_id,
        created_at=datetime.now(timezone.utc),
        prompt_version=prompt_config.version_id,
        model_name=prompt_config.model,
        total_cases=len(results),
        passed_cases=passed,
        pass_rate=round(pass_rate, 4),
        avg_faithfulness=round(avg_faithfulness, 4),
        avg_latency_ms=round(avg_latency, 2),
        total_tokens=total_tokens,
        status=status,
    )

    artifact_path = persist_run(results, summary, deepeval_folder)

    conn = get_connection(db_path)
    ensure_schema(conn)
    save_run(
        conn,
        summary.model_dump(mode="json"),
        [r.model_dump(mode="json") for r in results],
    )
    conn.close()

    report_model = build_report(
        run_id=run_id,
        commit_sha=commit_sha,
        prompt_version=prompt_config.version_id,
        model_name=prompt_config.model,
        dataset_version=dataset_version,
        timestamp=timestamp,
        results=results,
        diff=active_diff,
        status=status,
        artifact_path=artifact_path,
        db_path=db_path,
    )

    html = render_html(report_model)
    html_path = _save_html_report(html, run_id, report_folder)

    report_url = os.environ.get("REPORT_BASE_URL", "")
    if report_url:
        report_url = f"{report_url.strip('/')}/run-{run_id}.html"

    slack_url = slack_webhook_url or get_slack_webhook_url()
    slack_sent = False
    if slack_url and status in ("warn", "critical"):
        worst_cat = None
        if report_model.category_deltas:
            worst = min(report_model.category_deltas, key=lambda c: c.delta if c.delta is not None else 0)
            if worst.delta is not None:
                worst_cat = (worst.category, worst.delta)

        payload = format_slack_payload(
            status=status,
            feature_name="support_email_classifier",
            prompt_version=prompt_config.version_id,
            model_name=prompt_config.model,
            pass_rate=pass_rate,
            pass_rate_delta=active_diff.pass_rate_delta if active_diff else None,
            regression_count=len(report_model.regressions),
            improvement_count=len(report_model.improvements),
            worst_category_delta=worst_cat,
            drift_warning=report_model.drift.warning,
            drift_critical=report_model.drift.critical,
            report_url=report_url if report_url else None,
        )
        slack_sent = send_slack_webhook(slack_url, payload)

    return {
        "run_id": run_id,
        "status": status,
        "summary": summary.model_dump(mode="json"),
        "diff": diff.model_dump(mode="json") if diff else None,
        "diff_from_sqlite": diff_from_sqlite.model_dump(mode="json") if diff_from_sqlite else None,
        "artifact_path": artifact_path,
        "html_report_path": html_path,
        "slack_notified": slack_sent,
        "total_cases": len(results),
        "passed_cases": passed,
        "pass_rate": round(pass_rate, 4),
        "avg_faithfulness": round(avg_faithfulness, 4),
        "avg_latency_ms": round(avg_latency, 2),
        "total_tokens": total_tokens,
    }


def main():
    report = asyncio.run(execute_eval_run())
    print(json.dumps(report, indent=2, default=str))
    return 0 if report["status"] in ("pass", "warn") else 1


if __name__ == "__main__":
    sys.exit(main())

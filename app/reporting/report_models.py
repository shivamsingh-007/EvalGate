from __future__ import annotations

from datetime import datetime


class Scorecard:
    def __init__(
        self,
        pass_rate: float,
        baseline_pass_rate: float | None,
        pass_rate_delta: float | None,
        avg_faithfulness: float,
        baseline_faithfulness: float | None,
        faithfulness_delta: float | None,
        avg_latency_ms: float,
        baseline_latency_ms: float | None,
        latency_delta: float | None,
        total_tokens: int,
        baseline_tokens: int | None,
        token_delta: int | None,
        regression_count: int,
        improvement_count: int,
        status: str,
    ):
        self.pass_rate = pass_rate
        self.baseline_pass_rate = baseline_pass_rate
        self.pass_rate_delta = pass_rate_delta
        self.avg_faithfulness = avg_faithfulness
        self.baseline_faithfulness = baseline_faithfulness
        self.faithfulness_delta = faithfulness_delta
        self.avg_latency_ms = avg_latency_ms
        self.baseline_latency_ms = baseline_latency_ms
        self.latency_delta = latency_delta
        self.total_tokens = total_tokens
        self.baseline_tokens = baseline_tokens
        self.token_delta = token_delta
        self.regression_count = regression_count
        self.improvement_count = improvement_count
        self.status = status


class CategoryDeltaRow:
    def __init__(self, category: str, pass_rate: float, baseline_pass_rate: float | None, delta: float | None):
        self.category = category
        self.pass_rate = pass_rate
        self.baseline_pass_rate = baseline_pass_rate
        self.delta = delta


class RegressionCard:
    def __init__(
        self,
        case_id: str,
        category: str,
        difficulty: str,
        expected_category: str,
        expected_summary: str,
        baseline_category: str,
        baseline_summary: str,
        baseline_faithfulness: float,
        baseline_latency_ms: float,
        baseline_passed: bool,
        current_category: str,
        current_summary: str,
        current_faithfulness: float,
        current_latency_ms: float,
        current_passed: bool,
    ):
        self.case_id = case_id
        self.category = category
        self.difficulty = difficulty
        self.expected_category = expected_category
        self.expected_summary = expected_summary
        self.baseline_category = baseline_category
        self.baseline_summary = baseline_summary
        self.baseline_faithfulness = baseline_faithfulness
        self.baseline_latency_ms = baseline_latency_ms
        self.baseline_passed = baseline_passed
        self.current_category = current_category
        self.current_summary = current_summary
        self.current_faithfulness = current_faithfulness
        self.current_latency_ms = current_latency_ms
        self.current_passed = current_passed


class ImprovementCard:
    def __init__(
        self,
        case_id: str,
        category: str,
        difficulty: str,
        expected_category: str,
        expected_summary: str,
        baseline_category: str,
        baseline_summary: str,
        baseline_faithfulness: float,
        baseline_passed: bool,
        current_category: str,
        current_summary: str,
        current_faithfulness: float,
        current_passed: bool,
    ):
        self.case_id = case_id
        self.category = category
        self.difficulty = difficulty
        self.expected_category = expected_category
        self.expected_summary = expected_summary
        self.baseline_category = baseline_category
        self.baseline_summary = baseline_summary
        self.baseline_faithfulness = baseline_faithfulness
        self.baseline_passed = baseline_passed
        self.current_category = current_category
        self.current_summary = current_summary
        self.current_faithfulness = current_faithfulness
        self.current_passed = current_passed


class TrendPoint:
    def __init__(self, run_id: str, label: str, pass_rate: float, faithfulness: float, latency_ms: float):
        self.run_id = run_id
        self.label = label
        self.pass_rate = pass_rate
        self.faithfulness = faithfulness
        self.latency_ms = latency_ms


class DriftStatus:
    def __init__(self, ma7_pass_rate: float | None, baseline_pass_rate: float | None, warning: bool, critical: bool):
        self.ma7_pass_rate = ma7_pass_rate
        self.baseline_pass_rate = baseline_pass_rate
        self.warning = warning
        self.critical = critical


class ReportModel:
    def __init__(
        self,
        run_id: str,
        commit_sha: str,
        prompt_version: str,
        model_name: str,
        dataset_version: str,
        timestamp: str,
        scorecard: Scorecard,
        category_deltas: list[CategoryDeltaRow],
        regressions: list[RegressionCard],
        improvements: list[ImprovementCard],
        trends: list[TrendPoint],
        drift: DriftStatus,
        artifact_path: str,
    ):
        self.run_id = run_id
        self.commit_sha = commit_sha
        self.prompt_version = prompt_version
        self.model_name = model_name
        self.dataset_version = dataset_version
        self.timestamp = timestamp
        self.scorecard = scorecard
        self.category_deltas = category_deltas
        self.regressions = regressions
        self.improvements = improvements
        self.trends = trends
        self.drift = drift
        self.artifact_path = artifact_path

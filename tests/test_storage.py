from __future__ import annotations

import json

import pytest

from app.contracts import EvalCaseResult, EvalRunSummary, GoldenCase
from app.evaluators.deepeval_runner import persist_run
from app.storage.repositories import load_golden_dataset


class TestPersistRun:
    def test_persist_and_load(self, tmp_path):
        run_id = "test-run-123"
        created_at = "2026-06-21T13:30:00Z"
        summary = EvalRunSummary(
            run_id=run_id,
            created_at=created_at,
            prompt_version="v1.0.0",
            model_name="claude-sonnet-4-20250514",
            total_cases=2,
            passed_cases=2,
            pass_rate=1.0,
            avg_faithfulness=0.95,
            avg_latency_ms=1000.0,
            total_tokens=300,
            status="pass",
        )
        results = [
            EvalCaseResult(
                case_id="sec_0001",
                category="billing",
                expected_category="billing",
                predicted_category="billing",
                exact_category_match=True,
                summary_expected="Expected",
                summary_actual="Actual",
                summary_faithfulness=0.95,
                latency_ms=1000.0,
                total_tokens=150,
                passed=True,
                difficulty="easy",
            ),
        ]

        path = persist_run(results, summary, folder=str(tmp_path))
        assert path.endswith(f"run_{run_id}.json")

        loaded = json.loads(open(path, encoding="utf-8").read())
        assert loaded["summary"]["run_id"] == run_id
        assert len(loaded["results"]) == 1


class TestLoadGoldenDataset:
    def test_loads_all_cases(self):
        cases = load_golden_dataset("datasets/golden/support_email_classifier/v1.0.0.jsonl")
        assert len(cases) == 75
        assert all(isinstance(c, GoldenCase) for c in cases)
        assert cases[0].id == "sec_0001"
        assert cases[-1].id == "sec_0075"

    def test_case_fields_populated(self):
        cases = load_golden_dataset("datasets/golden/support_email_classifier/v1.0.0.jsonl")
        case = cases[0]
        assert case.email_text
        assert case.expected_output.category in ("billing", "technical_issue", "account_access",
                                                 "feature_request", "cancellation", "sales", "general_inquiry")
        assert case.expected_difficulty in ("easy", "medium", "hard", "adversarial")
        assert len(case.expected_output.summary) >= 10

    def test_all_difficulties_present(self):
        cases = load_golden_dataset("datasets/golden/support_email_classifier/v1.0.0.jsonl")
        diffs = {c.expected_difficulty for c in cases}
        assert diffs == {"easy", "medium", "hard", "adversarial"}

from __future__ import annotations

import json
from pathlib import Path

from app.contracts import EvalCaseResult, EvalRunSummary, GoldenCase


def load_golden_dataset(path: str | Path = "datasets/golden/support_email_classifier/v1.0.0.jsonl") -> list[GoldenCase]:
    cases: list[GoldenCase] = []
    seen_ids: set[str] = set()
    with Path(path).open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            obj = json.loads(line)
            if "id" not in obj:
                continue
            case_id = obj["id"]
            if case_id in seen_ids:
                raise ValueError(f"Duplicate case ID '{case_id}' in dataset")
            seen_ids.add(case_id)
            cases.append(GoldenCase.model_validate(obj))
    return cases


def load_previous_results(path: str | Path = "artifacts/deepeval") -> list[EvalCaseResult] | None:
    p = Path(path)
    if not p.exists():
        return None
    run_files = sorted(p.glob("run_*.json"))
    if not run_files:
        return None
    latest = run_files[-1]
    data = json.loads(latest.read_text(encoding="utf-8"))
    return [EvalCaseResult.model_validate(r) for r in data.get("results", [])]

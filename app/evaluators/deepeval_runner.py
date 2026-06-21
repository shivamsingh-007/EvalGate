from __future__ import annotations

from app.contracts import EvalCaseResult, EvalRunSummary


def persist_run(results: list[EvalCaseResult], summary: EvalRunSummary, folder: str = "artifacts/deepeval") -> str:
    import json
    from datetime import timezone
    from pathlib import Path

    path = Path(folder)
    path.mkdir(parents=True, exist_ok=True)

    filename = f"run_{summary.run_id}.json"
    filepath = path / filename

    payload = {
        "summary": summary.model_dump(mode="json"),
        "results": [r.model_dump(mode="json") for r in results],
    }

    filepath.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return str(filepath)

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

from app.pipeline.execute_eval_run import execute_eval_run


def _format_pr_comment(result: dict) -> str:
    status = result["status"].upper()
    status_emoji = {"PASS": ":green_circle:", "WARN": ":yellow_circle:", "CRITICAL": ":red_circle:"}
    icon = status_emoji.get(status, ":question:")

    summary = result.get("summary", {})
    diff_data = result.get("diff") or result.get("diff_from_sqlite") or {}

    pass_rate = summary.get("pass_rate", 0.0)
    pass_rate_delta = diff_data.get("pass_rate_delta")
    faithfulness = summary.get("avg_faithfulness", 0.0)
    faithfulness_delta = diff_data.get("faithfulness_delta")
    regressions = diff_data.get("regressions", [])
    improvements = diff_data.get("improvements", [])
    category_deltas = diff_data.get("per_category_delta", {})

    worst_cat = None
    if category_deltas:
        worst = min(category_deltas.items(), key=lambda x: x[1])
        if worst[1] < 0:
            worst_cat = worst

    def pct(v: float) -> str:
        return f"{v * 100:.1f}%"

    def delta_str(v: float | None) -> str:
        if v is None:
            return ""
        sign = "+" if v >= 0 else ""
        return f" (`{sign}{v * 100:.1f}%`)"

    lines = [
        f"## Prompt Regression Gate — {icon} **{status}**",
        "",
        f"- Prompt version: `{summary.get('prompt_version', '?')}`",
        f"- Pass rate: `{pct(pass_rate)}`{delta_str(pass_rate_delta)}",
        f"- Faithfulness: `{faithfulness:.2f}`{delta_str(faithfulness_delta)}",
    ]

    if worst_cat:
        lines.append(f"- Worst category: `{worst_cat[0]}` (`{worst_cat[1] * 100:.1f}%`)")

    lines.append(f"- Regressions: `{len(regressions)}` | Improvements: `{len(improvements)}`")

    html_path = result.get("html_report_path", "")
    if html_path:
        lines.append("")
        lines.append(f"Full report is available in the workflow artifacts (`{html_path}`).")

    return "\n".join(lines)


def _write_json(path: str, data: dict) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, default=str)


def main() -> int:
    parser = argparse.ArgumentParser(description="CI entrypoint for prompt regression gate")
    parser.add_argument("--prompt-dir", default="prompts",
                        help="Directory containing prompt YAML files")
    parser.add_argument("--dataset", default="datasets/golden/support_email_classifier/v1.0.0.jsonl",
                        help="Path to golden dataset JSONL")
    parser.add_argument("--output-dir", default="artifacts",
                        help="Output directory for artifacts")
    args = parser.parse_args()

    dataset_path = args.dataset
    output_dir = Path(args.output_dir)
    db_path = output_dir / "eval.db"
    deepeval_folder = str(output_dir / "deepeval")
    report_folder = str(output_dir / "reports")

    result = asyncio.run(execute_eval_run(
        dataset_path=dataset_path,
        db_path=db_path,
        deepeval_folder=deepeval_folder,
        report_folder=report_folder,
        slack_webhook_url=None,
    ))

    gate_decision = {
        "status": result["status"],
        "run_id": result["run_id"],
        "pass_rate": result["pass_rate"],
        "pass_rate_delta": None,
        "regression_count": None,
        "improvement_count": None,
    }

    diff = result.get("diff") or result.get("diff_from_sqlite")
    if diff:
        gate_decision["pass_rate_delta"] = diff.get("pass_rate_delta")
        gate_decision["regression_count"] = len(diff.get("regressions", []))
        gate_decision["improvement_count"] = len(diff.get("improvements", []))

    _write_json(str(output_dir / "gate_decision.json"), gate_decision)

    pr_comment = {
        "body": _format_pr_comment(result),
    }
    _write_json(str(output_dir / "pr_comment.json"), pr_comment)

    print(f"Gate status: {result['status'].upper()}")
    print(f"Run ID: {result['run_id']}")
    print(f"Pass rate: {result['pass_rate']:.1%}")
    print(f"Report: {result.get('html_report_path', 'N/A')}")

    return 1 if result["status"] == "critical" else 0


if __name__ == "__main__":
    sys.exit(main())

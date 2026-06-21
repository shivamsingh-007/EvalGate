from __future__ import annotations

import json
import os
from typing import Any


def format_slack_payload(
    status: str,
    feature_name: str,
    prompt_version: str,
    model_name: str,
    pass_rate: float,
    pass_rate_delta: float | None,
    regression_count: int,
    improvement_count: int,
    worst_category_delta: tuple[str, float] | None,
    drift_warning: bool,
    drift_critical: bool,
    report_url: str | None = None,
) -> dict[str, Any]:
    emoji = {"pass": ":white_check_mark:", "warn": ":warning:", "critical": ":red_circle:"}
    status_icon = emoji.get(status, ":question:")

    delta_text = ""
    if pass_rate_delta is not None:
        sign = "+" if pass_rate_delta >= 0 else ""
        delta_text = f" ({sign}{pass_rate_delta:.1%})"

    drift_text = ""
    if drift_critical:
        drift_text = "\n*Drift:* :red_circle: critical (7-run MA)"
    elif drift_warning:
        drift_text = "\n*Drift:* :warning: warning (7-run MA)"

    worst_text = ""
    if worst_category_delta:
        cat, delta = worst_category_delta
        sign = "+" if delta >= 0 else ""
        worst_text = f"\n*Worst category:* {cat} ({sign}{delta:.1%})"

    blocks = [
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": (
                    f"{status_icon} *{status.upper()}* — {feature_name}\n"
                    f"Pass rate: {pass_rate:.1%}{delta_text}\n"
                    f"Regressions: {regression_count} | Improvements: {improvement_count}"
                    f"{worst_text}"
                    f"{drift_text}"
                ),
            },
        },
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": f"*Prompt:* {prompt_version} | *Model:* {model_name}",
            },
        },
    ]

    if report_url:
        blocks.append(
            {
                "type": "actions",
                "elements": [
                    {
                        "type": "button",
                        "text": {"type": "plain_text", "text": "Open full report"},
                        "url": report_url,
                    }
                ],
            }
        )

    return {"text": f"LLM Regression Report — {status.upper()}", "blocks": blocks}


def send_slack_webhook(
    webhook_url: str | None,
    payload: dict[str, Any],
) -> bool:
    if not webhook_url:
        return False
    import urllib.request

    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(webhook_url, data=data, method="POST")
    req.add_header("Content-Type", "application/json")
    try:
        urllib.request.urlopen(req)
        return True
    except Exception:
        return False


def get_slack_webhook_url() -> str | None:
    return os.environ.get("SLACK_WEBHOOK_URL")

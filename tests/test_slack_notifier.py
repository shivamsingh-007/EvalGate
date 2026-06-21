from __future__ import annotations

from app.reporting.slack_notifier import format_slack_payload


class TestFormatSlackPayload:
    def test_pass_status(self):
        payload = format_slack_payload(
            status="pass",
            feature_name="support_email_classifier",
            prompt_version="v1.0.0",
            model_name="claude-sonnet-4",
            pass_rate=0.95,
            pass_rate_delta=0.02,
            regression_count=0,
            improvement_count=0,
            worst_category_delta=None,
            drift_warning=False,
            drift_critical=False,
        )
        assert "PASS" in payload["blocks"][0]["text"]["text"]
        assert payload["blocks"][0]["text"]["text"].startswith(":white_check_mark:")

    def test_warn_status(self):
        payload = format_slack_payload(
            status="warn",
            feature_name="support_email_classifier",
            prompt_version="v1.0.0",
            model_name="claude-sonnet-4",
            pass_rate=0.88,
            pass_rate_delta=-0.04,
            regression_count=6,
            improvement_count=2,
            worst_category_delta=("billing", -0.1),
            drift_warning=True,
            drift_critical=False,
        )
        text = payload["blocks"][0]["text"]["text"]
        assert "WARN" in text
        assert "88.0%" in text
        assert "-4.0%" in text
        assert "billing" in text
        assert "-10.0%" in text

    def test_critical_status(self):
        payload = format_slack_payload(
            status="critical",
            feature_name="support_email_classifier",
            prompt_version="v1.0.0",
            model_name="claude-sonnet-4",
            pass_rate=0.75,
            pass_rate_delta=-0.15,
            regression_count=20,
            improvement_count=1,
            worst_category_delta=("billing", -0.25),
            drift_warning=False,
            drift_critical=True,
        )
        text = payload["blocks"][0]["text"]["text"]
        assert "CRITICAL" in text
        assert "75.0%" in text
        assert "drift" in text.lower()

    def test_no_delta(self):
        payload = format_slack_payload(
            status="pass",
            feature_name="test",
            prompt_version="v1",
            model_name="m",
            pass_rate=1.0,
            pass_rate_delta=None,
            regression_count=0,
            improvement_count=0,
            worst_category_delta=None,
            drift_warning=False,
            drift_critical=False,
        )
        assert "PASS" in payload["blocks"][0]["text"]["text"]

    def test_report_url_includes_button(self):
        payload = format_slack_payload(
            status="pass",
            feature_name="test",
            prompt_version="v1",
            model_name="m",
            pass_rate=1.0,
            pass_rate_delta=None,
            regression_count=0,
            improvement_count=0,
            worst_category_delta=None,
            drift_warning=False,
            drift_critical=False,
            report_url="https://example.com/report.html",
        )
        assert len(payload["blocks"]) == 3
        assert "actions" in payload["blocks"][-1]["type"]

    def test_no_report_url_no_button(self):
        payload = format_slack_payload(
            status="pass",
            feature_name="test",
            prompt_version="v1",
            model_name="m",
            pass_rate=1.0,
            pass_rate_delta=None,
            regression_count=0,
            improvement_count=0,
            worst_category_delta=None,
            drift_warning=False,
            drift_critical=False,
        )
        assert len(payload["blocks"]) == 2

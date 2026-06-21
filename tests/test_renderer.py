from __future__ import annotations

from app.reporting.report_renderer import render_html, _delta_class, _delta_str, _fmt_ms, _fmt_pct, _fmt_tokens
from tests.test_report_models import make_report_model


class TestFormatHelpers:
    def test_delta_class_positive(self):
        assert _delta_class(0.05) == "delta-good"

    def test_delta_class_negative_small(self):
        assert _delta_class(-0.02) == "delta-warn"
        assert _delta_class(-0.01) == "delta-warn"

    def test_delta_class_negative_large(self):
        assert _delta_class(-0.05) == "delta-bad"
        assert _delta_class(-0.03) == "delta-bad"

    def test_delta_class_none(self):
        assert _delta_class(None) == "delta-neutral"

    def test_delta_str_positive(self):
        assert _delta_str(0.05) == "+5.00%"

    def test_delta_str_negative(self):
        assert _delta_str(-0.04) == "-4.00%"

    def test_delta_str_none(self):
        assert _delta_str(None) == "—"

    def test_fmt_pct(self):
        assert _fmt_pct(0.875) == "87.5%"
        assert _fmt_pct(1.0) == "100.0%"

    def test_fmt_ms(self):
        assert _fmt_ms(1500.5) == "1500 ms"
        assert _fmt_ms(812.3) == "812 ms"

    def test_fmt_tokens(self):
        assert _fmt_tokens(500) == "500"
        assert _fmt_tokens(1500) == "1.5K"
        assert _fmt_tokens(1500000) == "1.5M"


class TestRenderHtml:
    def test_renders_valid_html(self):
        report = make_report_model()
        html = render_html(report)
        assert html.startswith("<!DOCTYPE html>")
        assert "</html>" in html

    def test_contains_run_id(self):
        report = make_report_model()
        html = render_html(report)
        assert "test-run-001" in html

    def test_contains_scorecard_values(self):
        report = make_report_model()
        html = render_html(report)
        assert "88.0%" in html
        assert "warn" in html

    def test_contains_category_table(self):
        report = make_report_model()
        html = render_html(report)
        assert "billing" in html
        assert "account_access" in html

    def test_contains_regression_card(self):
        report = make_report_model()
        html = render_html(report)
        assert "sec_0001" in html

    def test_contains_improvement_card(self):
        report = make_report_model()
        html = render_html(report)
        assert "sec_0042" in html

    def test_contains_canvas_chart(self):
        report = make_report_model()
        html = render_html(report)
        assert "trendChart" in html

    def test_contains_drift_section(self):
        report = make_report_model()
        html = render_html(report)
        assert "Drift" in html or "drift" in html

    def test_empty_regressions_shows_message(self):
        report = make_report_model()
        report.regressions = []
        html = render_html(report)
        assert "No regressions" in html

    def test_empty_improvements_shows_message(self):
        report = make_report_model()
        report.improvements = []
        html = render_html(report)
        assert "No improvements" in html

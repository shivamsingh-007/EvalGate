from __future__ import annotations

from app.reporting.report_models import ReportModel

def _html_escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;").replace("'", "&#x27;")

STATUS_COLORS = {"pass": "#22c55e", "warn": "#f59e0b", "critical": "#ef4444"}


def _delta_class(delta: float | None) -> str:
    if delta is None:
        return "delta-neutral"
    if delta >= 0:
        return "delta-good"
    if delta > -0.03:
        return "delta-warn"
    return "delta-bad"


def _delta_str(delta: float | None, suffix: str = "") -> str:
    if delta is None:
        return "—"
    sign = "+" if delta >= 0 else ""
    return f"{sign}{delta:.2%}{suffix}"


def _fmt_pct(v: float) -> str:
    return f"{v:.1%}"


def _fmt_ms(v: float) -> str:
    return f"{v:.0f} ms"


def _fmt_tokens(v: int) -> str:
    if v >= 1_000_000:
        return f"{v / 1_000_000:.1f}M"
    if v >= 1_000:
        return f"{v / 1_000:.1f}K"
    return str(v)


def render_html(report: ReportModel) -> str:
    sc = report.scorecard
    status_color = STATUS_COLORS.get(sc.status, "#6b7280")

    category_rows = "".join(
        f"""<tr>
          <td>{cd.category}</td>
          <td>{_fmt_pct(cd.pass_rate)}</td>
          <td>{_fmt_pct(cd.baseline_pass_rate) if cd.baseline_pass_rate is not None else '—'}</td>
          <td class="{_delta_class(cd.delta)}">{_delta_str(cd.delta)}</td>
        </tr>"""
        for cd in report.category_deltas
    )

    regression_cards = "".join(
        f"""<div class="regression-card">
          <div class="regression-header">
            <span class="case-id">{_html_escape(rc.case_id)}</span>
            <span class="tag">{rc.category}</span>
            <span class="tag difficulty-{rc.difficulty}">{rc.difficulty}</span>
          </div>
          <div class="comparison">
            <div class="side">
              <div class="side-label expected">Expected</div>
              <div><strong>category:</strong> {rc.expected_category}</div>
              <div><strong>summary:</strong> {_html_escape(rc.expected_summary)}</div>
            </div>
            <div class="side baseline">
              <div class="side-label baseline-label">Baseline ({'PASS' if rc.baseline_passed else 'FAIL'})</div>
              <div><strong>category:</strong> {rc.baseline_category}</div>
              <div><strong>summary:</strong> {_html_escape(rc.baseline_summary)}</div>
              <div><strong>faithfulness:</strong> {rc.baseline_faithfulness:.2f}</div>
              <div><strong>latency:</strong> {rc.baseline_latency_ms:.0f}ms</div>
            </div>
            <div class="side current">
              <div class="side-label current-label">Current ({'PASS' if rc.current_passed else 'FAIL'})</div>
              <div><strong>category:</strong> {rc.current_category}</div>
              <div><strong>summary:</strong> {_html_escape(rc.current_summary)}</div>
              <div><strong>faithfulness:</strong> {rc.current_faithfulness:.2f}</div>
              <div><strong>latency:</strong> {rc.current_latency_ms:.0f}ms</div>
            </div>
          </div>
        </div>"""
        for rc in report.regressions
    )

    improvement_cards = "".join(
        f"""<div class="improvement-card">
          <div class="regression-header">
            <span class="case-id">{_html_escape(ic.case_id)}</span>
            <span class="tag">{ic.category}</span>
            <span class="tag difficulty-{ic.difficulty}">{ic.difficulty}</span>
          </div>
          <div class="comparison">
            <div class="side">
              <div class="side-label expected">Expected</div>
              <div><strong>category:</strong> {ic.expected_category}</div>
              <div><strong>summary:</strong> {_html_escape(ic.expected_summary)}</div>
            </div>
            <div class="side baseline">
              <div class="side-label baseline-label">Baseline (FAIL)</div>
              <div><strong>category:</strong> {ic.baseline_category}</div>
              <div><strong>faithfulness:</strong> {ic.baseline_faithfulness:.2f}</div>
            </div>
            <div class="side current">
              <div class="side-label current-label">Current (PASS)</div>
              <div><strong>category:</strong> {ic.current_category}</div>
              <div><strong>faithfulness:</strong> {ic.current_faithfulness:.2f}</div>
            </div>
          </div>
        </div>"""
        for ic in report.improvements
    )

    trend_points_json = []
    for tp in report.trends:
        trend_points_json.append(
            f"{{label: '{tp.label}', passRate: {tp.pass_rate:.4f}, faithfulness: {tp.faithfulness:.4f}, latency: {tp.latency_ms:.1f}}}"
        )
    trend_data = "[\n" + ",\n".join(trend_points_json) + "\n]"

    drift_text = ""
    ma7 = report.drift.ma7_pass_rate
    baseline = report.drift.baseline_pass_rate
    if ma7 is not None and baseline is not None:
        direction = ""
        if report.drift.critical:
            direction = "Critical"
        elif report.drift.warning:
            direction = "Warning"
        else:
            direction = "Normal"
        drift_text = f"<strong>7-run MA:</strong> {ma7:.1%} vs baseline {baseline:.1%} — <span class='drift-{direction.lower()}'>{direction}</span>"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>LLM Regression Report — {report.run_id}</title>
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #0f172a; color: #e2e8f0; padding: 24px; }}
  h1 {{ font-size: 1.5rem; margin-bottom: 4px; }}
  h2 {{ font-size: 1.15rem; margin: 24px 0 12px; color: #94a3b8; }}
  .meta {{ color: #64748b; font-size: 0.85rem; margin-bottom: 20px; }}
  .meta span {{ margin-right: 16px; }}
  .scorecard {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 12px; margin-bottom: 24px; }}
  .card {{ background: #1e293b; border-radius: 8px; padding: 16px; }}
  .card-label {{ font-size: 0.75rem; color: #64748b; text-transform: uppercase; letter-spacing: 0.5px; }}
  .card-value {{ font-size: 1.4rem; font-weight: 700; margin-top: 4px; }}
  .card-delta {{ font-size: 0.85rem; margin-top: 2px; }}
  .status-badge {{ display: inline-block; padding: 4px 12px; border-radius: 999px; font-size: 0.8rem; font-weight: 600; color: #fff; background: {status_color}; }}
  .delta-good {{ color: #22c55e; }}
  .delta-warn {{ color: #f59e0b; }}
  .delta-bad {{ color: #ef4444; }}
  .delta-neutral {{ color: #64748b; }}
  table {{ width: 100%; border-collapse: collapse; margin-bottom: 24px; }}
  th, td {{ text-align: left; padding: 8px 12px; border-bottom: 1px solid #1e293b; }}
  th {{ color: #64748b; font-size: 0.8rem; text-transform: uppercase; }}
  tr:hover {{ background: #1e293b; }}
  .regression-card, .improvement-card {{ background: #1e293b; border-radius: 8px; padding: 16px; margin-bottom: 12px; }}
  .regression-header {{ margin-bottom: 12px; }}
  .case-id {{ font-weight: 700; font-family: monospace; }}
  .tag {{ display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 0.75rem; margin-left: 8px; background: #334155; color: #94a3b8; }}
  .difficulty-easy {{ background: #14532d; color: #4ade80; }}
  .difficulty-medium {{ background: #713f12; color: #fbbf24; }}
  .difficulty-hard {{ background: #7c2d12; color: #fb923c; }}
  .difficulty-adversarial {{ background: #7f1d1d; color: #fca5a5; }}
  .comparison {{ display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 12px; }}
  .side {{ padding: 8px 12px; border-radius: 6px; font-size: 0.85rem; line-height: 1.6; }}
  .side-label {{ font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.5px; margin-bottom: 6px; }}
  .expected {{ background: #1a1a2e; }}
  .expected .side-label {{ color: #60a5fa; }}
  .baseline {{ background: #1e293b; }}
  .baseline-label {{ color: #94a3b8; }}
  .current {{ background: #1e293b; }}
  .current-label {{ color: #fbbf24; }}
  .chart {{ background: #1e293b; border-radius: 8px; padding: 16px; margin-bottom: 24px; }}
  .drift {{ background: #1e293b; border-radius: 8px; padding: 12px 16px; font-size: 0.85rem; margin-bottom: 24px; }}
  .drift-ok {{ color: #4ade80; }}
  .drift-warning {{ color: #f59e0b; }}
  .drift-critical {{ color: #ef4444; }}
  .empty {{ color: #64748b; text-align: center; padding: 24px; }}
</style>
</head>
<body>

<h1>LLM Regression Report</h1>
<div class="meta">
  <span>Run: <strong>{report.run_id}</strong></span>
  <span>Commit: <code>{report.commit_sha}</code></span>
  <span>Prompt: {report.prompt_version}</span>
  <span>Model: {report.model_name}</span>
  <span>Dataset: {report.dataset_version}</span>
  <span>{report.timestamp}</span>
  <span class="status-badge">{sc.status.upper()}</span>
</div>

<h2>Scorecard</h2>
<div class="scorecard">
  <div class="card">
    <div class="card-label">Pass Rate</div>
    <div class="card-value">{_fmt_pct(sc.pass_rate)}</div>
    <div class="card-delta {_delta_class(sc.pass_rate_delta)}">{_delta_str(sc.pass_rate_delta)}</div>
  </div>
  <div class="card">
    <div class="card-label">Avg Faithfulness</div>
    <div class="card-value">{sc.avg_faithfulness:.2f}</div>
    <div class="card-delta {_delta_class(sc.faithfulness_delta)}">{_delta_str(sc.faithfulness_delta)}</div>
  </div>
  <div class="card">
    <div class="card-label">Avg Latency</div>
    <div class="card-value">{_fmt_ms(sc.avg_latency_ms)}</div>
    <div class="card-delta {_delta_class(sc.latency_delta)}">{_delta_str(sc.latency_delta, ' ms')}</div>
  </div>
  <div class="card">
    <div class="card-label">Total Tokens</div>
    <div class="card-value">{_fmt_tokens(sc.total_tokens)}</div>
    <div class="card-delta {_delta_class(sc.token_delta)}">{_delta_str(sc.token_delta) if sc.token_delta is not None else ''}</div>
  </div>
  <div class="card">
    <div class="card-label">Regressions</div>
    <div class="card-value" style="color:#ef4444">{sc.regression_count}</div>
  </div>
  <div class="card">
    <div class="card-label">Improvements</div>
    <div class="card-value" style="color:#22c55e">{sc.improvement_count}</div>
  </div>
</div>

<h2>Category Deltas</h2>
<table>
  <thead><tr><th>Category</th><th>Pass Rate</th><th>Baseline</th><th>Delta</th></tr></thead>
  <tbody>{category_rows}</tbody>
</table>

<h2>Drift Detection</h2>
<div class="drift">{drift_text}</div>

<h2>Trends (Last {len(report.trends)} Runs)</h2>
<div class="chart">
  <canvas id="trendChart" style="width:100%;height:300px;"></canvas>
</div>
<script>
const data = {trend_data};
if (data.length > 0) {{
  const canvas = document.getElementById('trendChart');
  const ctx = canvas.getContext('2d');
  const dpr = window.devicePixelRatio || 1;
  const rect = canvas.parentElement.getBoundingClientRect();
  canvas.width = rect.width * dpr;
  canvas.height = 300 * dpr;
  canvas.style.width = rect.width + 'px';
  canvas.style.height = '300px';
  ctx.scale(dpr, dpr);
  const w = rect.width;
  const h = 300;
  const p = {{top: 30, right: 120, bottom: 40, left: 50}};
  const pw = w - p.left - p.right;
  const ph = h - p.top - p.bottom;

  const labels = data.map(d => d.label);
  const passValues = data.map(d => d.passRate);
  const faithValues = data.map(d => d.faithfulness);
  const minV = 0.5;
  const maxV = 1.0;
  const scaleY = (v) => p.top + ph * (1 - (v - minV) / (maxV - minV));

  // grid
  ctx.strokeStyle = '#1e293b';
  ctx.lineWidth = 1;
  for (let i = 0; i <= 5; i++) {{
    const y = p.top + (ph / 5) * i;
    ctx.beginPath(); ctx.moveTo(p.left, y); ctx.lineTo(p.left + pw, y); ctx.stroke();
    const val = maxV - (i / 5) * (maxV - minV);
    ctx.fillStyle = '#64748b'; ctx.font = '10px sans-serif'; ctx.textAlign = 'right';
    ctx.fillText(val.toFixed(2), p.left - 6, y + 4);
  }}

  // axes labels
  ctx.fillStyle = '#64748b'; ctx.font = '10px sans-serif'; ctx.textAlign = 'center';
  labels.forEach((l, i) => {{
    const x = p.left + (pw / (labels.length - 1 || 1)) * i;
    ctx.fillText(l, x, h - 8);
  }});

  // pass rate line
  const drawLine = (values, color, dash) => {{
    ctx.strokeStyle = color; ctx.lineWidth = 2; ctx.setLineDash(dash || []);
    ctx.beginPath();
    values.forEach((v, i) => {{
      if (v === null) return;
      const x = p.left + (pw / (values.length - 1 || 1)) * i;
      const y = scaleY(v);
      i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
    }});
    ctx.stroke();
    ctx.setLineDash([]);
  }};

  drawLine(passValues, '#22c55e');
  drawLine(faithValues, '#60a5fa', [4, 4]);

  // legend
  ctx.font = '11px sans-serif';
  ctx.fillStyle = '#22c55e'; ctx.fillRect(w - 110, p.top + 4, 10, 10);
  ctx.fillStyle = '#e2e8f0'; ctx.textAlign = 'left'; ctx.fillText('Pass Rate', w - 96, p.top + 14);
  ctx.fillStyle = '#60a5fa'; ctx.fillRect(w - 110, p.top + 22, 10, 10);
  ctx.fillStyle = '#e2e8f0'; ctx.textAlign = 'left'; ctx.fillText('Faithfulness', w - 96, p.top + 32);
}}
</script>

<h2>Regressions ({len(report.regressions)})</h2>
{"".join(regression_cards) if regression_cards else '<div class="empty">No regressions — clean run!</div>'}

<h2>Improvements ({len(report.improvements)})</h2>
{"".join(improvement_cards) if improvement_cards else '<div class="empty">No improvements in this run.</div>'}

</body>
</html>"""

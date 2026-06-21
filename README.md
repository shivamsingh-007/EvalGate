# Model Regression Detection System

> Teams ship prompt changes blind — I built the CI/CD layer that catches regressions before users do.

<p align="center">
  <img src="docs/assets/architecture-flow.svg" width="800" alt="Pipeline Architecture Flow">
</p>

## Problem

Prompt changes are the most common cause of LLM quality regressions. A harmless-looking edit to a system prompt can flip category assignments, degrade summary faithfulness, or introduce silent failures. Most teams have no safety net — prompts ship to production with no evaluation, no diff, and no rollback signal.

## Why This Matters

Without a regression gate, a bad prompt change reaches every user before anyone notices. The evaluation cost is deferred to customer support, trust is eroded one silent failure at a time, and the team has no way to approve or reject a prompt change the same way they would a code change.

## Solution

A CI/CD-style regression detection system for LLM features that evaluates prompt and model changes against a human-curated golden dataset, compares results to the previous approved baseline, generates HTML diff reports, sends Slack alerts, and blocks merges on critical regressions before degraded outputs reach production.

### Core Components

- **Prompt versioning** — Prompts are YAML artifacts with version metadata, category definitions, and few-shot examples, treated as deployable config.
- **Golden dataset** — 75 human-curated cases (30 easy, 20 medium, 15 hard, 10 adversarial), balanced across 7 categories, with typed Pydantic v2 contracts.
- **Async evaluation engine** — Concurrent classification via Claude API with structured outputs, faithfulness scoring via Ragas, and token/latency capture.
- **Run-to-run diffing** — Compares current results against the previous approved baseline across category accuracy, faithfulness, latency, and token usage.
- **HTML diff report** — Self-contained report with scorecard, category deltas, side-by-side regression cards, trend chart with 7-run moving average drift signal.
- **Slack alerts** — Pass/warn/critical notifications with headline numbers and deep link to the full report.
- **GitHub Actions gate** — Workflow triggers on `prompts/**`, `app/**`, or `datasets/**`, posts a structured verdict on the PR, fails the job on critical regressions.

## Gate Policy

<p align="center">
  <img src="docs/assets/gate-policy.svg" width="700" alt="Gate Policy Decision Matrix">
</p>

## Architecture

<p align="center">
  <img src="docs/assets/system-architecture.svg" width="850" alt="System Architecture Module Map">
</p>

## Outcome

Prompt changes became measurable, reviewable, and blockable — the same engineering hygiene every code change gets, applied to LLM configuration.

## Repository Map

```
.github/workflows/        → CI workflow definitions
app/pipeline/              → eval orchestration, CI entrypoint
app/evaluators/            → async runner, metrics, comparison, Ragas/DeepEval
app/reporting/             → HTML reports, Slack notifications
app/storage/               → SQLite persistence, dataset loading
app/observability/         → Langfuse tracing
datasets/golden/           → 75 human-curated cases (JSONL)
prompts/                   → versioned prompt configs (YAML)
docs/assets/               → SVG architecture diagrams
Dockerfile                 → multi-stage containerized eval stack
compose.yaml               → local Docker runs
```

## Tech Stack

Python 3.12, Claude API, DeepEval, Ragas, Langfuse, GitHub Actions, Slack Webhooks, SQLite, Docker, Pydantic v2

## Quick Start

```bash
cp .env.example .env  # Add ANTHROPIC_API_KEY
docker compose up

# Or without Docker:
pip install ".[eval]"
python -m app.pipeline.ci_entrypoint --output-dir artifacts
```

Artifacts are written to `./artifacts/`:
- `reports/` — HTML diff report
- `eval.db` — SQLite run history
- `gate_decision.json` — CI verdict
- `pr_comment.json` — PR comment body

## CI Behavior

The `prompt-regression-gate` workflow runs when a PR to `main` changes:
- `prompts/**` — prompt YAML files
- `app/**` — evaluator logic
- `datasets/**` — golden dataset
- `.github/workflows/prompt-regression-gate.yml` — workflow itself

Required status check: `prompt-regression-gate / eval`

## Failure Modes

| Symptom | Likely Cause | Resolution |
|---------|-------------|------------|
| Workflow fails at build step | Docker build error | Check Dockerfile, disk space |
| "ANTHROPIC_API_KEY not set" | Missing secret | Add secret to repo settings |
| Evaluation fails mid-run | API error, timeout | Rerun via `workflow_dispatch` |
| PR comment not posted | Fork PR (read-only token) | Check workflow logs |
| `gate_decision.json` not found | Pipeline crashed before writing | Check eval output |

## What I'd Do Next

- Add shadow-mode evals on sampled production traces to catch regressions the golden dataset misses.
- Introduce baseline approval workflows so prompt releases require explicit sign-off.
- Expand from one classifier to multiple LLM features under the same control plane.

## Interview Note

> Most candidates can build an LLM feature. I built the release safety system around it. This project is evidence of engineering judgment under deployment risk — treating prompts as deployable artifacts, separating evaluation execution from release policy, and designing for operations, reproducibility, and failure prevention rather than just demo accuracy.

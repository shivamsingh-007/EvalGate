# Prompt Regression Gate

## Objective

Wire CI/CD around the prompt evaluation pipeline so that any PR changing `prompts/**`, `app/**`, or `datasets/**` triggers a full regression evaluation. The workflow posts a structured verdict comment on the PR, uploads the HTML report artifact, and fails the job on critical regressions. Branch protection on `main` blocks merge when the check fails, making the LLM gate a required engineering control.

## Requirements

### Must Have

- GitHub Actions workflow in `.github/workflows/prompt-regression-gate.yml` triggered by `pull_request` on `main` with path filters for `prompts/**`, `app/**`, `datasets/**`, and its own workflow file.
- `workflow_dispatch` for manual reruns.
- Concurrency group that cancels in-progress runs on new pushes.
- Dockerfile (multi-stage, `python:3.12-slim`) that containerizes the eval stack.
- `.dockerignore` excluding `.git`, `__pycache__`, `artifacts`, etc.
- `compose.yaml` for local Docker runs.
- A new `app/pipeline/ci_entrypoint.py` that:
  - Accepts `--prompt-dir`, `--dataset`, `--output-dir` CLI args.
  - Runs evaluation via existing `execute_eval_run`.
  - Reads previous run from SQLite or DeepEval artifacts as baseline.
  - Writes `artifacts/gate_decision.json` with `{status, ...}`.
  - Writes `artifacts/pr_comment.json` with formatted markdown body.
- Workflow calls one container command, not ad hoc shell steps.
- PR comment with status, pass rate delta, faithfulness delta, worst category, regressions/improvements, drift, artifact link.
- On critical: job fails (non-zero exit), blocking merge via branch protection.
- `permissions: { contents: read, pull-requests: write, issues: write }`.
- `timeout-minutes: 30`.
- Secrets wired: `ANTHROPIC_API_KEY`, `LANGFUSE_*`, `SLACK_WEBHOOK_URL`.
- README covering system purpose, CI behavior, gate policy, secrets, runbooks, common failure modes.

### Nice to Have

- Public-fork PR behavior documented (read-only tokens on forks).
- Latest approved baseline persisted separately from last attempted run.
- Branch protection documented in README.

## Constraints

- Python 3.12 runtime inside Docker.
- Anthropic API key required — no offline fallback.
- Docker must be available on the runner (GitHub Actions ubuntu-latest).
- Existing `execute_eval_run` pipeline must remain unchanged — `ci_entrypoint.py` wraps it.
- Test suite must continue passing (105 tests).

## Edge Cases

- **Empty artifacts directory on first run**: No previous baseline exists — ci_entrypoint should handle missing baseline gracefully (use current run as self-baseline, all deltas = 0).
- **Path filter skips the workflow**: Branch protection leaves the check pending. Name the check intentionally in docs so it's clear why it shows pending.
- **Fork PR**: GITHUB_TOKEN has read-only permissions; comment step silently fails. Document this in README.
- **API key missing**: `execute_eval_run` will fail. The workflow will fail with a clear error. Document as a prerequisite.
- **Concurrent runs on same PR**: New push cancels old run via concurrency group.
- **Docker build failure**: Step fails early before any evaluation. Ensure `/artifacts` mount exists.

## Definition of Done

- [ ] `.github/workflows/prompt-regression-gate.yml` exists with correct triggers, permissions, concurrency, and steps.
- [ ] `Dockerfile` builds successfully and runs `ci_entrypoint.py`.
- [ ] `.dockerignore` excludes unnecessary files.
- [ ] `compose.yaml` lets a developer run `docker compose up` locally with a `.env` file.
- [ ] `app/pipeline/ci_entrypoint.py` accepts CLI args, wraps `execute_eval_run`, writes `gate_decision.json` and `pr_comment.json`.
- [ ] PR comment renders with status badge, pass rate delta, faithfulness delta, worst category, regression/improvement counts, drift, and artifact link.
- [ ] Workflow exits non-zero on critical status.
- [ ] README covers system purpose, CI behavior, required secrets, gate policy, local run instructions, and failure modes.
- [ ] All 105 existing tests still pass.

## Open Questions

- Should `ci_entrypoint.py` always compare against the last successful run, or should the baseline be pinned to a specific prompt version? (Design decision: compare against last successful run in SQLite by default.)
- Langfuse env vars — should these be optional in the workflow (fail open if missing) or required?

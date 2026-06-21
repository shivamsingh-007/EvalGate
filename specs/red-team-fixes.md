# Spec: Red-Team Security Fixes

## Objective

Implement all 8 confirmed findings from the red-team convergence audit. Zero behavioral changes to the evaluation pipeline — only security hardening and error resilience.

## Files Touched

- `app/evaluators/async_runner.py` — return_exceptions, API timeout, Ragas timeout
- `app/classifier.py` — prompt guardrails + delimiters (sync classifier)
- `app/evaluators/ragas_runner.py` — add timeout to faithfulness scorer
- `app/reporting/report_renderer.py` — HTML-escape all user-controlled fields
- `app/storage/repositories.py` — dedup check on golden dataset load
- `app/storage/sqlite.py` — INSERT OR IGNORE with existence check
- `app/pipeline/execute_eval_run.py` — path validation for configurable paths

## Commands

- Test: `python -m pytest tests/ -v`
- Lint: `python -m ruff check app/ tests/`
- Typecheck: `python -m mypy app/`

## Boundaries

- Always: Fix only the specific vulnerability, add a test if one doesn't already cover it
- Ask first: Any behavioral change beyond the 8 findings
- Never: Change contracts (Pydantic models), alter the eval pipeline logic, remove existing tests

from __future__ import annotations

from langfuse.decorators import langfuse_context, observe


@observe()
async def trace_eval_case(
    case_id: str,
    prompt_version: str,
    dataset_version: str,
    difficulty: str,
    category: str,
    passed: bool,
):
    langfuse_context.update_current_trace(
        name="support-email-eval",
        user_id="ci-pipeline",
        metadata={
            "case_id": case_id,
            "prompt_version": prompt_version,
            "dataset_version": dataset_version,
            "difficulty": difficulty,
            "category": category,
            "passed": passed,
        },
        tags=["evaluation", "support-classifier"],
    )

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Category = Literal[
    "billing",
    "technical_issue",
    "account_access",
    "feature_request",
    "cancellation",
    "sales",
    "general_inquiry",
]


class EmailClassifierInput(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    email_text: str = Field(min_length=1, description="Raw inbound support email text")


class EmailClassifierOutput(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    category: Category
    summary: str = Field(
        min_length=8,
        description="Short factual summary of the customer issue",
    )


class FewShotExample(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    input: str
    output: EmailClassifierOutput


class PromptConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    version_id: str
    created_at: datetime
    feature_name: str
    model: str
    temperature: float = 0.0
    system_prompt: str
    categories: list[str]
    few_shot_examples: list[FewShotExample] = []
    output_contract: dict = Field(default_factory=dict)


Difficulty = Literal["easy", "medium", "hard", "adversarial"]

EvalStatus = Literal["pass", "warn", "critical"]


class ProducerUsage(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    input_tokens: int
    output_tokens: int
    total_tokens: int


class GoldenCase(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str
    email_text: str = Field(min_length=1)
    expected_output: EmailClassifierOutput
    expected_difficulty: Difficulty
    tags: list[str] = []
    notes: str = ""


class ThresholdConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    warn_delta: float = 0.03
    critical_delta: float = 0.08
    min_faithfulness: float = 0.85
    max_regression_count: int = 5


class EvalCaseResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    case_id: str
    category: str
    expected_category: str
    predicted_category: str
    exact_category_match: bool
    summary_expected: str
    summary_actual: str
    summary_faithfulness: float
    latency_ms: float
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None
    passed: bool
    difficulty: Difficulty


class EvalRunSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    run_id: str
    created_at: datetime
    prompt_version: str
    model_name: str
    total_cases: int
    passed_cases: int
    pass_rate: float
    avg_faithfulness: float
    avg_latency_ms: float
    total_tokens: int
    status: EvalStatus


class RunDiff(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pass_rate_delta: float
    per_category_delta: dict[str, float]
    regressions: list[str]
    improvements: list[str]
    faithfulness_delta: float
    latency_delta: float
    token_delta: int

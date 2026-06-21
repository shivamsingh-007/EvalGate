from __future__ import annotations

from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.contracts import (
    Category,
    EmailClassifierInput,
    EmailClassifierOutput,
    FewShotExample,
    PromptConfig,
)
from app.prompt_loader import load_prompt_config


class TestEmailClassifierInput:
    def test_valid_input(self):
        obj = EmailClassifierInput(email_text="I need help with my bill")
        assert obj.email_text == "I need help with my bill"

    def test_empty_rejected(self):
        with pytest.raises(ValidationError):
            EmailClassifierInput(email_text="")

    def test_extra_fields_forbidden(self):
        with pytest.raises(ValidationError):
            EmailClassifierInput(email_text="help", extra_field="x")  # type: ignore

    def test_immutable(self):
        obj = EmailClassifierInput(email_text="help")
        with pytest.raises(ValidationError):
            obj.email_text = "changed"  # type: ignore


class TestEmailClassifierOutput:
    @pytest.mark.parametrize("cat", Category.__args__)
    def test_valid_categories(self, cat):
        obj = EmailClassifierOutput(category=cat, summary="Customer needs billing help")
        assert obj.category == cat

    def test_invalid_category_rejected(self):
        with pytest.raises(ValidationError):
            EmailClassifierOutput(category="invalid_category", summary="Some summary here")  # type: ignore

    def test_short_summary_rejected(self):
        with pytest.raises(ValidationError):
            EmailClassifierOutput(category="billing", summary="Short")

    def test_empty_summary_rejected(self):
        with pytest.raises(ValidationError):
            EmailClassifierOutput(category="billing", summary="")

    def test_extra_fields_forbidden(self):
        with pytest.raises(ValidationError):
            EmailClassifierOutput(category="billing", summary="Valid summary here", extra="x")  # type: ignore

    def test_immutable(self):
        obj = EmailClassifierOutput(category="billing", summary="Valid summary text here")
        with pytest.raises(ValidationError):
            obj.category = "sales"  # type: ignore

    def test_json_schema_is_generated(self):
        schema = EmailClassifierOutput.model_json_schema()
        assert "properties" in schema
        assert "category" in schema["properties"]
        assert "summary" in schema["properties"]


class TestFewShotExample:
    def test_valid_example(self):
        obj = FewShotExample(
            input="I was charged twice",
            output=EmailClassifierOutput(
                category="billing",
                summary="Customer reports duplicate charge",
            ),
        )
        assert obj.input == "I was charged twice"
        assert obj.output.category == "billing"

    def test_extra_fields_forbidden(self):
        with pytest.raises(ValidationError):
            FewShotExample(
                input="test",
                output=EmailClassifierOutput(category="billing", summary="Valid summary here"),
                bad_field="x",  # type: ignore
            )

    def test_model_dump_json(self):
        obj = FewShotExample(
            input="test",
            output=EmailClassifierOutput(category="billing", summary="Valid summary here"),
        )
        dumped = obj.model_dump_json(indent=2)
        assert '"billing"' in dumped
        assert '"test"' in dumped


class TestPromptConfig:
    def test_valid_config(self):
        obj = PromptConfig(
            version_id="v1.0.0",
            created_at=datetime(2026, 6, 21, tzinfo=timezone.utc),
            feature_name="support_email_classifier",
            model="claude-sonnet-4-20250514",
            temperature=0.0,
            system_prompt="You are a triage assistant.",
            categories=["billing", "technical_issue"],
        )
        assert obj.version_id == "v1.0.0"
        assert obj.temperature == 0.0

    def test_extra_fields_forbidden(self):
        with pytest.raises(ValidationError):
            PromptConfig(
                version_id="v1.0.0",
                created_at=datetime(2026, 6, 21, tzinfo=timezone.utc),
                feature_name="test",
                model="claude-sonnet-4-20250514",
                system_prompt="test",
                categories=["billing"],
                unknown_field="x",  # type: ignore
            )

    def test_with_few_shot_examples(self):
        obj = PromptConfig(
            version_id="v1.0.0",
            created_at=datetime(2026, 6, 21, tzinfo=timezone.utc),
            feature_name="test",
            model="claude-sonnet-4-20250514",
            system_prompt="test",
            categories=["billing"],
            few_shot_examples=[
                FewShotExample(
                    input="I was charged twice",
                    output=EmailClassifierOutput(
                        category="billing",
                        summary="Customer reports duplicate charge",
                    ),
                ),
            ],
        )
        assert len(obj.few_shot_examples) == 1
        assert obj.few_shot_examples[0].output.category == "billing"


class TestPromptLoader:
    def test_loads_valid_yaml(self):
        config = load_prompt_config("prompts/support_email_classifier/v1.0.0.yaml")
        assert isinstance(config, PromptConfig)
        assert config.version_id == "v1.0.0"
        assert config.feature_name == "support_email_classifier"
        assert len(config.categories) == 7
        assert len(config.few_shot_examples) == 2

    def test_non_existent_file_raises(self):
        with pytest.raises(FileNotFoundError):
            load_prompt_config("prompts/support_email_classifier/nonexistent.yaml")

    def test_invalid_yaml_raises(self, tmp_path):
        bad_file = tmp_path / "bad.yaml"
        bad_file.write_text("not: valid: yaml: [", encoding="utf-8")
        with pytest.raises(Exception):
            load_prompt_config(str(bad_file))

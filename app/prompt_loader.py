from __future__ import annotations

from pathlib import Path

import yaml

from app.contracts import PromptConfig


def load_prompt_config(path: str | Path) -> PromptConfig:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"Prompt file {path} must contain a YAML mapping, got {type(raw).__name__}")
    return PromptConfig.model_validate(raw)

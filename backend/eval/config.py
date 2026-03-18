"""Configuration for the eval framework."""

from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class EvalConfig(BaseSettings):
    mode: Literal["live", "mock"] = "live"
    judge_model: str = "bedrock/us.anthropic.claude-sonnet-4-20250514-v1:0"
    concurrency: int = 3
    judge_timeout: float = 30.0
    pipeline_timeout: float = 45.0
    retry_count: int = 2
    output_dir: str = "eval/results"
    min_detection_rate: float = 0.80
    categories: list[str] | None = None
    languages: list[str] | None = None

    model_config = SettingsConfigDict(env_prefix="EVAL_")


eval_config = EvalConfig()

import os
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppConfig(BaseSettings):
    aws_bearer_token_bedrock: str = ""
    aws_region_name: str = "us-east-1"
    model_id: str = "bedrock/us.anthropic.claude-haiku-4-5-20251001-v1:0"
    max_tokens: int = Field(default=2048, ge=256, le=16384)
    max_code_length: int = Field(default=50_000, ge=100)
    cors_origins: list[str] = ["http://localhost:5173"]
    rate_limit: str = "10/minute"
    tool_timeout_seconds: int = Field(default=10, ge=1, le=60)
    agent_timeout_seconds: int = Field(default=15, ge=1, le=120)
    pipeline_timeout_seconds: int = Field(default=30, ge=1, le=300)

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


config = AppConfig()

# Export to environment so litellm/boto3 can pick them up
if config.aws_bearer_token_bedrock:
    os.environ["AWS_BEARER_TOKEN_BEDROCK"] = config.aws_bearer_token_bedrock
if config.aws_region_name:
    os.environ["AWS_REGION_NAME"] = config.aws_region_name

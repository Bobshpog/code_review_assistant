from pydantic import SecretStr, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

class AppConfig(BaseSettings):
    bedrock_api_key: SecretStr = SecretStr("not-set")
    model_id: str = "anthropic.claude-haiku-4-5-20251001-v1:0"
    max_tokens: int = Field(default=2048, ge=256, le=16384)
    max_code_length: int = Field(default=50_000, ge=100)
    rate_limit: str = "10/minute"
    biome_binary_path: str = "./bin/biome"
    tool_timeout_seconds: int = Field(default=10, ge=1, le=60)
    agent_timeout_seconds: int = Field(default=15, ge=1, le=120)
    pipeline_timeout_seconds: int = Field(default=30, ge=1, le=300)

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

config = AppConfig()

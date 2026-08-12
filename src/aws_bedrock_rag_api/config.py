from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    aws_region: str = "us-east-1"
    bedrock_knowledge_base_id: str = Field(min_length=1)
    bedrock_data_source_id: str = Field(min_length=1)
    bedrock_model_arn: str = Field(min_length=1)
    bedrock_guardrail_id: str | None = None
    bedrock_guardrail_version: str = "DRAFT"
    api_key: str = Field(min_length=16)
    log_level: str = "INFO"
    retrieval_results: int = Field(default=5, ge=1, le=20)


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]

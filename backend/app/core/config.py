"""Centralized configuration using Pydantic Settings."""
from pydantic_settings import BaseSettings
from pydantic import Field, field_validator

from typing import Optional
import os


class DatabaseSettings(BaseSettings):
    url: str = Field(default="postgresql+asyncpg://postgres:yene%401221@127.0.0.1:5432/dataplatform")
    pool_size: int = 10
    max_overflow: int = 20

    class Config:
        env_prefix = "DATABASE_"


class RedisSettings(BaseSettings):
    url: str = Field(default="redis://localhost:6379/0")

    class Config:
        env_prefix = "REDIS_"


class LLMSettings(BaseSettings):
    provider: str = Field(default="anthropic")  # anthropic | openai | gemini
    anthropic_api_key: Optional[str] = Field(default=None)
    openai_api_key: Optional[str] = Field(default=None)
    gemini_api_key: Optional[str] = Field(default=None)
    default_model: str = Field(default="claude-sonnet-4-6")
    max_tokens: int = Field(default=4096)
    temperature: float = Field(default=0.1)

    class Config:
        env_prefix = "LLM_"


class SecuritySettings(BaseSettings):
    secret_key: str = Field(default="IgwVQ50ZC4BNU098vGnNWLjtHto490lFkRwNrxCjh38")
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 30

    class Config:
        env_prefix = "SECURITY_"




BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
class StorageSettings(BaseSettings):
    path: str = Field(default="uploads")
    max_upload_size_mb: int = Field(default=500)

    @field_validator("path")
    @classmethod
    def resolve_path(cls, v):
        # If already absolute, use as-is
        if os.path.isabs(v):
            return v
        # Otherwise resolve relative to backend folder
        return os.path.join(BACKEND_DIR, v)

    model_config = {"env_prefix": "STORAGE_", "extra": "ignore"}


class AgentSettings(BaseSettings):
    max_iterations: int = Field(default=15)
    max_tool_calls: int = Field(default=30)
    max_execution_time_seconds: int = Field(default=300)
    max_context_rows: int = Field(default=100)

    class Config:
        env_prefix = "AGENT_"


class LimitsSettings(BaseSettings):
    max_query_rows: int = Field(default=10000)
    max_dataset_size_mb: int = Field(default=200)

    class Config:
        env_prefix = "LIMITS_"


class Settings(BaseSettings):
    app_name: str = "Agentic Data Platform"
    app_version: str = "1.0.0"
    debug: bool = Field(default=False)
    api_prefix: str = "/api/v1"
    cors_origins: list[str] = Field(default=["http://localhost:5173", "http://localhost:3000"])

    # Sub-settings
    database: DatabaseSettings = DatabaseSettings()
    redis: RedisSettings = RedisSettings()
    llm: LLMSettings = LLMSettings()
    security: SecuritySettings = SecuritySettings()
    storage: StorageSettings = StorageSettings()
    agent: AgentSettings = AgentSettings()
    limits: LimitsSettings = LimitsSettings()

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


settings = Settings()

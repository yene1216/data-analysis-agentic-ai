"""Centralized configuration using Pydantic Settings."""
from typing import Optional
import os
from pydantic_settings import BaseSettings
from pydantic import Field, field_validator


class DatabaseSettings(BaseSettings):
    url: str = Field(
        default="postgresql+asyncpg://postgres:yene%401221@127.0.0.1:5432/dataplatform",
        validation_alias="DATABASE_URL"  # Forces Pydantic to read Render's DATABASE_URL env var directly
    )
    pool_size: int = 10
    max_overflow: int = 20

    @field_validator("url", mode="before")
    @classmethod
    def assemble_db_connection(cls, v: Optional[str]) -> str:
        if not v:
            return "postgresql+asyncpg://postgres:yene%401221@127.0.0.1:5432/dataplatform"
        
        # Force asyncpg driver for all PostgreSQL scheme variations
        if v.startswith("postgres://"):
            return v.replace("postgres://", "postgresql+asyncpg://", 1)
        if v.startswith("postgresql://") and not v.startswith("postgresql+asyncpg://"):
            return v.replace("postgresql://", "postgresql+asyncpg://", 1)
        
        return v

    model_config = {"extra": "ignore"}

class RedisSettings(BaseSettings):
    url: str = Field(default="redis://localhost:6379/0")

    model_config = {"env_prefix": "REDIS_", "extra": "ignore"}


class LLMSettings(BaseSettings):
    provider: str = Field(default="anthropic")  # anthropic | openai | gemini
    anthropic_api_key: Optional[str] = Field(default=None)
    openai_api_key: Optional[str] = Field(default=None)
    gemini_api_key: Optional[str] = Field(default=None)
    default_model: str = Field(default="claude-sonnet-4-6")
    max_tokens: int = Field(default=4096)
    temperature: float = Field(default=0.1)

    model_config = {"env_prefix": "LLM_", "extra": "ignore"}


class SecuritySettings(BaseSettings):
    secret_key: str = Field(default="IgwVQ50ZC4BNU098vGnNWLjtHto490lFkRwNrxCjh38")
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 30

    model_config = {"env_prefix": "SECURITY_", "extra": "ignore"}


BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class StorageSettings(BaseSettings):
    path: str = Field(default="uploads")
    max_upload_size_mb: int = Field(default=500)

    @field_validator("path")
    @classmethod
    def resolve_path(cls, v):
        if os.path.isabs(v):
            return v
        return os.path.join(BACKEND_DIR, v)

    model_config = {"env_prefix": "STORAGE_", "extra": "ignore"}


class AgentSettings(BaseSettings):
    max_iterations: int = Field(default=15)
    max_tool_calls: int = Field(default=30)
    max_execution_time_seconds: int = Field(default=300)
    max_context_rows: int = Field(default=100)

    model_config = {"env_prefix": "AGENT_", "extra": "ignore"}


class LimitsSettings(BaseSettings):
    max_query_rows: int = Field(default=10000)
    max_dataset_size_mb: int = Field(default=200)

    model_config = {"env_prefix": "LIMITS_", "extra": "ignore"}


class Settings(BaseSettings):
    app_name: str = "Agentic Data Platform"
    app_version: str = "1.0.0"
    debug: bool = Field(default=False)
    api_prefix: str = "/api/v1"
    cors_origins: list[str] = Field(default=[
    "http://localhost:5173",
    "http://localhost:3000",
    "https://data-analysis-agentic-ai-1.onrender.com",  # your frontend
    ])

    # Sub-settings
    database: DatabaseSettings = DatabaseSettings()
    redis: RedisSettings = RedisSettings()
    llm: LLMSettings = LLMSettings()
    security: SecuritySettings = SecuritySettings()
    storage: StorageSettings = StorageSettings()
    agent: AgentSettings = AgentSettings()
    limits: LimitsSettings = LimitsSettings()

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore"
    }


settings = Settings()
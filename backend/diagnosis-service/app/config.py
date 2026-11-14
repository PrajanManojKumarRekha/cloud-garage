"""Validated service settings loaded from environment variables."""

from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Read DIAGNOSIS_ settings, using local development defaults."""

    model_config = SettingsConfigDict(
        env_prefix="DIAGNOSIS_",
        str_strip_whitespace=True,
    )

    environment: Literal["dev-local", "dev", "prod"] = "dev-local"
    app_name: str = Field(default="Garage Diagnosis Service", min_length=1)
    llm_provider: Literal["fallback"] = "fallback"
    gemini_api_key: str = Field(min_length=1, description="Google Gemini API key (required)")
    openai_api_key: str = Field(min_length=1, description="OpenAI API key (required)")
    gemini_model: str = Field(default="gemini-3.8-flash", description="Google Gemini model ID")
    openai_model: str = Field(default="gpt-6.1-sol", description="OpenAI model ID")
    llm_timeout_per_provider: int = Field(default=60, ge=1, description="Timeout in seconds per provider attempt")
    llm_timeout_overall: int = Field(default=120, ge=1, description="Overall timeout in seconds for fallback sequence")

    @field_validator("gemini_api_key", "openai_api_key")
    @classmethod
    def validate_api_keys(cls, v: str, info) -> str:
        if not v or not v.strip():
            field_name = info.field_name
            raise ValueError(f"{field_name} must be set and non-empty. LLM service requires real provider credentials.")
        return v

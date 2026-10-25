"""Validated service settings loaded from environment variables."""

from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Read DIAGNOSIS_ settings, using local development defaults."""

    model_config = SettingsConfigDict(
        env_prefix="DIAGNOSIS_",
        str_strip_whitespace=True,
    )

    environment: Literal["dev-local", "dev", "prod"] = "dev-local"
    app_name: str = Field(default="Garage Diagnosis Service", min_length=1)
    llm_provider: Literal["mock", "openai"] = "mock"
    llm_mock_response: str = "simulated response"

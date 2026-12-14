"""Validated service settings loaded from environment variables."""

from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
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
    service_bus_connection_string: SecretStr | None = Field(default=None, repr=False)
    service_bus_namespace: str | None = None
    service_bus_queue_name: str = Field(default="diagnosis-jobs", min_length=1)
    service_bus_concurrency: int = Field(default=1, ge=1, le=64)
    service_bus_lock_renewal_seconds: int = Field(default=3600, ge=30, le=86400)

    @field_validator("service_bus_connection_string")
    @classmethod
    def validate_service_bus_connection_string(
        cls, value: SecretStr | None
    ) -> SecretStr | None:
        if value is not None and not value.get_secret_value().strip():
            raise ValueError("Service Bus connection strings must not be empty.")
        return (
            SecretStr(value.get_secret_value().strip()) if value is not None else None
        )

    @field_validator("service_bus_namespace")
    @classmethod
    def validate_service_bus_namespace(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("Service Bus namespaces must not be empty.")
        return value.strip() if value is not None else None

    @field_validator("gemini_api_key", "openai_api_key")
    @classmethod
    def validate_api_keys(cls, v: str, info) -> str:
        if not v or not v.strip():
            field_name = info.field_name
            raise ValueError(f"{field_name} must be set and non-empty. LLM service requires real provider credentials.")
        return v

    @model_validator(mode="after")
    def validate_service_bus_authentication(self) -> "Settings":
        if self.service_bus_connection_string and self.service_bus_namespace:
            raise ValueError(
                "Configure either a Service Bus connection string or namespace, not both."
            )
        if self.service_bus_connection_string and self.environment != "dev-local":
            raise ValueError(
                "Service Bus connection strings are only allowed in dev-local."
            )
        return self

    @property
    def service_bus_enabled(self) -> bool:
        return bool(self.service_bus_connection_string or self.service_bus_namespace)

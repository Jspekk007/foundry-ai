"""Typed configuration with explicit local and production safeguards."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import AnyHttpUrl, Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

API_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables and an optional .env."""

    model_config = SettingsConfigDict(
        env_file=API_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_env: Literal["local", "test", "production"] = "production"
    app_name: str = "Foundry AI API"
    app_version: str = "0.1.0"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    trusted_hosts: list[str] = Field(default_factory=lambda: ["localhost", "127.0.0.1"])
    cors_origins: list[str] = Field(default_factory=list)

    database_url: SecretStr
    knowledge_storage_path: Path = API_ROOT / "var" / "knowledge"

    generation_enabled: bool = False
    generation_provider: Literal["ollama", "nvidia"] = "ollama"
    generation_api_key: SecretStr | None = None
    ollama_base_url: AnyHttpUrl | None = None
    ollama_model: str | None = Field(default=None, min_length=1)
    ollama_timeout_seconds: int = Field(default=120, ge=1, le=600)
    nvidia_api_key: SecretStr | None = Field(default=None, min_length=1)
    nvidia_base_url: AnyHttpUrl = AnyHttpUrl("https://integrate.api.nvidia.com/v1")
    nvidia_fast_model: str = Field(
        default="nvidia/nemotron-3.5-lightning-30b-a3b",
        min_length=1,
    )
    nvidia_model: str | None = Field(default=None, min_length=1)
    nvidia_timeout_seconds: int = Field(default=120, ge=1, le=600)

    @field_validator("trusted_hosts", "cors_origins")
    @classmethod
    def reject_wildcards(cls, values: list[str]) -> list[str]:
        if "*" in values:
            raise ValueError("Wildcard hosts and origins are not allowed.")
        return values

    @model_validator(mode="after")
    def validate_runtime_boundaries(self) -> "Settings":
        if self.generation_enabled:
            if self.generation_provider == "ollama" and (
                self.ollama_base_url is None or self.ollama_model is None
            ):
                raise ValueError(
                    "OLLAMA_BASE_URL and OLLAMA_MODEL are required when "
                    "GENERATION_PROVIDER=ollama and GENERATION_ENABLED=true."
                )
            if self.generation_provider == "nvidia" and (
                self.nvidia_api_key is None or self.nvidia_model is None
            ):
                raise ValueError(
                    "NVIDIA_API_KEY and NVIDIA_MODEL are required when "
                    "GENERATION_PROVIDER=nvidia and GENERATION_ENABLED=true."
                )
        if (
            self.app_env == "production"
            and self.generation_enabled
            and self.generation_api_key is None
        ):
            raise ValueError(
                "GENERATION_API_KEY is required when generation is enabled "
                "in production."
            )
        return self

    @property
    def is_local(self) -> bool:
        return self.app_env == "local"


@lru_cache
def get_settings() -> Settings:
    """Return one immutable settings instance per process."""
    return Settings.model_validate({})

"""HTTP boundary for local, non-streaming text generation."""

from hmac import compare_digest
from typing import Literal, cast

from fastapi import APIRouter, Header, Request, status
from pydantic import BaseModel, Field, model_validator

from foundry_ai.core.config import Settings
from foundry_ai.features.generation.contracts import (
    GeneratedText,
    GenerateTextCommand,
    GenerationOptions,
    PromptMessage,
)
from foundry_ai.features.generation.errors import (
    GenerationAuthenticationError,
    GenerationUnavailableError,
)
from foundry_ai.features.generation.service import GenerateText

router = APIRouter(prefix="/api/v1/generations", tags=["generation"])


class GenerationModelOption(BaseModel):
    id: str
    label: str
    speed: Literal["fast", "deep", "standard"]


class GenerationModelsResponse(BaseModel):
    items: list[GenerationModelOption]
    default_model_id: str


class MessageBody(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str = Field(min_length=1, max_length=16_000)


class GenerateTextBody(BaseModel):
    messages: list[MessageBody] = Field(min_length=1, max_length=32)
    temperature: float | None = Field(default=None, ge=0.0, le=2.0)
    max_output_tokens: int | None = Field(default=None, gt=0, le=8192)

    @model_validator(mode="after")
    def require_user_message(self) -> "GenerateTextBody":
        if not any(message.role == "user" for message in self.messages):
            raise ValueError("At least one user message is required.")
        return self

    def to_command(self) -> GenerateTextCommand:
        return GenerateTextCommand(
            messages=tuple(
                PromptMessage(role=message.role, content=message.content)
                for message in self.messages
            ),
            options=GenerationOptions(
                temperature=self.temperature,
                max_output_tokens=self.max_output_tokens,
            ),
        )


class TokenUsageBody(BaseModel):
    input_tokens: int
    output_tokens: int
    total_tokens: int


class GenerationResponse(BaseModel):
    text: str
    model_id: str
    usage: TokenUsageBody | None = None
    grounding_status: Literal["not_grounded"] = "not_grounded"
    grounding_notice: str = (
        "No source documents were provided. Treat this as unverified model output, "
        "not as a compliance answer."
    )

    @classmethod
    def from_result(cls, result: GeneratedText) -> "GenerationResponse":
        usage = (
            TokenUsageBody(
                input_tokens=result.usage.input_tokens,
                output_tokens=result.usage.output_tokens,
                total_tokens=result.usage.total_tokens,
            )
            if result.usage is not None
            else None
        )
        return cls(text=result.text, model_id=result.model_id, usage=usage)


@router.get("/models", response_model=GenerationModelsResponse)
async def list_generation_models(request: Request) -> GenerationModelsResponse:
    """List only models configured for this application instance."""
    settings: Settings = request.app.state.settings
    services: dict[str, GenerateText] = request.app.state.generation_services
    if not services:
        raise GenerationUnavailableError

    if settings.generation_provider == "nvidia":
        fast_model_id = settings.nvidia_fast_model
        model_ids = sorted(services, key=lambda model_id: model_id != fast_model_id)
        items = [
            GenerationModelOption(
                id=model_id,
                label=f"{'Fast' if model_id == fast_model_id else 'Deep'} — {model_id}",
                speed="fast" if model_id == fast_model_id else "deep",
            )
            for model_id in model_ids
        ]
        preferred_model_id = (
            fast_model_id if fast_model_id in services else next(iter(services))
        )
    else:
        items = [
            GenerationModelOption(
                id=model_id,
                label=f"Configured — {model_id}",
                speed="standard",
            )
            for model_id in services
        ]
        preferred_model_id = next(iter(services))

    return GenerationModelsResponse(
        items=items,
        default_model_id=preferred_model_id,
    )


@router.post("", response_model=GenerationResponse, status_code=status.HTTP_200_OK)
async def generate_text(
    body: GenerateTextBody,
    request: Request,
    x_api_key: str | None = Header(default=None),
) -> GenerationResponse:
    """Generate local model text without retrieval or external side effects."""

    settings: Settings = request.app.state.settings
    expected_key = settings.generation_api_key
    if expected_key is not None and not compare_digest(
        x_api_key or "", expected_key.get_secret_value()
    ):
        raise GenerationAuthenticationError

    service = getattr(request.app.state, "generation_service", None)
    if service is None:
        raise GenerationUnavailableError

    result = await cast(GenerateText, service).execute(body.to_command())
    return GenerationResponse.from_result(result)

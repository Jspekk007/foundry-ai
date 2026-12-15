"""FastAPI application factory and ASGI entry point."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from prometheus_fastapi_instrumentator import Instrumentator
from sqlalchemy import text
from starlette.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware

from foundry_ai.core.config import Settings, get_settings
from foundry_ai.core.database.engine import create_db_session_factory
from foundry_ai.core.logging import configure_logging
from foundry_ai.features.conversation import conversation_router
from foundry_ai.features.generation.nvidia import NvidiaLanguageModel
from foundry_ai.features.generation.ollama import OllamaLanguageModel
from foundry_ai.features.generation.ports import LanguageModel
from foundry_ai.features.generation.router import router as generation_router
from foundry_ai.features.generation.service import GenerateText
from foundry_ai.features.knowledge.controller import router as knowledge_router
from foundry_ai.http.errors import register_exception_handlers
from foundry_ai.http.middleware import RequestContextMiddleware
from foundry_ai.http.router import router as http_router


def create_app(
    settings: Settings | None = None,
    language_model: LanguageModel | None = None,
) -> FastAPI:
    """Build the API with explicit settings and optional test model injection."""

    app_settings = settings or get_settings()
    configure_logging(app_settings.log_level)

    generation_service: GenerateText | None = None
    generation_services: dict[str, GenerateText] = {}
    if app_settings.generation_enabled:
        if language_model is not None:
            generation_service = GenerateText(language_model)
            generation_services[language_model.model_id] = generation_service
        elif app_settings.generation_provider == "nvidia":
            nvidia_api_key = app_settings.nvidia_api_key
            nvidia_model = app_settings.nvidia_model
            if nvidia_api_key is None or nvidia_model is None:
                raise ValueError("NVIDIA model configuration was not validated.")
            default_model = NvidiaLanguageModel(
                api_key=nvidia_api_key,
                base_url=str(app_settings.nvidia_base_url),
                model_id=nvidia_model,
                timeout_seconds=app_settings.nvidia_timeout_seconds,
            )
            generation_service = GenerateText(default_model)
            generation_services[default_model.model_id] = generation_service
            fast_model_id = app_settings.nvidia_fast_model
            if fast_model_id != default_model.model_id:
                fast_model = NvidiaLanguageModel(
                    api_key=nvidia_api_key,
                    base_url=str(app_settings.nvidia_base_url),
                    model_id=fast_model_id,
                    timeout_seconds=app_settings.nvidia_timeout_seconds,
                )
                generation_services[fast_model_id] = GenerateText(fast_model)
        else:
            ollama_base_url = app_settings.ollama_base_url
            ollama_model = app_settings.ollama_model
            if ollama_base_url is None or ollama_model is None:
                raise ValueError("Ollama model configuration was not validated.")
            default_model = OllamaLanguageModel(
                base_url=str(ollama_base_url),
                model_id=ollama_model,
                timeout_seconds=app_settings.ollama_timeout_seconds,
            )
            generation_service = GenerateText(default_model)
            generation_services[default_model.model_id] = generation_service

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncGenerator[None]:
        engine, session_factory = create_db_session_factory(
            app_settings.database_url.get_secret_value()
        )

        application.state.db_engine = engine
        application.state.db_session_factory = session_factory

        try:
            async with engine.connect() as connection:
                await connection.execute(text("SELECT 1"))

            application.state.is_ready = True
            yield
        finally:
            application.state.is_ready = False
            await engine.dispose()

    app = FastAPI(
        title=app_settings.app_name,
        version=app_settings.app_version,
        description="Foundry AI application API",
        openapi_url="/openapi.json" if app_settings.is_local else None,
        docs_url="/docs" if app_settings.is_local else None,
        redoc_url=None,
        lifespan=lifespan,
    )
    app.state.settings = app_settings
    app.state.is_ready = False
    app.state.generation_service = generation_service
    app.state.generation_services = generation_services

    app.include_router(http_router)
    app.include_router(conversation_router)
    app.include_router(knowledge_router)
    if app_settings.generation_enabled:
        app.include_router(generation_router)
    register_exception_handlers(app)

    app.add_middleware(TrustedHostMiddleware, allowed_hosts=app_settings.trusted_hosts)
    if app_settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=app_settings.cors_origins,
            allow_credentials=False,
            allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            allow_headers=[
                "Content-Type",
                "Authorization",
                "X-API-Key",
                "X-Request-ID",
            ],
            expose_headers=["X-Request-ID"],
        )
    app.add_middleware(RequestContextMiddleware)

    if app_settings.is_local:
        Instrumentator(
            should_group_status_codes=True,
            should_ignore_untemplated=True,
            excluded_handlers=["/actuator/prometheus"],
        ).instrument(app).expose(
            app,
            endpoint="/actuator/prometheus",
            include_in_schema=False,
        )

    return app


app = create_app()

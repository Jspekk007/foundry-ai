"""Liveness, readiness, and service identity endpoints."""

from typing import Literal

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel

from foundry_ai.core.config import Settings

router = APIRouter(tags=["operations"])


class HealthResponse(BaseModel):
    status: Literal["ok", "ready", "not_ready"]


class ServiceInfoResponse(BaseModel):
    name: str
    version: str


@router.get("/health", response_model=HealthResponse, include_in_schema=False)
@router.get("/health/live", response_model=HealthResponse, include_in_schema=False)
async def liveness() -> HealthResponse:
    """Confirm that the process can answer requests."""

    return HealthResponse(status="ok")


@router.get("/health/ready", response_model=HealthResponse, include_in_schema=False)
async def readiness(request: Request, response: Response) -> HealthResponse:
    """Report startup completion without disclosing dependency state."""

    if not getattr(request.app.state, "is_ready", False):
        response.status_code = 503
        return HealthResponse(status="not_ready")
    return HealthResponse(status="ready")


@router.get("/info", response_model=ServiceInfoResponse, include_in_schema=False)
async def service_info(request: Request) -> ServiceInfoResponse:
    """Return public, non-sensitive service identity information."""

    settings: Settings = request.app.state.settings
    return ServiceInfoResponse(name=settings.app_name, version=settings.app_version)

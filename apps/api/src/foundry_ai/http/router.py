"""Top-level routing for cross-cutting HTTP endpoints."""

from fastapi import APIRouter

from foundry_ai.http.operations import router as operations_router

router = APIRouter()
router.include_router(operations_router)

"""Conversation feature package and route composition."""

from fastapi import APIRouter

from foundry_ai.features.conversation.controllers.chat_controller import (
    router as chat_router,
)
from foundry_ai.features.conversation.controllers.conversation_controller import (
    router as history_router,
)

conversation_router = APIRouter()
conversation_router.include_router(history_router)
conversation_router.include_router(chat_router)

__all__ = ["conversation_router"]

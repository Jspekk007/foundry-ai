from enum import StrEnum


class MessageRole(StrEnum):
    """Supported conversation message roles."""

    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"

from enum import StrEnum


class MessageStatus(StrEnum):
    """Supported conversation message statusses."""

    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"

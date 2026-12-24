from uuid import UUID


class ConversationNotFoundError(Exception):
    def __init__(self, conversation_id: UUID) -> None:
        self.conversation_id = conversation_id

        super().__init__(f"Conversation with ID '{conversation_id}' was not found.")


class MessageNotFoundError(Exception):
    def __init__(self, message_id: UUID) -> None:
        self.message_id = message_id

        super().__init__(f"Message with ID '{message_id}' was not found.")


class ExternalProcessingApprovalRequiredError(Exception):
    """Raised when remote generation needs approval to receive document excerpts."""

    def __init__(self) -> None:
        super().__init__(
            "Retrieved company document excerpts will be sent to the configured "
            "remote model. Approve this to continue."
        )

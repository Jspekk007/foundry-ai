import type { ChatMessage as ChatMessageType } from "../types/chat";
import styles from "./ChatMessage.module.scss";

interface ChatMessageProps {
  message: ChatMessageType;
}

export function ChatMessage({ message }: ChatMessageProps) {
  const isUser = message.role === "user";

  return (
    <article
      className={`${styles.message} ${
        isUser ? styles.userMessage : styles.assistantMessage
      }`}
    >
      <span className="role">{isUser ? "You" : "Foundry AI"}</span>

      <p className="content">{message.content}</p>

      {message.metadata && (
        <div className="metadata">
          <span>{message.metadata.model_id}</span>

          {message.metadata.usage && (
            <span>{message.metadata.usage.total_tokens} tokens</span>
          )}
        </div>
      )}
    </article>
  );
}

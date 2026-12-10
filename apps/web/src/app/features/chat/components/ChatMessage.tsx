import { Avatar } from "@/app/shared/components/avatar/Avatar";
import type { ChatMessage as ChatMessageType } from "../types/chat";
import ReactMarkdown from "react-markdown";
import styles from "./ChatMessage.module.scss";
import remarkGfm from "remark-gfm";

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
      <div
        className={`${styles.header} ${isUser ? styles.userHeader : styles.assistantHeader}`}
      >
        <Avatar role={message.role} />
        <span className={styles.role}>{isUser ? "You" : "Foundry AI"}</span>
      </div>

      <ReactMarkdown remarkPlugins={[remarkGfm]}>
        {message.content}
      </ReactMarkdown>

      {message.metadata && (
        <div className={styles.metadata}>
          {message.metadata.usage && (
            <span>{message.metadata.usage.total_tokens} tokens</span>
          )}
          <span className={styles.timestamp}>{message.creted_at}</span>
        </div>
      )}
    </article>
  );
}

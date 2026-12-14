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
        {message.metadata?.sources && message.metadata.sources.length > 0 && (
          <span className={styles.groundedBadge}>
            <span className={styles.groundedDot} />
            Grounded · {message.metadata.sources.length}{" "}
            {message.metadata.sources.length === 1 ? "source" : "sources"} ·{" "}
            {Math.round(
              (message.metadata.sources.reduce(
                (sum, source) => sum + source.similarity,
                0,
              ) /
                message.metadata.sources.length) *
                100,
            )}
            % avg. similarity
          </span>
        )}
        {message.created_at && (
          <time className={styles.messageTime}>{message.created_at}</time>
        )}
      </div>

      <div className={styles.content}>
        <ReactMarkdown remarkPlugins={[remarkGfm]}>
          {message.content}
        </ReactMarkdown>
      </div>

      {message.metadata?.sources && message.metadata.sources.length > 0 && (
        <ul className={styles.sources} aria-label="Answer sources">
          {message.metadata.sources.map((source, index) => (
            <li
              className={styles.source}
              key={`${source.document}-${source.page ?? "source"}-${index}`}
            >
              <span className={styles.sourceName}>{source.document}</span>
              {source.page !== undefined && (
                <span className={styles.sourcePage}>p. {source.page}</span>
              )}
              <span className={styles.similarity}>
                {Math.round(source.similarity * 100)}%
              </span>
            </li>
          ))}
        </ul>
      )}

      {message.metadata && (
        <div className={styles.metadata}>
          {message.metadata.usage && (
            <span>{message.metadata.usage.total_tokens} tokens</span>
          )}
        </div>
      )}
    </article>
  );
}

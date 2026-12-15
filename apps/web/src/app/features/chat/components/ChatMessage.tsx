import { Avatar } from "@/app/shared/components/avatar/Avatar";
import type { ChatMessage as ChatMessageType } from "../types/chat";
import ReactMarkdown from "react-markdown";
import styles from "./ChatMessage.module.scss";
import remarkGfm from "remark-gfm";

interface ChatMessageProps {
  message: ChatMessageType;
  onFeedback?: (messageId: string, useful: boolean) => void;
  feedbackLoading?: boolean;
  streaming?: boolean;
}

export function ChatMessage({
  message,
  onFeedback,
  feedbackLoading = false,
  streaming = false,
}: ChatMessageProps) {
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
            {message.metadata.sources.length === 1 ? "source" : "sources"}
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
        <>
          <ul className={styles.sources} aria-label="Answer sources">
            {message.metadata.sources.map((source) => (
              <li key={source.document_id}>
                <details className={styles.source}>
                  <summary className={styles.sourceSummary}>
                    <span className={styles.sourceName}>{source.document}</span>
                    <span
                      className={styles.similarity}
                      title="Semantic relevance to the question; not a measure of source credibility."
                    >
                      Relevance {Math.round(source.similarity * 100)}%
                    </span>
                  </summary>
                  {source.excerpt && (
                    <blockquote className={styles.sourceExcerpt}>
                      {source.excerpt}
                    </blockquote>
                  )}
                </details>
              </li>
            ))}
          </ul>
          <p className={styles.sourceNote}>
            Relevance shows how closely a passage matches your question; it is
            not a credibility score.
          </p>
        </>
      )}

      {!isUser && onFeedback && !streaming && (
        <div
          className={styles.feedback}
          role="group"
          aria-label="Answer feedback"
        >
          <span>
            {message.metadata?.feedback
              ? "Thanks for your feedback."
              : "Was this helpful?"}
          </span>
          <button
            type="button"
            aria-pressed={message.metadata?.feedback?.useful === true}
            disabled={feedbackLoading}
            onClick={() => onFeedback(message.id, true)}
          >
            Helpful
          </button>
          <button
            type="button"
            aria-pressed={message.metadata?.feedback?.useful === false}
            disabled={feedbackLoading}
            onClick={() => onFeedback(message.id, false)}
          >
            Not helpful
          </button>
        </div>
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

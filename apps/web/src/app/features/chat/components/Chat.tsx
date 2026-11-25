"use client";

import { useState } from "react";

import { sendMessage } from "../services/chat.service";
import {
  MessageRole,
  type ChatMessage as ChatMessageType,
} from "../types/chat";

import { ChatInput } from "./ChatInput";
import { ChatMessage } from "./ChatMessage";
import styles from "./Chat.module.scss";

export function Chat() {
  const [messages, setMessages] = useState<ChatMessageType[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit() {
    const message = input.trim();

    if (!message || loading) return;

    const userMessage: ChatMessageType = {
      id: crypto.randomUUID(),
      role: MessageRole.USER,
      content: message,
      creted_at: new Date().toLocaleTimeString("nl-NL", {
        hour: "2-digit",
        minute: "2-digit",
      }),
    };

    setMessages((current) => [...current, userMessage]);
    setInput("");
    setError(null);
    setLoading(true);

    try {
      const response = await sendMessage({ message });

      const assistantMessage: ChatMessageType = {
        id: crypto.randomUUID(),
        role: MessageRole.ASSISTANT,
        content: response.text,
        creted_at: new Date().toLocaleTimeString("nl-NL", {
          hour: "2-digit",
          minute: "2-digit",
        }),
        metadata: {
          model_id: response.model_id,
          usage: response.usage,
        },
      };

      setMessages((current) => [...current, assistantMessage]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className={styles.container}>
      <header className={styles.header}>
        <div>
          <p className={styles.eyebrow}>FOUNDRY AI</p>
          <h1>Knowledge Assistant</h1>
          <p>Ask questions and explore your knowledge base.</p>
        </div>

        <span className={styles.modelBadge}>Qwen3 8B</span>
      </header>

      <section className={styles.messages}>
        {messages.length === 0 && (
          <div className={styles.emptyState}>
            <h2>What would you like to know?</h2>
            <p>Ask a question to start a conversation with Foundry AI.</p>
          </div>
        )}

        {messages.map((message) => (
          <ChatMessage key={message.id} message={message} />
        ))}

        {loading && (
          <div className={styles.loading}>Foundry AI is thinking...</div>
        )}

        {error && <div className={styles.error}>{error}</div>}
      </section>

      <ChatInput
        value={input}
        loading={loading}
        onChange={setInput}
        onSubmit={handleSubmit}
      />

      <footer className={styles.footer}>
        AI-generated responses may be inaccurate. Verify important information.
      </footer>
    </main>
  );
}

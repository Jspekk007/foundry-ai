"use client";

import { useState, useEffect, useCallback, useRef } from "react";

import {
  createConversation,
  listConversations,
  getConversation,
  sendMessage,
  deleteConversation,
} from "../services/chat.service";
import {
  ConversationSummary,
  MessageRole,
  type ChatMessage as ChatMessageType,
  type ChatResponse,
  type ChatUsage,
} from "../types/chat";

import { ChatInput } from "./ChatInput";
import { ChatMessage } from "./ChatMessage";
import { ChatSidebar } from "./ChatSidebar";
import styles from "./Chat.module.scss";

export function Chat() {
  const [messages, setMessages] = useState<ChatMessageType[]>([]);
  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [activeConversationId, setActiveConversationId] = useState<string | null>(null);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const loadedRef = useRef(false);

  const selectConversation = useCallback(async (conversationId: string) => {
    setLoading(true);
    setError(null);
    try {
      const response = await getConversation(conversationId);
      const chatMessages: ChatMessageType[] = response.messages.map((msg) => ({
        id: msg.id,
        role: msg.role,
        content: msg.content,
        created_at: new Date(msg.created_at).toLocaleTimeString("en-US", {
          hour: "2-digit",
          minute: "2-digit",
        }),
        metadata: msg.model_id
          ? {
              model_id: msg.model_id,
              usage: msg.usage as ChatUsage | null,
              sources: msg.sources ?? [],
            }
          : msg.sources?.length
            ? {
                model_id: "unknown",
                usage: null,
                sources: msg.sources,
              }
            : undefined,
      }));
      setMessages(chatMessages);
      setActiveConversationId(conversationId);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load conversation.");
    } finally {
      setLoading(false);
    }
  }, []);

  const loadConversations = useCallback(async () => {
    try {
      const response = await listConversations();
      setConversations(response.items);

      // Auto-select the most recent conversation if none selected
      if (response.items.length > 0 && !activeConversationId) {
        await selectConversation(response.items[0].id);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load conversations.");
    }
  }, [activeConversationId, selectConversation]);

  // Load conversations on mount
  useEffect(() => {
    if (!loadedRef.current) {
      loadedRef.current = true;
      loadConversations();
    }
  }, [loadConversations]);

  const handleNewConversation = async () => {
    setLoading(true);
    setError(null);
    try {
      const conversation = await createConversation();
      setConversations((current) => [conversation, ...current]);
      await selectConversation(conversation.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create conversation.");
    } finally {
      setLoading(false);
    }
  };

  const handleDeleteConversation = async (conversationId: string) => {
    if (!confirm("Are you sure you want to delete this conversation?")) return;

    try {
      await deleteConversation(conversationId);
      setConversations((current) => current.filter((c) => c.id !== conversationId));
      if (activeConversationId === conversationId) {
        setActiveConversationId(null);
        setMessages([]);
        // Select next available conversation
        const remaining = conversations.filter((c) => c.id !== conversationId);
        if (remaining.length > 0) {
          await selectConversation(remaining[0].id);
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete conversation.");
    }
  };

  const handleSubmit = useCallback(async () => {
    const message = input.trim();

    if (!message || loading || !activeConversationId) return;

    const userMessage: ChatMessageType = {
      id: crypto.randomUUID(),
      role: MessageRole.USER,
      content: message,
      created_at: new Date().toLocaleTimeString("en-US", {
        hour: "2-digit",
        minute: "2-digit",
      }),
    };

    setMessages((current) => [...current, userMessage]);
    setInput("");
    setError(null);
    setLoading(true);

    try {
      const response: ChatResponse = await sendMessage(activeConversationId, { message });

      const assistantMessage: ChatMessageType = {
        id: response.assistant_message.id,
        role: MessageRole.ASSISTANT,
        content: response.assistant_message.content,
        created_at: new Date(response.assistant_message.created_at).toLocaleTimeString("en-US", {
          hour: "2-digit",
          minute: "2-digit",
        }),
        metadata: {
          model_id: response.assistant_message.model_id ?? "unknown",
          usage: response.assistant_message.usage as ChatUsage | null,
          sources: response.assistant_message.sources ?? [],
        },
      };

      setMessages((current) => [...current, assistantMessage]);

      // Update conversation list with latest timestamp
      setConversations((current) =>
        current.map((c) =>
          c.id === activeConversationId
            ? { ...c, updated_at: response.assistant_message.created_at }
            : c
        )
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong.");
      // Remove the user message on error
      setMessages((current) => current.slice(0, -1));
    } finally {
      setLoading(false);
    }
  }, [input, loading, activeConversationId]);

  return (
    <main className={styles.container}>
      <ChatSidebar
        conversations={conversations}
        activeConversationId={activeConversationId}
        onNewConversation={handleNewConversation}
        onSelectConversation={selectConversation}
        onDeleteConversation={handleDeleteConversation}
        open={sidebarOpen}
        onToggle={setSidebarOpen}
      />
      <div className={styles.chatContainer}>
        <header className={styles.header}>
          <div>
            <p className={styles.eyebrow}>FOUNDRY AI</p>
            <h1>Knowledge Assistant</h1>
            <p>Ask questions and explore your knowledge base.</p>
          </div>

        </header>

        <section className={styles.messages}>
          {messages.length === 0 && !loading && (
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

        <div className={styles.inputWrapper}>
          <ChatInput
            value={input}
            loading={loading}
            onChange={setInput}
            onSubmit={handleSubmit}
          />
        </div>

        <footer className={styles.footer}>
          AI-generated responses may be inaccurate. Verify important
          information.
        </footer>
      </div>
    </main>
  );
}

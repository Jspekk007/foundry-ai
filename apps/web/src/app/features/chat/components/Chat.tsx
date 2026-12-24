"use client";

import {
  useState,
  useEffect,
  useCallback,
  useRef,
  type CSSProperties,
} from "react";

import {
  createConversation,
  listConversations,
  listGenerationModels,
  getConversation,
  sendMessageStream,
  deleteConversation,
  submitMessageFeedback,
  ApiRequestError,
} from "../services/chat.service";
import {
  ConversationSummary,
  MessageRole,
  type ChatMessage as ChatMessageType,
  type ChatStreamEvent,
  type ChatResponse,
  type ChatUsage,
  type ChatRequest,
  type GenerationModelOption,
} from "../types/chat";

import { ConfirmationDialog } from "@/app/shared/components/modal/Modal";
import { Icon } from "@/app/shared/components/icon/Icon";
import { ExternalApprovalDialog } from "./ExternalApprovalDialog";
import { ChatInput } from "./ChatInput";
import { ChatMessage } from "./ChatMessage";
import { ChatSidebar } from "./ChatSidebar";
import styles from "./Chat.module.scss";

const EXTERNAL_APPROVAL_KEY_PREFIX = "foundry-ai:external-processing:";

const promptStarters = [
  {
    icon: "content",
    title: "Review financial performance",
    description: "Compare annual results and the current forecast.",
    prompt: "Compare Northstar's FY2025 revenue and gross margin with FY2024.",
  },
  {
    icon: "search",
    title: "Compare competitors",
    description: "Find the latest benchmark and its assumptions.",
    prompt: "Compare Northstar's three fictional competitors on price and positioning.",
  },
  {
    icon: "research",
    title: "Trace a policy to an order",
    description: "Combine company policy with a sample transaction.",
    prompt: "Does sample order NS-10428 qualify for free standard shipping? Explain why.",
  },
] as const;

function externalApprovalKey(modelId: string): string {
  return `${EXTERNAL_APPROVAL_KEY_PREFIX}${modelId}`;
}

function readSavedExternalApprovals(): string[] {
  try {
    const modelIds: string[] = [];
    for (let index = 0; index < window.localStorage.length; index += 1) {
      const key = window.localStorage.key(index);
      if (
        key?.startsWith(EXTERNAL_APPROVAL_KEY_PREFIX) &&
        window.localStorage.getItem(key) === "always"
      ) {
        modelIds.push(key.slice(EXTERNAL_APPROVAL_KEY_PREFIX.length));
      }
    }
    return modelIds;
  } catch {
    throw new Error("Could not read saved document-sharing permissions.");
  }
}

function hasSavedExternalApproval(modelId: string): boolean {
  try {
    return (
      window.localStorage.getItem(externalApprovalKey(modelId)) === "always"
    );
  } catch {
    throw new Error("Could not read saved document-sharing permissions.");
  }
}

function saveExternalApproval(modelId: string): void {
  try {
    window.localStorage.setItem(externalApprovalKey(modelId), "always");
  } catch {
    throw new Error(
      "Your browser could not save this permission. You can still allow this request once.",
    );
  }
}

function removeExternalApproval(modelId: string): void {
  try {
    window.localStorage.removeItem(externalApprovalKey(modelId));
  } catch {
    throw new Error("Your browser could not remove this permission.");
  }
}

function conversationTitleFromMessage(message: string): string {
  const title = message.replace(/\s+/g, " ").trim();
  return title.length > 80 ? `${title.slice(0, 79)}…` : title;
}

export function Chat() {
  const [messages, setMessages] = useState<ChatMessageType[]>([]);
  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [generationModels, setGenerationModels] = useState<
    GenerationModelOption[]
  >([]);
  const [selectedModelId, setSelectedModelId] = useState("");
  const [activeConversationId, setActiveConversationId] = useState<
    string | null
  >(null);
  const [conversationToDelete, setConversationToDelete] =
    useState<ConversationSummary | null>(null);
  const [deletingConversation, setDeletingConversation] = useState(false);
  const [conversationDeleteError, setConversationDeleteError] = useState<
    string | null
  >(null);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [streamStatus, setStreamStatus] = useState<string | null>(null);
  const [streamingContent, setStreamingContent] = useState("");
  const [streamingVisible, setStreamingVisible] = useState(false);
  const [initializingConversations, setInitializingConversations] =
    useState(true);
  const [initializingModels, setInitializingModels] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [savedExternalApprovals, setSavedExternalApprovals] = useState<
    string[]
  >([]);
  const [approvalPrompt, setApprovalPrompt] = useState<{
    modelId: string;
    modelLabel: string;
  } | null>(null);
  const [approvalDialogError, setApprovalDialogError] = useState<string | null>(
    null,
  );
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [feedbackMessageId, setFeedbackMessageId] = useState<string | null>(
    null,
  );
  const loadedRef = useRef(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const approvalResolverRef = useRef<((approved: boolean) => void) | null>(
    null,
  );

  const handlePromptStarter = (prompt: string) => {
    setInput(prompt);
    inputRef.current?.focus();
  };

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "auto", block: "end" });
  }, [loading, messages, streamStatus, streamingContent, streamingVisible]);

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
        metadata: {
          ...(msg.model_id ? { model_id: msg.model_id } : {}),
          usage: msg.usage as ChatUsage | null,
          sources: msg.sources ?? [],
          ...(msg.feedback ? { feedback: msg.feedback } : {}),
        },
      }));
      setMessages(chatMessages);
      setActiveConversationId(conversationId);
      const firstUserMessage = response.messages.find(
        (message) => message.role === MessageRole.USER,
      );
      if (firstUserMessage) {
        const title = conversationTitleFromMessage(firstUserMessage.content);
        setConversations((current) =>
          current.map((conversation) =>
            conversation.id === conversationId && !conversation.title
              ? { ...conversation, title }
              : conversation,
          ),
        );
      }
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to load conversation.",
      );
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
      setError(
        err instanceof Error ? err.message : "Failed to load conversations.",
      );
    } finally {
      setInitializingConversations(false);
    }
  }, [activeConversationId, selectConversation]);

  // Load conversations on mount
  useEffect(() => {
    if (!loadedRef.current) {
      loadedRef.current = true;
      loadConversations();
    }
  }, [loadConversations]);

  useEffect(() => {
    let active = true;
    const loadModels = async () => {
      try {
        const response = await listGenerationModels();
        if (active) {
          setGenerationModels(response.items);
          setSelectedModelId(response.default_model_id);
        }
      } catch (err) {
        if (active) {
          setError(
            err instanceof Error ? err.message : "Failed to load models.",
          );
        }
      } finally {
        if (active) setInitializingModels(false);
      }
    };
    void loadModels();

    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    const refreshSavedApprovals = () => {
      try {
        setSavedExternalApprovals(readSavedExternalApprovals());
      } catch (storageError) {
        setApprovalDialogError(
          storageError instanceof Error
            ? storageError.message
            : "Could not read saved document-sharing permissions.",
        );
      }
    };

    refreshSavedApprovals();
    window.addEventListener("storage", refreshSavedApprovals);
    return () => window.removeEventListener("storage", refreshSavedApprovals);
  }, []);

  const requestExternalApproval = useCallback(
    (modelId: string, modelLabel: string) =>
      new Promise<boolean>((resolve) => {
        approvalResolverRef.current = resolve;
        setApprovalPrompt({ modelId, modelLabel });
      }),
    [],
  );

  const decideExternalApproval = useCallback(
    (remember: boolean) => {
      if (!approvalPrompt) return;

      if (remember) {
        try {
          saveExternalApproval(approvalPrompt.modelId);
          setSavedExternalApprovals((current) =>
            current.includes(approvalPrompt.modelId)
              ? current
              : [...current, approvalPrompt.modelId],
          );
          setApprovalDialogError(null);
        } catch (storageError) {
          setApprovalDialogError(
            storageError instanceof Error
              ? storageError.message
              : "Could not save this document-sharing permission.",
          );
          return;
        }
      }

      const resolve = approvalResolverRef.current;
      approvalResolverRef.current = null;
      setApprovalPrompt(null);
      resolve?.(true);
    },
    [approvalPrompt],
  );

  const cancelExternalApproval = useCallback(() => {
    const resolve = approvalResolverRef.current;
    approvalResolverRef.current = null;
    setApprovalPrompt(null);
    resolve?.(false);
  }, []);

  const handleRevokeExternalApproval = (modelId: string) => {
    try {
      removeExternalApproval(modelId);
      setSavedExternalApprovals((current) =>
        current.filter((savedModelId) => savedModelId !== modelId),
      );
    } catch (storageError) {
      setError(
        storageError instanceof Error
          ? storageError.message
          : "Could not remove this document-sharing permission.",
      );
    }
  };

  const handleNewConversation = () => {
    if (loading || initializingConversations) return;
    setActiveConversationId(null);
    setMessages([]);
    setInput("");
    setError(null);
    setStreamStatus(null);
    setStreamingContent("");
    setStreamingVisible(false);
    inputRef.current?.focus();
  };

  const handleDeleteConversation = (conversationId: string) => {
    const conversation = conversations.find(
      (item) => item.id === conversationId,
    );
    if (!conversation) return;

    setConversationDeleteError(null);
    setConversationToDelete(conversation);
  };

  const confirmDeleteConversation = async () => {
    if (!conversationToDelete) return;

    const conversationId = conversationToDelete.id;
    setDeletingConversation(true);
    setConversationDeleteError(null);
    try {
      await deleteConversation(conversationId);
      setConversations((current) =>
        current.filter((c) => c.id !== conversationId),
      );
      setConversationToDelete(null);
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
      setConversationDeleteError(
        err instanceof Error ? err.message : "Failed to delete conversation.",
      );
    } finally {
      setDeletingConversation(false);
    }
  };

  const cancelDeleteConversation = () => {
    if (deletingConversation) return;
    setConversationDeleteError(null);
    setConversationToDelete(null);
  };

  const handleSubmit = useCallback(async () => {
    const message = input.trim();

    if (!message || loading || initializingConversations || initializingModels)
      return;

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
    setStreamStatus("Searching company documents...");
    setStreamingContent("");
    setStreamingVisible(false);

    let persistedUserMessageId: string | null = null;
    try {
      let conversationId = activeConversationId;
      if (!conversationId) {
        const conversation = await createConversation(
          conversationTitleFromMessage(message),
        );
        conversationId = conversation.id;
        setConversations((current) => [conversation, ...current]);
        setActiveConversationId(conversationId);
      }

      const handleStreamEvent = (event: ChatStreamEvent) => {
        switch (event.type) {
          case "start":
            persistedUserMessageId = event.user_message.id;
            setMessages((current) =>
              current.map((currentMessage) =>
                currentMessage.id === userMessage.id
                  ? { ...currentMessage, id: event.user_message.id }
                  : currentMessage,
              ),
            );
            setStreamingVisible(true);
            break;
          case "status":
            setStreamStatus(event.message);
            break;
          case "delta":
            setStreamStatus(null);
            setStreamingContent((current) => current + event.text);
            break;
          case "complete":
          case "error":
            break;
        }
      };

      const request: ChatRequest = {
        message,
        model_id: selectedModelId || undefined,
      };
      if (selectedModelId) {
        try {
          if (hasSavedExternalApproval(selectedModelId)) {
            request.approve_external_processing = true;
          }
        } catch (storageError) {
          setApprovalDialogError(
            storageError instanceof Error
              ? storageError.message
              : "Could not read saved document-sharing permissions.",
          );
        }
      }

      let response: ChatResponse;
      try {
        response = await sendMessageStream(
          conversationId,
          request,
          handleStreamEvent,
        );
      } catch (sendError) {
        if (
          !(sendError instanceof ApiRequestError) ||
          sendError.code !== "external_approval_required"
        ) {
          throw sendError;
        }
        setStreamStatus("Waiting for your approval...");
        const selectedModel = generationModels.find(
          (model) => model.id === selectedModelId,
        );
        const approved = selectedModelId
          ? await requestExternalApproval(
              selectedModelId,
              selectedModel?.label ?? selectedModelId,
            )
          : false;
        if (!approved) {
          throw new Error("Company document processing was not approved.");
        }
        response = await sendMessageStream(
          conversationId,
          {
            ...request,
            approve_external_processing: true,
          },
          handleStreamEvent,
        );
      }

      const assistantMessage: ChatMessageType = {
        id: response.assistant_message.id,
        role: MessageRole.ASSISTANT,
        content: response.assistant_message.content,
        created_at: new Date(
          response.assistant_message.created_at,
        ).toLocaleTimeString("en-US", {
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
      setStreamingVisible(false);
      setStreamingContent("");

      // Update conversation list with latest timestamp
      setConversations((current) =>
        current.map((c) =>
          c.id === conversationId
            ? {
                ...c,
                title:
                  response.conversation.title ||
                  c.title ||
                  conversationTitleFromMessage(message),
                updated_at: response.assistant_message.created_at,
              }
            : c,
        ),
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong.");
      if (!persistedUserMessageId) {
        setMessages((current) =>
          current.filter(
            (currentMessage) => currentMessage.id !== userMessage.id,
          ),
        );
      }
      setStreamingVisible(false);
      setStreamingContent("");
    } finally {
      setLoading(false);
      setStreamStatus(null);
    }
  }, [
    input,
    loading,
    initializingConversations,
    initializingModels,
    activeConversationId,
    selectedModelId,
    generationModels,
    requestExternalApproval,
  ]);

  const handleFeedback = async (messageId: string, useful: boolean) => {
    if (!activeConversationId) return;

    setFeedbackMessageId(messageId);
    setError(null);
    try {
      const feedback = await submitMessageFeedback(
        activeConversationId,
        messageId,
        useful,
      );
      setMessages((current) =>
        current.map((message) =>
          message.id === messageId
            ? {
                ...message,
                metadata: {
                  ...message.metadata,
                  feedback,
                },
              }
            : message,
        ),
      );
    } catch (feedbackError) {
      setError(
        feedbackError instanceof Error
          ? feedbackError.message
          : "Could not save your feedback.",
      );
    } finally {
      setFeedbackMessageId(null);
    }
  };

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
          <div className={styles.headerMark} aria-hidden="true">
            <Icon icon="aiBot" />
          </div>
          <div className={styles.headerCopy}>
            <p className={styles.eyebrow}>FOUNDRY AI</p>
            <h1>Knowledge Assistant</h1>
            <p>Ask questions and explore your knowledge base.</p>
            {savedExternalApprovals.length > 0 && (
              <details className={styles.savedPermissions}>
                <summary>
                  Manage saved document sharing ({savedExternalApprovals.length}
                  )
                </summary>
                <ul>
                  {savedExternalApprovals.map((modelId) => {
                    const model = generationModels.find(
                      (option) => option.id === modelId,
                    );
                    return (
                      <li key={modelId}>
                        <span>{model?.label ?? modelId}</span>
                        <button
                          type="button"
                          onClick={() => handleRevokeExternalApproval(modelId)}
                        >
                          Revoke
                        </button>
                      </li>
                    );
                  })}
                </ul>
              </details>
            )}
          </div>
          <div className={styles.sourceBadge}>
            <span className={styles.sourceDot} />
            Sources shown when available
          </div>
        </header>

        <section className={styles.messages}>
          {messages.length === 0 && !loading && (
            <div className={styles.emptyState}>
              <div className={styles.welcomeOrb} aria-hidden="true">
                <span className={styles.orbHalo} />
                <Icon icon="aiBot" />
              </div>
              <span className={styles.welcomeLabel}>YOUR COMPANY KNOWLEDGE</span>
              <h2>What would you like to know?</h2>
              <p className={styles.welcomeDescription}>
                Ask across finance, operations, products, policies, and more.
              </p>
              <div className={styles.promptGrid}>
                {promptStarters.map((starter, index) => (
                  <button
                    className={styles.promptCard}
                    key={starter.title}
                    style={{ "--prompt-index": index } as CSSProperties}
                    onClick={() => handlePromptStarter(starter.prompt)}
                    type="button"
                  >
                    <span className={styles.promptIcon} aria-hidden="true">
                      <Icon icon={starter.icon} />
                    </span>
                    <span className={styles.promptText}>
                      <span className={styles.promptTitle}>{starter.title}</span>
                      <span className={styles.promptDescription}>
                        {starter.description}
                      </span>
                    </span>
                    <Icon
                      className={styles.promptArrow}
                      icon="arrow-right"
                    />
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((message) => (
            <ChatMessage
              key={message.id}
              message={message}
              onFeedback={handleFeedback}
              feedbackLoading={feedbackMessageId === message.id}
            />
          ))}

          {streamingVisible && (
            <ChatMessage
              message={{
                id: "streaming-response",
                role: MessageRole.ASSISTANT,
                content: streamingContent,
                created_at: "",
              }}
              streaming
            />
          )}

          {loading && streamStatus && (
            <div className={styles.loading} aria-live="polite">
              {streamStatus}
            </div>
          )}

          {error && <div className={styles.error}>{error}</div>}
          <div ref={messagesEndRef} />
        </section>

        <div className={styles.inputWrapper}>
          <ChatInput
            value={input}
            loading={loading}
            disabled={initializingConversations || initializingModels}
            modelOptions={generationModels}
            selectedModelId={selectedModelId}
            onModelChange={setSelectedModelId}
            onChange={setInput}
            onSubmit={handleSubmit}
            inputRef={inputRef}
          />
        </div>

        {approvalPrompt && (
          <ExternalApprovalDialog
            modelLabel={approvalPrompt.modelLabel}
            error={approvalDialogError}
            onAllowOnce={() => decideExternalApproval(false)}
            onAlwaysAllow={() => decideExternalApproval(true)}
            onCancel={cancelExternalApproval}
          />
        )}

        {conversationToDelete && (
          <ConfirmationDialog
            title="Delete this thread?"
            description={`This will remove “${conversationToDelete.title || "New conversation"}” and its messages. This action cannot be undone.`}
            confirmLabel="Delete thread"
            cancelLabel="Keep thread"
            pendingLabel="Deleting..."
            pending={deletingConversation}
            error={conversationDeleteError}
            onConfirm={() => void confirmDeleteConversation()}
            onCancel={cancelDeleteConversation}
          />
        )}

        <footer className={styles.footer}>
          AI-generated responses may be inaccurate. Verify important
          information.
        </footer>
      </div>
    </main>
  );
}

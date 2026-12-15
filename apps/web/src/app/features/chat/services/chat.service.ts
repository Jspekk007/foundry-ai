import type {
  ChatRequest,
  ChatResponse,
  ChatStreamEvent,
  ConversationListResponse,
  ConversationSummary,
  ConversationDetail,
  ChatFeedback,
  GenerationModelsResponse,
  KnowledgeDocument,
} from "../types/chat";

const API_BASE = "/api/chat";

export class ApiRequestError extends Error {
  constructor(
    message: string,
    readonly status: number,
    readonly code?: string,
  ) {
    super(message);
  }
}

async function getApiError(response: Response): Promise<ApiRequestError> {
  const error = await response.json().catch(() => null);
  const detail = error?.detail;
  const code = typeof error?.code === "string" ? error.code : detail?.code;
  return new ApiRequestError(
    typeof detail === "string"
      ? detail
      : (detail?.message ?? "Something went wrong."),
    response.status,
    typeof code === "string" ? code : undefined,
  );
}

async function fetchJson<T>(url: string, options?: RequestInit): Promise<T> {
  const response = await fetch(url, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
  });

  if (!response.ok) {
    throw await getApiError(response);
  }

  return response.json();
}

export async function createConversation(
  title?: string,
): Promise<ConversationSummary> {
  const query = title ? `?title=${encodeURIComponent(title)}` : "";
  return fetchJson<ConversationSummary>(`${API_BASE}/conversations${query}`, {
    method: "POST",
  });
}

export async function listConversations(
  limit = 50,
  offset = 0,
): Promise<ConversationListResponse> {
  return fetchJson<ConversationListResponse>(
    `${API_BASE}/conversations?limit=${limit}&offset=${offset}`,
  );
}

export async function listGenerationModels(): Promise<GenerationModelsResponse> {
  return fetchJson<GenerationModelsResponse>(`${API_BASE}/generations/models`);
}

export async function getConversation(
  conversationId: string,
): Promise<ConversationDetail> {
  return fetchJson<ConversationDetail>(
    `${API_BASE}/conversations/${conversationId}`,
  );
}

export async function sendMessage(
  conversationId: string,
  request: ChatRequest,
): Promise<ChatResponse> {
  return fetchJson<ChatResponse>(
    `${API_BASE}/conversations/${conversationId}/messages`,
    {
      method: "POST",
      body: JSON.stringify(request),
    },
  );
}

export async function sendMessageStream(
  conversationId: string,
  request: ChatRequest,
  onEvent: (event: ChatStreamEvent) => void,
): Promise<ChatResponse> {
  const response = await fetch(
    `${API_BASE}/conversations/${conversationId}/messages/stream`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(request),
      cache: "no-store",
    },
  );
  if (!response.ok) {
    throw await getApiError(response);
  }
  if (!response.body) {
    throw new ApiRequestError(
      "The response stream was empty.",
      response.status,
    );
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let completedResponse: ChatResponse | undefined;

  const handleLine = (line: string) => {
    if (!line.trim()) return;

    let event: ChatStreamEvent;
    try {
      event = JSON.parse(line) as ChatStreamEvent;
    } catch {
      throw new ApiRequestError("The response stream was invalid.", 502);
    }

    if (event.type === "error") {
      throw new ApiRequestError(event.detail, 502, event.code);
    }
    if (event.type === "complete") {
      completedResponse = event.response;
    }
    onEvent(event);
  };

  try {
    while (true) {
      const { value, done } = await reader.read();
      buffer += decoder.decode(value, { stream: !done });

      let newlineIndex = buffer.indexOf("\n");
      while (newlineIndex !== -1) {
        handleLine(buffer.slice(0, newlineIndex));
        buffer = buffer.slice(newlineIndex + 1);
        newlineIndex = buffer.indexOf("\n");
      }

      if (done) {
        handleLine(buffer);
        break;
      }
    }
  } finally {
    reader.releaseLock();
  }

  if (!completedResponse) {
    throw new ApiRequestError(
      "The response stream ended before the answer was complete.",
      502,
    );
  }
  return completedResponse;
}

export async function deleteConversation(
  conversationId: string,
): Promise<void> {
  await fetch(`${API_BASE}/conversations/${conversationId}`, {
    method: "DELETE",
  });
}

export async function listKnowledgeDocuments(): Promise<KnowledgeDocument[]> {
  return fetchJson<KnowledgeDocument[]>(`${API_BASE}/knowledge/documents`);
}

export async function uploadKnowledgeDocument(
  file: File,
): Promise<KnowledgeDocument> {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${API_BASE}/knowledge/documents`, {
    method: "POST",
    body: formData,
  });
  if (!response.ok) {
    const error = await response.json().catch(() => null);
    throw new ApiRequestError(
      error?.detail ?? "The document could not be uploaded.",
      response.status,
    );
  }
  return response.json();
}

export async function deleteKnowledgeDocument(
  documentId: string,
): Promise<void> {
  const response = await fetch(
    `${API_BASE}/knowledge/documents/${documentId}`,
    { method: "DELETE" },
  );
  if (!response.ok) {
    const error = await response.json().catch(() => null);
    throw new ApiRequestError(
      error?.detail ?? "The document could not be deleted.",
      response.status,
    );
  }
}

export async function submitMessageFeedback(
  conversationId: string,
  messageId: string,
  useful: boolean,
): Promise<ChatFeedback> {
  return fetchJson<ChatFeedback>(
    `${API_BASE}/conversations/${conversationId}/messages/${messageId}/feedback`,
    {
      method: "PUT",
      body: JSON.stringify({ useful }),
    },
  );
}

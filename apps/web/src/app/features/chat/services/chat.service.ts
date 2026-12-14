import type {
  ChatRequest,
  ChatResponse,
  ConversationListResponse,
  ConversationSummary,
  ConversationDetail,
} from "../types/chat";

const API_BASE = "/api/chat";

async function fetchJson<T>(url: string, options?: RequestInit): Promise<T> {
  const response = await fetch(url, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
  });

  if (!response.ok) {
    const error = await response.json().catch(() => null);
    throw new Error(error?.detail ?? "Something went wrong.");
  }

  return response.json();
}

export async function createConversation(
  title?: string
): Promise<ConversationSummary> {
  return fetchJson<ConversationSummary>(`${API_BASE}/conversations`, {
    method: "POST",
    body: JSON.stringify({ title }),
  });
}

export async function listConversations(
  limit = 50,
  offset = 0
): Promise<ConversationListResponse> {
  return fetchJson<ConversationListResponse>(
    `${API_BASE}/conversations?limit=${limit}&offset=${offset}`
  );
}

export async function getConversation(
  conversationId: string
): Promise<ConversationDetail> {
  return fetchJson<ConversationDetail>(
    `${API_BASE}/conversations/${conversationId}`
  );
}

export async function sendMessage(
  conversationId: string,
  request: ChatRequest
): Promise<ChatResponse> {
  return fetchJson<ChatResponse>(
    `${API_BASE}/conversations/${conversationId}/messages`,
    {
      method: "POST",
      body: JSON.stringify(request),
    }
  );
}

export async function deleteConversation(
  conversationId: string
): Promise<void> {
  await fetch(`${API_BASE}/conversations/${conversationId}`, {
    method: "DELETE",
  });
}

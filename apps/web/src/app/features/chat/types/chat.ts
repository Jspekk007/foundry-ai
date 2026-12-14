export interface ChatRequest {
  message: string;
}

export interface ChatUsage {
  input_tokens: number;
  output_tokens: number;
  total_tokens: number;
}

export interface ChatResponse {
  conversation: ConversationSummary;
  user_message: MessageResponse;
  assistant_message: MessageResponse;
}

export interface ConversationSummary {
  id: string;
  title: string | null;
  created_at: string;
  updated_at: string;
}

export interface ConversationListResponse {
  items: ConversationSummary[];
}

export interface ConversationDetail {
  messages: MessageResponse[];
}

export interface MessageResponse {
  id: string;
  conversation_id: string;
  role: MessageRole;
  status: MessageStatus;
  content: string;
  model_id: string | null;
  usage: Record<string, unknown> | null;
  sources?: ChatSource[];
  created_at: string;
}

export interface ChatSource {
  document: string;
  page?: number | string;
  similarity: number;
}

export enum MessageRole {
  USER = "user",
  ASSISTANT = "assistant",
  SYSTEM = "system",
}

export enum MessageStatus {
  PENDING = "pending",
  COMPLETED = "completed",
  FAILED = "failed",
}

export interface ChatMessage {
  id: string;
  role: MessageRole;
  content: string;
  created_at: string;
  metadata?: {
    model_id?: string;
    usage?: ChatUsage | null;
    sources?: ChatSource[];
  };
}

export interface Conversation {
  conversationId: string;
  messages: ChatMessage[];
  created_at: string;
  metadata?: {
    model_id: string;
    usage: ChatUsage | null;
  };
}

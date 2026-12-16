export interface ChatRequest {
  message: string;
  model_id?: string;
  approve_external_processing?: boolean;
}

export interface GenerationModelOption {
  id: string;
  label: string;
  speed: "fast" | "deep" | "standard";
}

export interface GenerationModelsResponse {
  items: GenerationModelOption[];
  default_model_id: string;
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

export type ChatStreamEvent =
  | {
      type: "start";
      user_message: MessageResponse;
    }
  | { type: "status"; message: string }
  | { type: "delta"; text: string }
  | { type: "complete"; response: ChatResponse }
  | { type: "error"; detail: string; code?: string };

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
  feedback?: ChatFeedback | null;
  created_at: string;
}

export interface ChatSource {
  document_id: string;
  document: string;
  similarity: number;
  excerpt?: string | null;
}

export interface ChatFeedback {
  id: string;
  useful: boolean;
  comment: string | null;
  created_at: string;
}

export interface KnowledgeDocument {
  id: string;
  filename: string;
  content_type: string | null;
  size_bytes: number;
  chunk_count: number;
  created_at: string;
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
    feedback?: ChatFeedback;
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

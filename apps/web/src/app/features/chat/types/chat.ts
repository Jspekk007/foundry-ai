export interface ChatRequest {
  message: string;
}

export interface ChatUsage {
  input_tokens: number;
  output_tokens: number;
  total_tokens: number;
}

export interface ChatResponse {
  text: string;
  model_id: string;
  usage: ChatUsage | null;
}

export enum MessageRole {
  USER = "user",
  ASSISTANT = "assistant",
  SYSTEM = "system",
}

export interface ChatMessage {
  id: string;
  role: MessageRole;
  content: string;
  creted_at: string;
  metadata?: {
    model_id: string;
    usage: ChatUsage | null;
  };
}

export interface Conversation {
  conversationId: string;
  messages: ChatMessage[];
  created_at: string;
  megadata?: {
    model_id: string;
    usage: ChatUsage | null;
  };
}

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

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  metadata?: {
    model_id: string;
    usage: ChatUsage | null;
  };
}

"use client";

import type { FormEvent, KeyboardEvent } from "react";
import type { GenerationModelOption } from "../types/chat";
import styles from "./ChatInput.module.scss";

interface ChatInputProps {
  value: string;
  loading: boolean;
  disabled?: boolean;
  modelOptions: GenerationModelOption[];
  selectedModelId: string;
  onModelChange: (modelId: string) => void;
  onChange: (value: string) => void;
  onSubmit: () => void;
}

export function ChatInput({
  value,
  loading,
  disabled = false,
  modelOptions,
  selectedModelId,
  onModelChange,
  onChange,
  onSubmit,
}: ChatInputProps) {
  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    onSubmit();
  }

  function handleKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();

      if (!loading && !disabled && value.trim()) {
        onSubmit();
      }
    }
  }

  return (
    <form className={styles.form} onSubmit={handleSubmit}>
      {modelOptions.length > 0 && (
        <label className={styles.modelPicker}>
          Model
          <select
            value={selectedModelId}
            onChange={(event) => onModelChange(event.target.value)}
            disabled={loading || disabled}
          >
            {modelOptions.map((model) => (
              <option key={model.id} value={model.id}>
                {model.label}
              </option>
            ))}
          </select>
        </label>
      )}

      <div className={styles.composerRow}>
        <textarea
          value={value}
          onChange={(event) => onChange(event.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Ask Foundry AI something..."
          rows={2}
          disabled={loading || disabled}
          aria-label="Message"
        />

        <button type="submit" disabled={loading || disabled || !value.trim()}>
          {loading ? "Thinking..." : disabled ? "Loading..." : "Send"}
        </button>
      </div>
    </form>
  );
}

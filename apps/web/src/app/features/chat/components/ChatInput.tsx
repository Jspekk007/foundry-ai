"use client";

import type { FormEvent, KeyboardEvent, RefObject } from "react";
import type { GenerationModelOption } from "../types/chat";
import { Icon } from "@/app/shared/components/icon/Icon";
import styles from "./ChatInput.module.scss";

interface ChatInputProps {
  value: string;
  loading: boolean;
  disabled?: boolean;
  modelOptions: GenerationModelOption[];
  selectedModelId: string;
  inputRef: RefObject<HTMLTextAreaElement | null>;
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
  inputRef,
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
      <textarea
        ref={inputRef}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        onKeyDown={handleKeyDown}
        placeholder="Ask a question about your company documents..."
        rows={2}
        disabled={loading || disabled}
        aria-label="Message"
      />

      <div className={styles.formFooter}>
        <span className={styles.inputHint}>
          Enter to send · Shift + Enter for a new line
        </span>
        {modelOptions.length > 0 && (
          <label className={styles.modelPicker}>
            <span>Model</span>
            <select
              value={selectedModelId}
              onChange={(event) => onModelChange(event.target.value)}
              disabled={loading || disabled}
              aria-label="Generation model"
            >
              {modelOptions.map((model) => (
                <option key={model.id} value={model.id}>
                  {model.label}
                </option>
              ))}
            </select>
          </label>
        )}
        <button
          className={styles.sendButton}
          type="submit"
          disabled={loading || disabled || !value.trim()}
          aria-label={loading ? "Waiting for response" : "Send message"}
        >
          {loading ? (
            <span className={styles.sendSpinner} aria-hidden="true" />
          ) : (
            <Icon icon="arrow-up" />
          )}
        </button>
      </div>
    </form>
  );
}

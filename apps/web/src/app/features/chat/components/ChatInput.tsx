"use client";

import type { FormEvent, KeyboardEvent } from "react";
import styles from "./ChatInput.module.scss";

interface ChatInputProps {
  value: string;
  loading: boolean;
  onChange: (value: string) => void;
  onSubmit: () => void;
}

export function ChatInput({
  value,
  loading,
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

      if (!loading && value.trim()) {
        onSubmit();
      }
    }
  }

  return (
    <form className={styles.form} onSubmit={handleSubmit}>
      <textarea
        value={value}
        onChange={(event) => onChange(event.target.value)}
        onKeyDown={handleKeyDown}
        placeholder="Ask Foundry AI something..."
        rows={2}
        disabled={loading}
        aria-label="Message"
      />

      <button type="submit" disabled={loading || !value.trim()}>
        {loading ? "Thinking..." : "Send"}
      </button>
    </form>
  );
}

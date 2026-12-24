"use client";

import { useEffect, useState, MouseEvent } from "react";

import { Button } from "@/app/shared/components/button/Button";
import { Icon } from "@/app/shared/components/icon/Icon";
import type { ConversationSummary } from "../types/chat";
import styles from "./ChatSidebar.module.scss";

interface ChatSidebarProps {
  conversations: ConversationSummary[];
  activeConversationId: string | null;
  onNewConversation: () => void;
  onSelectConversation: (id: string) => void;
  onDeleteConversation: (id: string) => void;
  open: boolean;
  onToggle: (open: boolean) => void;
}

export const ChatSidebar = ({
  conversations,
  activeConversationId,
  onNewConversation,
  onSelectConversation,
  onDeleteConversation,
  open,
  onToggle,
}: ChatSidebarProps) => {
  const [hoveredConversationId, setHoveredConversationId] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [now, setNow] = useState<Date | null>(null);

  useEffect(() => {
    const timer = window.setTimeout(() => setNow(new Date()), 0);
    return () => window.clearTimeout(timer);
  }, []);

  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    if (!now) {
      return date.toLocaleDateString("en", { day: "2-digit", month: "short" });
    }

    const diffMs = now.getTime() - date.getTime();
    const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));

    if (diffDays === 0) {
      return date.toLocaleTimeString("nl-NL", { hour: "2-digit", minute: "2-digit" });
    } else if (diffDays === 1) {
      return "Yesterday";
    } else if (diffDays < 7) {
      return date.toLocaleDateString("en", { weekday: "short" });
    } else {
      return date.toLocaleDateString("en", { day: "2-digit", month: "short" });
    }
  };

  const filteredConversations = conversations.filter((conversation) =>
    (conversation.title ?? "New conversation")
      .toLowerCase()
      .includes(search.trim().toLowerCase()),
  );

  const groupedConversations = now
    ? [
    {
      label: "Today",
      items: filteredConversations.filter((conversation) =>
        new Date(conversation.updated_at).toDateString() === now.toDateString(),
      ),
    },
    {
      label: "Yesterday",
      items: filteredConversations.filter((conversation) => {
        const date = new Date(conversation.updated_at);
        const yesterday = new Date(now);
        yesterday.setDate(yesterday.getDate() - 1);
        return date.toDateString() === yesterday.toDateString();
      }),
    },
    {
      label: "Previous 7 days",
      items: filteredConversations.filter((conversation) => {
        const days = Math.floor(
          (now.getTime() - new Date(conversation.updated_at).getTime()) / 86_400_000,
        );
        return days > 1 && days < 7;
      }),
    },
    {
      label: "Older",
      items: filteredConversations.filter(
        (conversation) =>
          Math.floor(
            (now.getTime() - new Date(conversation.updated_at).getTime()) / 86_400_000,
          ) >= 7,
      ),
    },
  ]
    : [];

  const handleDeleteClick = (e: MouseEvent<HTMLButtonElement>, conversationId: string) => {
    e.stopPropagation();
    onDeleteConversation(conversationId);
  };

  return (
    <aside
      className={`${styles.sidebar} ${open ? styles.open : styles.closed}`}
      aria-labelledby="thread-list-heading"
    >
      <header className={styles.header}>
        <h2 id="thread-list-heading">Threads</h2>
        <Button
          icon="plus"
          variant="ghost"
          size="small"
          onClick={onNewConversation}
          className={styles.newConversationBtn}
          aria-label="Start a new thread"
        >
          New Thread
        </Button>
      </header>

      <label className={styles.search}>
        <Icon icon="search" className={styles.searchIcon} />
        <input
          type="search"
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          placeholder="Search sessions..."
          aria-label="Search conversations"
        />
      </label>

      <div className={styles.list}>
        {conversations.length === 0 ? (
          <div className={styles.emptyState}>
            <Icon icon="content" className={styles.emptyIcon} />
            <p>No conversations yet</p>
            <span>Start a new conversation to begin</span>
          </div>
        ) : filteredConversations.length === 0 ? (
          <div className={styles.emptyState}>
            <p>No matching conversations</p>
            <span>Try a different search term</span>
          </div>
        ) : (
          groupedConversations.map(
            (group) =>
              group.items.length > 0 && (
                <section className={styles.group} key={group.label}>
                  <h3>{group.label}</h3>
                  <ul className={styles.conversationList}>
                    {group.items.map((conversation) => (
                      <li
                        key={conversation.id}
                        className={styles.conversationItem}
                        onMouseEnter={() => setHoveredConversationId(conversation.id)}
                        onMouseLeave={() => setHoveredConversationId(null)}
                      >
                        <button
                          type="button"
                          className={styles.conversationSelect}
                          aria-pressed={activeConversationId === conversation.id}
                          onClick={() => onSelectConversation(conversation.id)}
                        >
                          <span className={styles.activityDot} aria-hidden="true" />
                          <span className={styles.conversationContent}>
                            <span className={styles.conversationTitle}>
                              {conversation.title || "New conversation"}
                            </span>
                            <time
                              className={styles.conversationTime}
                              dateTime={conversation.updated_at}
                            >
                              {formatDate(conversation.updated_at)}
                            </time>
                          </span>
                        </button>
                        {hoveredConversationId === conversation.id && (
                          <Button
                            icon="delete"
                            variant="ghost"
                            size="small"
                            className={styles.deleteBtn}
                            onClick={(e: MouseEvent<HTMLButtonElement>) =>
                              handleDeleteClick(e, conversation.id)
                            }
                            aria-label="Delete conversation"
                          />
                        )}
                      </li>
                    ))}
                  </ul>
                </section>
              ),
          )
        )}
      </div>

      <footer className={styles.footer}>
        <Button
          variant="ghost"
          size="small"
          className={styles.toggleBtn}
          onClick={() => onToggle(!open)}
        >
          <Icon icon={open ? "arrow-left" : "arrow-right"} className={styles.toggleIcon} />
        </Button>
      </footer>
    </aside>
  );
};

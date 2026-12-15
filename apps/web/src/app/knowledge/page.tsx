import { KnowledgeLibrary } from "@/app/features/chat/components/KnowledgeLibrary";

import styles from "./KnowledgePage.module.scss";

export default function KnowledgePage() {
  return (
    <main className={styles.page}>
      <header className={styles.header}>
        <p className={styles.eyebrow}>Knowledge Management</p>
        <h1>Knowledge Base</h1>
        <p>
          Manage the company documents used to ground answers in your
          conversations.
        </p>
      </header>
      <KnowledgeLibrary />
    </main>
  );
}

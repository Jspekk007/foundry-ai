"use client";

import { usePathname } from "next/navigation";

import styles from "./Topbar.module.scss";

const MODEL_NAME = process.env.NEXT_PUBLIC_MODEL_NAME ?? "Qwen3 8B";

export function Topbar() {
  const currentPath = usePathname();
  const currentPage =
    currentPath === "/knowledge" ? "Knowledge Base" : "Knowledge Assistant";

  return (
    <header className={styles.topbar}>
      <div className={styles.breadcrumb}>
        <span>Workspace</span>
        <span className={styles.separator}>/</span>
        <span className={styles.current}>Foundry AI</span>
        <span className={styles.separator}>/</span>
        <span className={styles.current}>{currentPage}</span>
      </div>

      <div className={styles.actions}>
        <span className={styles.model}>
          <span className={styles.statusDot} />
          {MODEL_NAME}
          <span className={styles.modelLocal}>Local</span>
        </span>
        <span className={styles.environment}>Local environment</span>
      </div>
    </header>
  );
}

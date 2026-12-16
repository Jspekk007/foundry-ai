"use client";

import { usePathname } from "next/navigation";

import styles from "./Topbar.module.scss";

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
        <span className={styles.environment}>Knowledge workspace</span>
      </div>
    </header>
  );
}

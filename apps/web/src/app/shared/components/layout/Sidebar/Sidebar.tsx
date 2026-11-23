"use client";
import Link from "next/link";

import { Icon } from "@/app/shared/components/icon/Icon";

import styles from "./Sidebar.module.scss";
import { usePathname } from "next/navigation";

export const Sidebar = () => {
  const currentPath = usePathname();

  return (
    <aside className={styles.sidebar}>
      <Link href="/" className={styles.brand}>
        <span className={styles.brandIcon}>
          <Icon icon="rocket" variant="white" />
        </span>

        <span className={styles.brandName}>Foundry AI</span>
      </Link>

      <div className={styles.navigation}>
        <nav aria-label="Main navigation">
          <Link
            href="/"
            className={styles.navItem}
            aria-current={currentPath === "/" ? "page" : undefined}
          >
            <Icon icon="dashboard" />
            <span>Dashboard</span>
          </Link>
        </nav>

        <span className={styles.sectionLabel}>Workspace</span>

        <nav aria-label="Main navigation">
          <Link
            href="/chat"
            className={styles.navItem}
            aria-current={currentPath === "/chat" ? "page" : undefined}
          >
            <Icon icon="content" />
            <span>Chat</span>
          </Link>
        </nav>
      </div>

      <div className={styles.sidebarFooter}>
        <span className={styles.footerLabel}>FOUNDRY AI</span>
        <span className={styles.footerDescription}>
          Local-first AI workspace
        </span>
      </div>
    </aside>
  );
};

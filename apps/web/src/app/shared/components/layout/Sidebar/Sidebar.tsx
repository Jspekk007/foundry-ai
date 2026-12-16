"use client";
import Link from "next/link";

import { Icon } from "@/app/shared/components/icon/Icon";

import styles from "./Sidebar.module.scss";
import { usePathname } from "next/navigation";

export const Sidebar = () => {
  const sidebarContent = {
    overview: { href: "/", label: "Overview", icon: "rocket" },
    apiPlayground: {
      search: { href: "/search", label: "Search", icon: "search" },
      crawl: { href: "/crawl", label: "Crawl", icon: "crawl" },
      extract: { href: "/extract", label: "Extract", icon: "extract" },
      research: { href: "/research", label: "Research", icon: "research" },
    },
    management: {
      usage: { href: "/usage", label: "Usage", icon: "usage" },
      billing: { href: "/billing", label: "Billing", icon: "billing" },
      apiKeys: { href: "/api-keys", label: "API Keys", icon: "api-keys" },
      teamSettings: {
        href: "/team-settings",
        label: "Team Settings",
        icon: "team-settings",
      },
      knowledge: {
        href: "/knowledge",
        label: "Knowledge Base",
        icon: "content",
      },
      websets: { href: "/websets", label: "Websets", icon: "websets" },
    },
  } as const;
  const currentPath = usePathname();

  return (
    <aside className={styles.sidebar}>
      <Link href="/" className={styles.brand}>
        <span className={styles.brandIcon}>
          <Icon icon={sidebarContent.overview.icon} variant="white" />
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
            <Icon icon={sidebarContent.overview.icon} />
            <span>{sidebarContent.overview.label}</span>
          </Link>
        </nav>

        <span className={styles.sectionLabel}>Api Playground</span>

        {Object.values(sidebarContent.apiPlayground).map((item) => (
          <nav aria-label="Main navigation" key={item.href}>
            <Link
              href={item.href}
              className={styles.navItem}
              aria-current={currentPath === item.href ? "page" : undefined}
            >
              <Icon icon={item.icon} />
              <span>{item.label}</span>
            </Link>
          </nav>
        ))}

        <span className={styles.sectionLabel}>Management</span>

        {Object.values(sidebarContent.management).map((item) => (
          <nav aria-label="Main navigation" key={item.href}>
            <Link
              href={item.href}
              className={styles.navItem}
              aria-current={currentPath === item.href ? "page" : undefined}
            >
              <Icon icon={item.icon} />
              <span>{item.label}</span>
            </Link>
          </nav>
        ))}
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

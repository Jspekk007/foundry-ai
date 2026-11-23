import type { ReactNode } from "react";

import { Sidebar } from "@/app/shared/components/layout/Sidebar/Sidebar";
import { Topbar } from "@/app/shared/components/layout/Topbar/Topbar";

import styles from "./AppShell.module.scss";

interface AppShellProps {
  children: ReactNode;
}

export function AppShell({ children }: AppShellProps) {
  return (
    <div className={styles.appShell}>
      <Sidebar />

      <div className={styles.mainArea}>
        <Topbar />

        <div className={styles.content}>{children}</div>
      </div>
    </div>
  );
}

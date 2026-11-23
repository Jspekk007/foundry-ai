import styles from "./Topbar.module.scss";

export function Topbar() {
  return (
    <header className={styles.topbar}>
      <div className={styles.breadcrumb}>
        <span>Workspace</span>
        <span className={styles.separator}>/</span>
        <span className={styles.current}>Foundry AI</span>
      </div>

      <div className={styles.actions}>
        <span className={styles.environment}>Local environment</span>
      </div>
    </header>
  );
}

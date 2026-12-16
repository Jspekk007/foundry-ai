"use client";

import { Button } from "@/app/shared/components/button/Button";
import { Modal } from "@/app/shared/components/modal/Modal";

import styles from "./ExternalApprovalDialog.module.scss";

interface ExternalApprovalDialogProps {
  modelLabel: string;
  error: string | null;
  onAllowOnce: () => void;
  onAlwaysAllow: () => void;
  onCancel: () => void;
}

export function ExternalApprovalDialog({
  modelLabel,
  error,
  onAllowOnce,
  onAlwaysAllow,
  onCancel,
}: ExternalApprovalDialogProps) {
  return (
    <Modal
      eyebrow="DOCUMENT PRIVACY"
      title="Share sources with this model?"
      description="Your question, recent chat context, and relevant company-document excerpts will be sent to the selected remote model."
      onClose={onCancel}
      footer={
        <div className={styles.actions}>
          <Button variant="outline" onClick={onCancel} data-autofocus>
            Not now
          </Button>
          <Button variant="secondary" onClick={onAllowOnce}>
            Allow once
          </Button>
          <Button variant="primary" onClick={onAlwaysAllow}>
            Always allow
          </Button>
        </div>
      }
    >
      <div className={styles.modelCard}>
        <span className={styles.modelLabel}>Selected model</span>
        <span className={styles.modelName}>{modelLabel}</span>
      </div>
      <p className={styles.rememberNote}>
        Always allow applies only to this model in this browser. You can revoke
        it from the chat header at any time.
      </p>
      {error && (
        <p className={styles.error} role="alert">
          {error}
        </p>
      )}
    </Modal>
  );
}

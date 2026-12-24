"use client";

import { useEffect, useId, useRef, useSyncExternalStore } from "react";
import type { ReactNode } from "react";
import { createPortal } from "react-dom";

import { Icon } from "../icon/Icon";
import type { IconName } from "../icon/Icon.types";
import { Button } from "../button/Button";
import styles from "./Modal.module.scss";

interface ModalProps {
  title: string;
  description?: string;
  eyebrow?: string;
  children?: ReactNode;
  footer?: ReactNode;
  compact?: boolean;
  leadingIcon?: IconName;
  iconTone?: "danger" | "primary";
  onClose: () => void;
  closeOnBackdrop?: boolean;
  closeOnEscape?: boolean;
}

interface ConfirmationDialogProps {
  title: string;
  description: string;
  confirmLabel: string;
  cancelLabel?: string;
  pendingLabel?: string;
  pending?: boolean;
  error?: string | null;
  tone?: "danger" | "primary";
  onConfirm: () => void;
  onCancel: () => void;
}

const FOCUSABLE_SELECTOR =
  'button:not([disabled]), [href], input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';

function subscribeToDocumentBody(): () => void {
  return () => {};
}

function getDocumentBody(): HTMLElement {
  return document.body;
}

function getServerDocumentBody(): null {
  return null;
}

export function Modal({
  title,
  description,
  eyebrow,
  children,
  footer,
  compact = false,
  leadingIcon,
  iconTone = "primary",
  onClose,
  closeOnBackdrop = true,
  closeOnEscape = true,
}: ModalProps) {
  const titleId = useId();
  const descriptionId = useId();
  const panelRef = useRef<HTMLElement>(null);
  const closeRef = useRef(onClose);
  const closeOnEscapeRef = useRef(closeOnEscape);
  const portalTarget = useSyncExternalStore(
    subscribeToDocumentBody,
    getDocumentBody,
    getServerDocumentBody,
  );

  useEffect(() => {
    closeRef.current = onClose;
    closeOnEscapeRef.current = closeOnEscape;
  }, [closeOnEscape, onClose]);

  useEffect(() => {
    const panel = panelRef.current;
    if (!panel) return;

    const previousFocus =
      document.activeElement instanceof HTMLElement
        ? document.activeElement
        : null;
    const autofocus = panel.querySelector<HTMLElement>("[data-autofocus]");
    const firstFocusable = panel.querySelector<HTMLElement>(FOCUSABLE_SELECTOR);
    (autofocus ?? firstFocusable ?? panel).focus();

    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape" && closeOnEscapeRef.current) {
        event.preventDefault();
        closeRef.current();
        return;
      }
      if (event.key !== "Tab") return;

      const focusable = Array.from(
        panel.querySelectorAll<HTMLElement>(FOCUSABLE_SELECTOR),
      ).filter((element) => !element.hasAttribute("disabled"));
      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      const activeIsInside = panel.contains(document.activeElement);
      if (!first || !last) {
        event.preventDefault();
        panel.focus();
      } else if (
        event.shiftKey &&
        (document.activeElement === first || !activeIsInside)
      ) {
        event.preventDefault();
        last.focus();
      } else if (
        !event.shiftKey &&
        (document.activeElement === last || !activeIsInside)
      ) {
        event.preventDefault();
        first.focus();
      }
    };

    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("keydown", handleKeyDown);
      if (previousFocus?.isConnected) previousFocus.focus();
    };
  }, [portalTarget]);

  if (!portalTarget) return null;

  return createPortal(
    <div
      className={styles.backdrop}
      onMouseDown={(event) => {
        if (closeOnBackdrop && event.target === event.currentTarget) {
          onClose();
        }
      }}
    >
      <section
        ref={panelRef}
        className={`${styles.panel} ${compact ? styles.compactPanel : ""}`}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        aria-describedby={description ? descriptionId : undefined}
        tabIndex={-1}
      >
        <header className={`${styles.header} ${leadingIcon ? styles.headerWithIcon : ""}`}>
          {leadingIcon && (
            <span
              className={`${styles.leadingIcon} ${
                iconTone === "danger" ? styles.dangerIcon : styles.primaryIcon
              }`}
              aria-hidden="true"
            >
              <Icon icon={leadingIcon} variant={iconTone} />
            </span>
          )}
          <div className={styles.heading}>
            {eyebrow && <p className={styles.eyebrow}>{eyebrow}</p>}
            <h2 id={titleId}>{title}</h2>
          </div>
        </header>

        {description && (
          <p id={descriptionId} className={styles.description}>
            {description}
          </p>
        )}

        {children && <div className={styles.body}>{children}</div>}
        {footer && (
          <div className={`${styles.footer} ${compact ? styles.compactFooter : ""}`}>
            {footer}
          </div>
        )}
      </section>
    </div>,
    portalTarget,
  );
}

export function ConfirmationDialog({
  title,
  description,
  confirmLabel,
  cancelLabel = "Cancel",
  pendingLabel = "Working...",
  pending = false,
  error,
  tone = "danger",
  onConfirm,
  onCancel,
}: ConfirmationDialogProps) {
  return (
    <Modal
      title={title}
      description={description}
      compact
      leadingIcon={tone === "danger" ? "delete" : undefined}
      iconTone={tone}
      onClose={onCancel}
      closeOnBackdrop={!pending}
      closeOnEscape={!pending}
      footer={
        <div className={styles.actions}>
          <Button
            variant="outline"
            onClick={onCancel}
            disabled={pending}
            data-autofocus
          >
            {cancelLabel}
          </Button>
          <Button
            variant={tone}
            onClick={onConfirm}
            disabled={pending}
            ariaLabel={pending ? pendingLabel : confirmLabel}
          >
            {pending ? pendingLabel : confirmLabel}
          </Button>
        </div>
      }
    >
      {error && (
        <p className={styles.error} role="alert">
          {error}
        </p>
      )}
    </Modal>
  );
}

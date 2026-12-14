"use client";

import clsx from "clsx";
import type { AnchorHTMLAttributes, ButtonHTMLAttributes } from "react";

import { Icon } from "../icon/Icon";
import type { ButtonProps } from "./Button.types";
import styles from "./Button.module.scss";

export const Button: React.FC<ButtonProps> = ({
  variant = "primary",
  size = "medium",
  loading = false,
  disabled = false,
  iconOnly = false,
  iconLeft,
  iconRight,
  icon,
  iconVariant,
  href,
  children,
  ariaLabel,
  className: externalClassName,
  ...props
}) => {
  const isLink = Boolean(href);
  const isDisabled = disabled || loading;

  const className = clsx(
    styles.button,
    styles[variant],
    styles[size],
    {
      [styles.iconOnly]: iconOnly,
      [styles.loading]: loading,
      [styles.disabled]: isDisabled,
    },
    externalClassName,
  );

  // icon is used as left icon only when neither iconLeft nor iconRight is explicitly provided
  const hasExplicitLeft = iconLeft !== undefined;
  const hasExplicitRight = iconRight !== undefined;
  
  const leftIconNode = hasExplicitLeft 
    ? iconLeft 
    : (icon && !hasExplicitRight ? <Icon icon={icon} variant={iconVariant} /> : null);
  
  const rightIconNode = hasExplicitRight 
    ? iconRight 
    : null;

  const content = (
    <span className={styles.content}>
      {leftIconNode}
      {children}
      {rightIconNode}
    </span>
  );

  const loader = loading ? (
    <span className={styles.loader} aria-hidden="true" />
  ) : null;

  if (isLink) {
    const anchorProps = props as AnchorHTMLAttributes<HTMLAnchorElement>;

    return (
      <a
        href={isDisabled ? undefined : href}
        aria-label={ariaLabel}
        aria-busy={loading || undefined}
        aria-disabled={isDisabled || undefined}
        tabIndex={isDisabled ? -1 : anchorProps.tabIndex}
        className={className}
        onClick={(event) => {
          if (isDisabled) {
            event.preventDefault();
            return;
          }
          anchorProps.onClick?.(event);
        }}
        {...anchorProps}
      >
        {content}
        {loader}
      </a>
    );
  }

  const buttonProps = props as ButtonHTMLAttributes<HTMLButtonElement>;

  return (
    <button
      type="button"
      disabled={isDisabled}
      aria-label={ariaLabel}
      aria-busy={loading || undefined}
      className={className}
      {...buttonProps}
    >
      {content}
      {loader}
    </button>
  );
};

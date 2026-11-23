import clsx from "clsx";
import type { HTMLAttributes, CSSProperties } from "react";

import { Icons, type IconName } from "./Icons";
import styles from "./Icon.module.scss";

export type IconVariant =
  | "default"
  | "primary"
  | "secondary"
  | "success"
  | "warning"
  | "danger"
  | "white";

export interface IconProps extends HTMLAttributes<HTMLSpanElement> {
  icon: IconName;
  rotate?: number;
  variant?: IconVariant;
  title?: string;
  ariaLabel?: string;
}

export function Icon({
  icon,
  className,
  rotate,
  variant = "default",
  title,
  ariaLabel,
  style,
  ...props
}: IconProps) {
  const IconComponent = Icons[icon];

  const iconStyle: CSSProperties = {
    ...style,
    ...(rotate !== undefined ? { transform: `rotate(${rotate}deg)` } : {}),
  };

  const accessibleLabel = ariaLabel ?? title;
  const isDecorative = !accessibleLabel;

  return (
    <span
      className={clsx(styles.icon, styles[variant], className)}
      style={iconStyle}
      role={isDecorative ? undefined : "img"}
      aria-label={accessibleLabel}
      aria-hidden={isDecorative ? true : undefined}
      title={title}
      {...props}
    >
      <IconComponent />
    </span>
  );
}

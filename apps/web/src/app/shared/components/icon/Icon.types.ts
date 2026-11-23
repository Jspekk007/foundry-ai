import type { HTMLAttributes } from "react";
import type { IconName } from "./Icons";

export type { IconName } from "./Icons";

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

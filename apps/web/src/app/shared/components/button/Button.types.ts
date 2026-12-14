import type { AnchorHTMLAttributes, ButtonHTMLAttributes, MouseEventHandler } from "react";

import type { IconName } from "../icon/Icons";

type Variant =
  | "primary"
  | "secondary"
  | "danger"
  | "link"
  | "outline"
  | "ghost";
type Size = "small" | "medium" | "large";

interface BaseButtonProps {
  variant?: Variant;
  size?: Size;
  loading?: boolean;
  disabled?: boolean;
  iconOnly?: boolean;
  ariaLabel?: string;
  iconLeft?: React.ReactNode;
  iconRight?: React.ReactNode;
  icon?: IconName;
  iconVariant?:
    | "default"
    | "primary"
    | "secondary"
    | "success"
    | "warning"
    | "danger"
    | "white";
  href?: string;
  onClick?: MouseEventHandler<HTMLButtonElement> | MouseEventHandler<HTMLAnchorElement>;
}

export type ButtonAsButtonProps = BaseButtonProps &
  Omit<ButtonHTMLAttributes<HTMLButtonElement>, "onClick">;
export type ButtonAsAnchorProps = BaseButtonProps &
  Omit<AnchorHTMLAttributes<HTMLAnchorElement>, "onClick">;
export type ButtonProps = ButtonAsButtonProps | ButtonAsAnchorProps;

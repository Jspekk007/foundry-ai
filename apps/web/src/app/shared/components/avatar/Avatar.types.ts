import { MessageRole } from "@/app/features/chat/types/chat";
import type { HTMLAttributes } from "react";

export type AvatarSize = "xs" | "sm" | "md" | "lg" | "xl";
export interface AvatarProps extends HTMLAttributes<HTMLDivElement> {
  src?: string;
  alt?: string;
  name?: string;
  role?: MessageRole;
  size?: AvatarSize;
}

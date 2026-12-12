import * as React from "react";
import { cn } from "@/lib/utils";

const tones = {
  neutral: "bg-elevated text-primary",
  /** Mauve secondary highlight / tag. */
  accent: "bg-accent-alt/15 text-primary",
  /** Health/validation success — status-ok reserved for system state. */
  ok: "bg-ok/15 text-primary",
  warn: "bg-warn/15 text-primary",
  err: "bg-err/15 text-primary",
} as const;

export interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  tone?: keyof typeof tones;
}

/** Nocturne badge — 9999px pill, tinted semantic tone. */
export function Badge({ tone = "neutral", className, ...props }: BadgeProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-medium",
        tones[tone],
        className,
      )}
      {...props}
    />
  );
}

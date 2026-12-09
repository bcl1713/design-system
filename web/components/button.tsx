import * as React from "react";
import { cn } from "@/lib/utils";

const variants = {
  /** Primary action — sapphire accent. */
  primary: "bg-accent text-canvas hover:opacity-90",
  /** Secondary action — elevated surface, hairline border. */
  secondary: "border border-border bg-elevated text-primary hover:bg-elevated/70",
  /** Low-emphasis action. */
  ghost: "text-muted hover:bg-elevated hover:text-primary",
  /** Destructive/validation-failure action — status-err reserved for this. */
  danger: "bg-err text-canvas hover:opacity-90",
} as const;

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: keyof typeof variants;
}

/** Nocturne button — 6px control rounding, compact padding, semantic tokens only. */
export function Button({ variant = "primary", className, type = "button", ...props }: ButtonProps) {
  return (
    <button
      type={type}
      className={cn(
        "inline-flex items-center justify-center gap-2 rounded-control px-3 py-1.5 text-sm font-medium transition-colors",
        "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent",
        "disabled:pointer-events-none disabled:opacity-50",
        variants[variant],
        className,
      )}
      {...props}
    />
  );
}

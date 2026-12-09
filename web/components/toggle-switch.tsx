import * as React from "react";
import { cn } from "@/lib/utils";

export interface ToggleSwitchProps
  extends Omit<React.InputHTMLAttributes<HTMLInputElement>, "type"> {
  label?: React.ReactNode;
}

/**
 * Nocturne sliding toggle — elevated track slides to accent when checked.
 * Knob uses surface token so it stays visible in both themes.
 */
export function ToggleSwitch({ label, className, ...props }: ToggleSwitchProps) {
  return (
    <label
      className={cn(
        "inline-flex cursor-pointer items-center gap-2 text-sm text-primary",
        className,
      )}
    >
      <input type="checkbox" className="peer sr-only" {...props} />
      <span
        aria-hidden="true"
        className={cn(
          "relative h-5 w-9 shrink-0 rounded-full border border-border bg-elevated transition-colors",
          "peer-checked:border-transparent peer-checked:bg-accent",
          "peer-focus-visible:outline-2 peer-focus-visible:outline-offset-2 peer-focus-visible:outline-accent",
          "after:absolute after:left-0.5 after:top-1/2 after:h-4 after:w-4 after:-translate-y-1/2 after:rounded-full",
          "after:bg-surface after:transition-transform peer-checked:after:translate-x-4",
        )}
      />
      {label ? <span>{label}</span> : null}
    </label>
  );
}

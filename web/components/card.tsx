import * as React from "react";
import { cn } from "@/lib/utils";

/**
 * Nocturne card — 10px rounding, 1px hairline border, dense 12–16px padding.
 * Semantic tokens only; requires @bcl/design-system/web/theme.css.
 */
export function Card({ className, ...props }: React.HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={cn(
        "rounded-card border border-border bg-surface p-3 text-primary sm:p-4",
        className,
      )}
      {...props}
    />
  );
}

import * as React from "react";
import { cn } from "@/lib/utils";

/**
 * Nocturne dense table — scannable rows, hairline borders, tabular numerals.
 * Pair with <thead>/<tbody>/<tr>/<td> using the exported cell helpers.
 */
export function DenseTable({ className, ...props }: React.TableHTMLAttributes<HTMLTableElement>) {
  return (
    <div className="overflow-x-auto rounded-card border border-border">
      <table
        className={cn(
          "w-full border-collapse bg-surface text-sm text-primary tabular-nums",
          className,
        )}
        {...props}
      />
    </div>
  );
}

export function DenseRow({ className, ...props }: React.HTMLAttributes<HTMLTableRowElement>) {
  return (
    <tr
      className={cn(
        "border-b border-border transition-colors last:border-b-0 hover:bg-elevated/50",
        className,
      )}
      {...props}
    />
  );
}

export function DenseHeadCell({ className, ...props }: React.ThHTMLAttributes<HTMLTableCellElement>) {
  return (
    <th
      className={cn(
        "border-b border-border bg-elevated px-3 py-2 text-left text-xs font-medium uppercase tracking-wide text-muted",
        className,
      )}
      {...props}
    />
  );
}

export function DenseCell({ className, ...props }: React.TdHTMLAttributes<HTMLTableCellElement>) {
  return (
    <td
      className={cn("px-3 py-2 align-top text-primary", className)}
      {...props}
    />
  );
}

/** Monospace cell for metrics, timestamps, IPs, logs (DESIGN.md section 2). */
export function DenseMonoCell({ className, ...props }: React.TdHTMLAttributes<HTMLTableCellElement>) {
  return (
    <DenseCell
      className={cn("font-mono text-[13px] text-muted", className)}
      {...props}
    />
  );
}

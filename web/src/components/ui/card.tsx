import * as React from "react";
import { cn } from "@/lib/utils";

export function Card({ className, ...props }: React.ComponentProps<"div">) {
  return (
    <div className={cn("bg-card text-card-foreground rounded-xl border", className)} {...props} />
  );
}

export function CardHeader({
  title,
  action,
  className,
}: {
  title: string;
  action?: React.ReactNode;
  className?: string;
}) {
  return (
    <div
      className={cn(
        "flex min-h-14 items-center justify-between gap-3 border-b px-5 py-2",
        className,
      )}
    >
      <h2 className="font-semibold">{title}</h2>
      {action}
    </div>
  );
}

export function Badge({
  tone = "neutral",
  className,
  ...props
}: React.ComponentProps<"span"> & { tone?: "neutral" | "red" | "green" | "amber" }) {
  const tones = {
    neutral: "text-muted-foreground border-border",
    red: "text-destructive border-destructive/40",
    green: "text-success border-success/40",
    amber: "text-warning border-warning/40",
  };
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-md border px-2 py-0.5 text-xs font-medium whitespace-nowrap",
        tones[tone],
        className,
      )}
      {...props}
    />
  );
}

export function Skeleton({ className }: { className?: string }) {
  return <div aria-hidden="true" className={cn("bg-muted animate-pulse rounded-lg", className)} />;
}

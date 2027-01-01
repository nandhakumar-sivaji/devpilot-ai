import { cn } from "@/lib/utils";

export function Logo({ className }: { className?: string }) {
  return (
    <span className={cn("inline-flex items-center gap-2.5 font-semibold", className)}>
      <svg viewBox="0 0 32 32" aria-hidden="true" className="size-8 shrink-0">
        <rect width="32" height="32" rx="7" fill="#0d0c0c" stroke="var(--border)" />
        <path d="M8 7h6l10 9-10 9H8l10-9z" fill="#e3273a" />
        <path d="M8 13l4 3-4 3z" fill="#fff" />
      </svg>
      <span className="whitespace-nowrap">DevPilot AI</span>
    </span>
  );
}

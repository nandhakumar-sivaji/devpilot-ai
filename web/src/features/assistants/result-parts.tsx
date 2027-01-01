"use client";

import { Check, Copy } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Badge, Card, CardHeader } from "@/components/ui/card";
import type { Severity } from "@/types/agents";

/** "one_to_many" becomes "One to many". */
export function words(value: string): string {
  const text = value.replaceAll("_", " ");
  return text.charAt(0).toUpperCase() + text.slice(1);
}

export function Section({
  title,
  empty,
  action,
  children,
}: {
  title: string;
  empty?: boolean;
  action?: React.ReactNode;
  children: React.ReactNode;
}) {
  if (empty) return null;
  return (
    <Card>
      <CardHeader title={title} action={action} />
      {children}
    </Card>
  );
}

export function Bullets({ items, ordered }: { items: string[]; ordered?: boolean }) {
  const List = ordered ? "ol" : "ul";
  return (
    <List
      className={`marker:text-accent-text space-y-2 py-5 pr-5 pl-10 ${ordered ? "list-decimal" : "list-disc"}`}
    >
      {items.map((item, index) => (
        <li key={index} className="pl-1">
          {item}
        </li>
      ))}
    </List>
  );
}

export function Rows({ children }: { children: React.ReactNode }) {
  return <ul className="divide-y">{children}</ul>;
}

export function Row({
  title,
  badge,
  children,
}: {
  title: string;
  badge?: React.ReactNode;
  children?: React.ReactNode;
}) {
  return (
    <li className="space-y-2 px-5 py-4">
      <div className="flex items-start justify-between gap-3">
        <h3 className="font-semibold">{title}</h3>
        {badge}
      </div>
      {children}
    </li>
  );
}

const tones = {
  critical: "red",
  high: "red",
  medium: "amber",
  low: "neutral",
  info: "neutral",
} as const;

export function SeverityBadge({ severity }: { severity: Severity }) {
  return <Badge tone={tones[severity]}>{words(severity)}</Badge>;
}

export function CopyButton({ text, label = "Copy" }: { text: string; label?: string }) {
  const [copied, setCopied] = useState(false);
  return (
    <Button
      variant="outline"
      size="sm"
      onClick={async () => {
        try {
          await navigator.clipboard.writeText(text);
          setCopied(true);
          setTimeout(() => setCopied(false), 2000);
        } catch {
          toast.error("The browser did not allow copying. Select the text and copy it.");
        }
      }}
    >
      {copied ? <Check /> : <Copy />} {copied ? "Copied" : label}
    </Button>
  );
}

export function CodeBlock({ code, label }: { code: string; label: string }) {
  return (
    <div className="bg-background overflow-hidden rounded-lg border">
      <div className="flex items-center justify-between gap-3 border-b px-3 py-1.5">
        <span className="text-muted-foreground truncate font-mono text-xs">{label}</span>
        <CopyButton text={code} />
      </div>
      <pre
        tabIndex={0}
        aria-label={label}
        className="max-h-[32rem] overflow-auto p-4 text-[13px] leading-relaxed"
      >
        <code>{code}</code>
      </pre>
    </div>
  );
}

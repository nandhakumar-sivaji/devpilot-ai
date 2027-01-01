"use client";

import { X } from "lucide-react";
import { Dialog as Primitive } from "radix-ui";
import * as React from "react";
import { cn } from "@/lib/utils";

export const Dialog = Primitive.Root;
export const DialogTrigger = Primitive.Trigger;
export const DialogClose = Primitive.Close;

export function DialogContent({
  title,
  description,
  side,
  className,
  children,
}: {
  title: string;
  description?: string;
  side?: "left";
  className?: string;
  children: React.ReactNode;
}) {
  return (
    <Primitive.Portal>
      <Primitive.Overlay className="fixed inset-0 z-50 bg-black/70" />
      <Primitive.Content
        aria-describedby={description ? undefined : ""}
        className={cn(
          "bg-card fixed z-50 border p-6",
          side === "left"
            ? "inset-y-0 left-0 w-72 overflow-y-auto border-y-0 border-l-0"
            : "top-1/2 left-1/2 max-h-[90dvh] w-[calc(100%-2rem)] max-w-lg -translate-x-1/2 -translate-y-1/2 overflow-y-auto rounded-xl",
          className,
        )}
      >
        <div className="mb-5 flex items-start justify-between gap-4">
          <div>
            <Primitive.Title className="text-lg font-semibold">{title}</Primitive.Title>
            {description && (
              <Primitive.Description className="text-muted-foreground mt-1 text-sm">
                {description}
              </Primitive.Description>
            )}
          </div>
          <Primitive.Close aria-label="Close" className="hover:bg-muted -mt-1 -mr-2 rounded-lg p-2">
            <X className="size-4" />
          </Primitive.Close>
        </div>
        {children}
      </Primitive.Content>
    </Primitive.Portal>
  );
}

"use client";

import { DropdownMenu as Primitive } from "radix-ui";
import * as React from "react";
import { cn } from "@/lib/utils";

export const Dropdown = Primitive.Root;
export const DropdownTrigger = Primitive.Trigger;

export function DropdownContent({
  className,
  ...props
}: React.ComponentProps<typeof Primitive.Content>) {
  return (
    <Primitive.Portal>
      <Primitive.Content
        sideOffset={8}
        align="end"
        className={cn("bg-card z-50 min-w-56 rounded-lg border p-1.5 text-sm shadow-xl", className)}
        {...props}
      />
    </Primitive.Portal>
  );
}

export function DropdownItem({ className, ...props }: React.ComponentProps<typeof Primitive.Item>) {
  return (
    <Primitive.Item
      className={cn(
        "data-highlighted:bg-muted flex cursor-pointer items-center gap-2.5 rounded-md px-2.5 py-2 outline-none [&_svg]:size-4",
        className,
      )}
      {...props}
    />
  );
}

export function DropdownLabel({
  className,
  ...props
}: React.ComponentProps<typeof Primitive.Label>) {
  return (
    <Primitive.Label
      className={cn("text-muted-foreground px-2.5 py-1.5 text-xs", className)}
      {...props}
    />
  );
}

export function DropdownSeparator() {
  return <Primitive.Separator className="bg-border -mx-1.5 my-1.5 h-px" />;
}

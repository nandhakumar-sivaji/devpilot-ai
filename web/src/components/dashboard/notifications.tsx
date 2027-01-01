"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bell } from "lucide-react";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import {
  Dropdown,
  DropdownContent,
  DropdownItem,
  DropdownLabel,
  DropdownTrigger,
} from "@/components/ui/dropdown";
import { timeAgo } from "@/lib/utils";
import { api } from "@/services/api";
import type { Notification, Page } from "@/types/api";

export function Notifications() {
  const client = useQueryClient();
  const { data } = useQuery({
    queryKey: ["notifications"],
    queryFn: () => api<Page<Notification>>("/notifications?page_size=10"),
    refetchInterval: 60_000,
  });
  const read = useMutation({
    mutationFn: () => api("/notifications/read", { method: "POST" }),
    onSuccess: () => client.invalidateQueries({ queryKey: ["notifications"] }),
  });
  const unread = data?.items.filter((n) => !n.read_at).length ?? 0;
  return (
    <Dropdown onOpenChange={(open) => !open && unread > 0 && read.mutate()}>
      <DropdownTrigger asChild>
        <Button
          variant="ghost"
          size="icon"
          aria-label={unread ? `Notifications, ${unread} unread` : "Notifications"}
          className="relative"
        >
          <Bell />
          {unread > 0 && <span className="bg-primary absolute top-2 right-2 size-2 rounded-full" />}
        </Button>
      </DropdownTrigger>
      <DropdownContent className="max-h-96 w-80 overflow-y-auto">
        <DropdownLabel>Notifications</DropdownLabel>
        {data?.items.length ? (
          data.items.map((n) => (
            <DropdownItem key={n.id} asChild>
              <Link href={n.link ?? "/dashboard"} className="flex-col !items-start !gap-0.5">
                <span className={n.read_at ? "" : "font-semibold"}>{n.title}</span>
                {n.body && <span className="text-muted-foreground text-xs">{n.body}</span>}
                <span className="text-muted-foreground text-xs">{timeAgo(n.created_at)}</span>
              </Link>
            </DropdownItem>
          ))
        ) : (
          <p className="text-muted-foreground px-2.5 py-3">You have no notifications.</p>
        )}
      </DropdownContent>
    </Dropdown>
  );
}

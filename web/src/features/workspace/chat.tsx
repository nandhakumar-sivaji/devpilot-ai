"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { MessageSquarePlus, SendHorizontal, Trash2 } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import { PageHeader } from "@/components/dashboard/shell";
import { ConfirmDialog } from "@/components/shared/confirm-dialog";
import { Loader } from "@/components/shared/loader";
import { ErrorState } from "@/components/shared/states";
import { Button } from "@/components/ui/button";
import { Card, CardHeader, Skeleton } from "@/components/ui/card";
import { Select, Textarea } from "@/components/ui/form";
import { Availability } from "@/features/assistants/availability";
import { useSession } from "@/features/auth/session";
import { cn, timeAgo } from "@/lib/utils";
import { api, errorMessage } from "@/services/api";
import type { ChatMessage, Conversation, ConversationRow } from "@/types/agents";
import type { AgentRun, Page, Project } from "@/types/api";

const LINK = /\n*\[([^\]]+)\]\((\/dashboard\/[a-z-]+\/[0-9a-f-]+)\)\s*$/;

/** Splits off the link to the saved result that ends an answer. */
export function splitAnswer(content: string): { text: string; link?: [string, string] } {
  const match = LINK.exec(content);
  return match
    ? { text: content.slice(0, match.index), link: [match[1], match[2]] }
    : { text: content };
}

function Bubble({ message }: { message: ChatMessage }) {
  const mine = message.role === "user";
  const { text, link } = mine
    ? { text: message.content, link: undefined }
    : splitAnswer(message.content);
  return (
    <li className={cn("page-enter flex", mine && "justify-end")}>
      <div
        className={cn(
          "max-w-[85%] space-y-3 rounded-xl px-4 py-3",
          mine ? "bg-primary text-primary-foreground" : "bg-muted",
        )}
      >
        <span className="sr-only">{mine ? "You:" : "DevPilot AI:"}</span>
        <p className="[overflow-wrap:anywhere] whitespace-pre-wrap">{text}</p>
        {link && (
          <Button asChild size="sm">
            <Link href={link[1]}>{link[0]}</Link>
          </Button>
        )}
      </div>
    </li>
  );
}

const starters = [
  "Create requirements for a customer management system with search and PostgreSQL.",
  "Design an architecture for an online booking system for 12 clinics.",
  "What can you help me with?",
];

export function WorkspaceChat({ id }: { id?: string }) {
  const { can } = useSession();
  const client = useQueryClient();
  const router = useRouter();
  const [text, setText] = useState("");
  const [projectId, setProjectId] = useState("");
  const end = useRef<HTMLDivElement>(null);

  const conversations = useQuery({
    queryKey: ["conversations"],
    queryFn: () => api<Page<ConversationRow>>("/conversations?page_size=50"),
  });
  const projects = useQuery({
    queryKey: ["projects", "choices"],
    queryFn: () => api<Page<Project>>("/projects?status=active&page_size=100"),
    enabled: !id,
  });
  const chat = useQuery({
    queryKey: ["conversations", id],
    queryFn: () => api<Conversation>(`/conversations/${id}`),
    enabled: Boolean(id),
    refetchInterval: ({ state }) =>
      ["queued", "running"].includes(state.data?.run?.status ?? "") ? 1500 : false,
  });
  const run = chat.data?.run;
  const busy = run?.status === "queued" || run?.status === "running";
  const count = chat.data?.messages.length ?? 0;

  useEffect(() => {
    if (count > 1) end.current?.scrollIntoView({ block: "nearest" });
  }, [count, busy]);

  const store = (conversation: Conversation) => {
    client.setQueryData(["conversations", conversation.id], conversation);
    void client.invalidateQueries({ queryKey: ["conversations"], exact: true });
    void client.invalidateQueries({ queryKey: ["overview"] });
  };
  const send = useMutation({
    mutationFn: (message: string) =>
      id
        ? api<Conversation>(`/conversations/${id}/messages`, { method: "POST", body: { message } })
        : api<Conversation>("/conversations", {
            method: "POST",
            body: { message, project_id: projectId || null },
          }),
    onSuccess: (conversation) => {
      store(conversation);
      setText("");
      if (!id) router.push(`/dashboard/workspace/${conversation.id}`);
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  const retry = useMutation({
    mutationFn: () => api<AgentRun>(`/agents/runs/${run?.id}/retry`, { method: "POST" }),
    onSuccess: () => chat.refetch(),
    onError: (e) => toast.error(errorMessage(e)),
  });
  const submit = () => {
    if (text.trim() && !busy && !send.isPending) send.mutate(text.trim());
  };

  return (
    <>
      <PageHeader
        title="AI Workspace"
        description="Write what you need. The coordinator picks the right assistant and saves its result."
      >
        {id && (
          <Button asChild variant="outline">
            <Link href="/dashboard/workspace">
              <MessageSquarePlus /> New Conversation
            </Link>
          </Button>
        )}
      </PageHeader>
      <Availability />
      <div className="grid items-start gap-6 lg:grid-cols-[1fr_18rem]">
        <Card>
          <CardHeader
            title={id ? (chat.data?.title ?? "Conversation") : "New conversation"}
            className="[&_h2]:truncate"
            action={
              id &&
              chat.data && (
                <ConfirmDialog
                  trigger={
                    <Button variant="ghost" size="icon" aria-label="Delete this conversation">
                      <Trash2 />
                    </Button>
                  }
                  title="Delete this conversation?"
                  description="Its messages are deleted. Results that were saved from it stay."
                  confirm="Delete Conversation"
                  onConfirm={async () => {
                    await api(`/conversations/${id}`, { method: "DELETE" });
                    client.removeQueries({ queryKey: ["conversations", id] });
                    void client.invalidateQueries({ queryKey: ["conversations"], exact: true });
                    router.replace("/dashboard/workspace");
                  }}
                />
              )
            }
          />
          <div className="min-h-72 p-5">
            {chat.error ? (
              <ErrorState error={chat.error} onRetry={() => void chat.refetch()} />
            ) : id && !chat.data ? (
              <Skeleton className="h-48" />
            ) : id ? (
              <ul className="space-y-4" aria-live="polite">
                {chat.data?.messages.map((m) => (
                  <Bubble key={m.id} message={m} />
                ))}
              </ul>
            ) : (
              <div className="space-y-3">
                <p className="text-muted-foreground">Start with one of these, or write your own.</p>
                {starters.map((s) => (
                  <button
                    key={s}
                    type="button"
                    className="hover:border-primary block w-full rounded-lg border px-4 py-3 text-left transition-colors"
                    onClick={() => setText(s)}
                  >
                    {s}
                  </button>
                ))}
              </div>
            )}
            {busy && <Loader label="The agents are working" />}
            {run?.status === "failed" && (
              <div role="alert" className="mt-4 space-y-3 rounded-lg border p-4">
                <p className="text-destructive font-medium">{run.error}</p>
                <Button size="sm" disabled={retry.isPending} onClick={() => retry.mutate()}>
                  Try Again
                </Button>
              </div>
            )}
            <div ref={end} />
          </div>
          {can("member") ? (
            <form
              method="post"
              className="space-y-3 border-t p-5"
              onSubmit={(e) => {
                e.preventDefault();
                submit();
              }}
            >
              {!id && (
                <Select
                  aria-label="Project"
                  value={projectId}
                  onChange={(e) => setProjectId(e.target.value)}
                >
                  <option value="">No project context</option>
                  {projects.data?.items.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.name}
                    </option>
                  ))}
                </Select>
              )}
              <Textarea
                aria-label="Message"
                placeholder="Describe a feature, or paste code, an error or a log"
                rows={3}
                maxLength={20_000}
                value={text}
                onChange={(e) => setText(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) submit();
                }}
              />
              <div className="flex items-center justify-between gap-3">
                <p className="text-muted-foreground text-sm">Ctrl + Enter sends</p>
                <Button type="submit" disabled={!text.trim() || busy || send.isPending}>
                  <SendHorizontal /> Send
                </Button>
              </div>
            </form>
          ) : (
            <p className="text-muted-foreground border-t p-5">
              Your role in this workspace cannot start runs.
            </p>
          )}
        </Card>
        <Card>
          <CardHeader title="Your conversations" />
          {!conversations.data ? (
            <Skeleton className="m-5 h-24" />
          ) : conversations.data.items.length === 0 ? (
            <p className="text-muted-foreground p-5 text-sm">
              Your conversations appear here. Only you can read them.
            </p>
          ) : (
            <ul className="max-h-[32rem] divide-y overflow-y-auto">
              {conversations.data.items.map((c) => (
                <li key={c.id}>
                  <Link
                    href={`/dashboard/workspace/${c.id}`}
                    aria-current={c.id === id ? "page" : undefined}
                    className="hover:bg-muted aria-[current=page]:bg-muted block px-5 py-3"
                  >
                    <span className="block truncate text-sm font-medium">{c.title}</span>
                    <span className="text-muted-foreground text-xs">{timeAgo(c.updated_at)}</span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>
    </>
  );
}

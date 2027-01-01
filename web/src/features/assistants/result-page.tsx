"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ShieldAlert } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { toast } from "sonner";
import { PageHeader } from "@/components/dashboard/shell";
import { ConfirmDialog } from "@/components/shared/confirm-dialog";
import { ErrorState } from "@/components/shared/states";
import { Button } from "@/components/ui/button";
import { Badge, Card, CardHeader, Skeleton } from "@/components/ui/card";
import { useSession } from "@/features/auth/session";
import { api, errorMessage } from "@/services/api";
import type {
  AgentKey,
  ArchitectureResult,
  Artifact,
  BugsResult,
  CodeReviewResult,
  DevopsResult,
  RequirementsResult,
  TestingResult,
} from "@/types/agents";
import { assistants } from "./config";
import { ResultEditor } from "./result-editor";
import { toMarkdown } from "./result-json";
import { CodeBlock, CopyButton, words } from "./result-parts";
import { useAgents } from "./use-agents";
import {
  ArchitectureView,
  BugsView,
  CodeReviewView,
  DevopsView,
  RequirementsView,
  TestingView,
} from "./views";

function ResultView({ agent, item }: { agent: AgentKey; item: Artifact }) {
  // The API validates every result against the schema of its agent.
  const result: unknown = item.result;
  switch (agent) {
    case "requirements":
      return <RequirementsView result={result as RequirementsResult} />;
    case "architecture":
      return <ArchitectureView item={item as unknown as Artifact<ArchitectureResult>} />;
    case "code_review":
      return <CodeReviewView item={item as unknown as Artifact<CodeReviewResult>} />;
    case "testing":
      return <TestingView result={result as TestingResult} />;
    case "bugs":
      return <BugsView result={result as BugsResult} />;
    case "devops":
      return <DevopsView result={result as DevopsResult} />;
  }
}

function SubmittedInput({ input }: { input: Record<string, unknown> }) {
  const parts = Object.entries(input).filter(
    ([key, value]) => key !== "repository_id" && (Array.isArray(value) ? value.length : value),
  );
  if (!parts.length) return null;
  return (
    <Card>
      <details>
        <summary className="cursor-pointer px-5 py-4 font-semibold">What was submitted</summary>
        <div className="space-y-4 border-t p-5">
          {parts.map(([key, value]) => (
            <CodeBlock
              key={key}
              label={words(key)}
              code={Array.isArray(value) ? value.join("\n") : String(value)}
            />
          ))}
        </div>
      </details>
    </Card>
  );
}

export function ResultPage({ agent, id }: { agent: AgentKey; id: string }) {
  const config = assistants[agent];
  const { me, can } = useSession();
  const client = useQueryClient();
  const router = useRouter();
  const agents = useAgents();
  const [draft, setDraft] = useState<Record<string, unknown> | null>(null);
  const {
    data: item,
    error,
    refetch,
  } = useQuery({
    queryKey: ["results", agent, id],
    queryFn: () => api<Artifact>(`/${config.path}/${id}`),
  });
  const save = useMutation({
    mutationFn: (result: Record<string, unknown>) =>
      api<Artifact>(`/${config.path}/${id}`, { method: "PATCH", body: { result } }),
    onSuccess: (saved) => {
      client.setQueryData(["results", agent, id], saved);
      void client.invalidateQueries({ queryKey: ["results", agent] });
      void client.invalidateQueries({ queryKey: ["overview"] });
      setDraft(null);
      toast.success("Result saved");
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  if (error) return <ErrorState error={error} onRetry={() => void refetch()} />;
  if (!item) return <Skeleton className="h-96" />;
  const schema = agents.data?.agents.find((a) => a.key === agent)?.result_schema;

  if (draft && schema)
    return (
      <form
        method="post"
        onSubmit={(e) => {
          e.preventDefault();
          save.mutate(draft);
        }}
      >
        <PageHeader title="Edit result">
          <Button variant="outline" onClick={() => setDraft(null)}>
            Cancel
          </Button>
          <Button type="submit" disabled={save.isPending}>
            {save.isPending ? "Saving…" : "Save Changes"}
          </Button>
        </PageHeader>
        <Card className="p-5">
          <ResultEditor
            schema={schema}
            root={schema}
            name="result"
            value={draft}
            onChange={(next) => setDraft(next as Record<string, unknown>)}
          />
        </Card>
      </form>
    );

  return (
    <>
      <PageHeader title={item.title}>
        <CopyButton text={toMarkdown(item.result)} label="Copy as Markdown" />
        {can("member") && (
          <Button
            variant="outline"
            size="sm"
            disabled={!schema}
            onClick={() => setDraft(item.result)}
          >
            Edit
          </Button>
        )}
        {can("member") && (item.created_by === me.user.id || can("admin")) && (
          <ConfirmDialog
            trigger={
              <Button variant="destructive" size="sm">
                Delete
              </Button>
            }
            title={`Delete ${item.title}?`}
            description="This deletes the saved result for everyone in the workspace. You cannot undo this."
            confirm="Delete Result"
            onConfirm={async () => {
              await api(`/${config.path}/${id}`, { method: "DELETE" });
              client.removeQueries({ queryKey: ["results", agent, id] });
              void client.invalidateQueries({ queryKey: ["overview"] });
              toast.success("Result deleted");
              router.replace(config.page);
            }}
          />
        )}
      </PageHeader>
      <div className="space-y-6">
        <Card>
          <CardHeader title="Summary" action={item.is_sample && <Badge>Sample</Badge>} />
          <div className="space-y-4 p-5">
            <p data-testid="result-summary">{String(item.result.summary ?? "")}</p>
            <p className="text-muted-foreground flex items-start gap-2 text-sm">
              <ShieldAlert className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
              {config.caution}
            </p>
          </div>
        </Card>
        <ResultView agent={agent} item={item} />
        <SubmittedInput input={item.input} />
        <p className="text-sm">
          <Link href={config.page} className="underline underline-offset-4">
            Back to {config.title}
          </Link>
          {item.agent_run_id && (
            <>
              {" or "}
              <Link
                href={`/dashboard/history/${item.agent_run_id}`}
                className="underline underline-offset-4"
              >
                see how the agent worked
              </Link>
            </>
          )}
        </p>
      </div>
    </>
  );
}

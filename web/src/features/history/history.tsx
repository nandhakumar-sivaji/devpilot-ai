"use client";

import { keepPreviousData, useMutation, useQuery } from "@tanstack/react-query";
import { History } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { toast } from "sonner";
import { RunList, RunStatusBadge } from "@/components/dashboard/run-list";
import { PageHeader } from "@/components/dashboard/shell";
import { Pagination } from "@/components/shared/pagination";
import { EmptyState, ErrorState } from "@/components/shared/states";
import { Button } from "@/components/ui/button";
import { Card, CardHeader, Skeleton } from "@/components/ui/card";
import { Select } from "@/components/ui/form";
import { StepList } from "@/features/assistants/run-progress";
import { useRun } from "@/features/assistants/use-agents";
import { useSession } from "@/features/auth/session";
import { agentNames } from "@/lib/navigation";
import { api, errorMessage } from "@/services/api";
import type { AgentRun, Page } from "@/types/api";

export function HistoryPage() {
  const [agent, setAgent] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const params = new URLSearchParams({ page: String(page) });
  if (agent) params.set("agent", agent);
  if (status) params.set("status", status);
  const { data, error, refetch } = useQuery({
    queryKey: ["runs", params.toString()],
    queryFn: () => api<Page<AgentRun>>(`/agents/runs?${params}`),
    placeholderData: keepPreviousData,
  });
  return (
    <>
      <PageHeader
        title="Agent history"
        description="Every run in this workspace, including the ones that failed."
      />
      <div className="mb-5 flex flex-wrap gap-3">
        <Select
          aria-label="Assistant"
          className="w-56"
          value={agent}
          onChange={(e) => {
            setAgent(e.target.value);
            setPage(1);
          }}
        >
          <option value="">All assistants</option>
          {Object.entries(agentNames).map(([key, name]) => (
            <option key={key} value={key}>
              {name}
            </option>
          ))}
        </Select>
        <Select
          aria-label="Status"
          className="w-44"
          value={status}
          onChange={(e) => {
            setStatus(e.target.value);
            setPage(1);
          }}
        >
          <option value="">Any status</option>
          <option value="succeeded">Succeeded</option>
          <option value="failed">Failed</option>
          <option value="running">Running</option>
          <option value="queued">Queued</option>
        </Select>
      </div>
      {error ? (
        <ErrorState error={error} onRetry={() => void refetch()} />
      ) : !data ? (
        <Skeleton className="h-64" />
      ) : (
        <Card>
          {data.items.length ? (
            <RunList runs={data.items} />
          ) : (
            <EmptyState icon={History} title="No runs to show">
              {agent || status
                ? "Change the filter to see more."
                : "Runs appear here after you use an assistant."}
            </EmptyState>
          )}
        </Card>
      )}
      {data && (
        <Pagination page={page} pageSize={data.page_size} total={data.total} onChange={setPage} />
      )}
    </>
  );
}

export function RunPage({ id }: { id: string }) {
  const { can } = useSession();
  const router = useRouter();
  const { data: run, error, refetch } = useRun(id);
  const retry = useMutation({
    mutationFn: () => api<AgentRun>(`/agents/runs/${id}/retry`, { method: "POST" }),
    onSuccess: (next) => router.push(`/dashboard/history/${next.id}`),
    onError: (e) => toast.error(errorMessage(e)),
  });
  if (error) return <ErrorState error={error} onRetry={() => void refetch()} />;
  if (!run) return <Skeleton className="h-72" />;
  const seconds =
    run.started_at && run.finished_at
      ? ((Date.parse(run.finished_at) - Date.parse(run.started_at)) / 1000).toFixed(1)
      : null;
  const facts: [string, string][] = [
    ["Assistant", agentNames[run.agent] ?? run.agent],
    ["Started", new Date(run.created_at).toLocaleString("en")],
    ["Duration", seconds ? `${seconds} seconds` : "Not finished"],
    ["Model", run.model ?? "None"],
    ["Tokens", `${run.input_tokens} in, ${run.output_tokens} out`],
  ];
  return (
    <>
      <PageHeader title={run.title}>
        {run.link && (
          <Button asChild>
            <Link href={run.link}>Open Result</Link>
          </Button>
        )}
        {run.status === "failed" && can("member") && (
          <Button disabled={retry.isPending} onClick={() => retry.mutate()}>
            Run Again
          </Button>
        )}
      </PageHeader>
      <Card className="mb-6">
        <CardHeader title="Run" action={<RunStatusBadge status={run.status} />} />
        <dl className="grid gap-4 p-5 sm:grid-cols-2 lg:grid-cols-3">
          {facts.map(([name, value]) => (
            <div key={name}>
              <dt className="text-muted-foreground text-sm">{name}</dt>
              <dd className="font-medium">{value}</dd>
            </div>
          ))}
        </dl>
        {run.error && (
          <p role="alert" className="text-destructive border-t p-5">
            {run.error}
          </p>
        )}
      </Card>
      {run.steps.length > 0 && (
        <Card>
          <CardHeader title="Steps" />
          <StepList steps={run.steps} />
        </Card>
      )}
    </>
  );
}

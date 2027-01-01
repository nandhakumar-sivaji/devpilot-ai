"use client";

import { keepPreviousData, useQuery, useQueryClient } from "@tanstack/react-query";
import { FileText } from "lucide-react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import { PageHeader } from "@/components/dashboard/shell";
import { Pagination } from "@/components/shared/pagination";
import { EmptyState, ErrorState } from "@/components/shared/states";
import { Badge, Card, CardHeader, Skeleton } from "@/components/ui/card";
import { Input } from "@/components/ui/form";
import { useSession } from "@/features/auth/session";
import { useDebounced } from "@/hooks/use-debounced";
import { timeAgo } from "@/lib/utils";
import { api } from "@/services/api";
import type { AgentKey, ArtifactRow } from "@/types/agents";
import type { Page } from "@/types/api";
import { AssistantForm, emptyValues } from "./assistant-form";
import { Availability } from "./availability";
import { assistants } from "./config";
import { RunProgress } from "./run-progress";
import { useRun } from "./use-agents";

function SavedResults({ agent }: { agent: AgentKey }) {
  const config = assistants[agent];
  const [text, setText] = useState("");
  const [page, setPage] = useState(1);
  const q = useDebounced(text.trim());
  const params = new URLSearchParams({ page: String(page), page_size: "10" });
  if (q) params.set("q", q);
  const { data, error, refetch } = useQuery({
    queryKey: ["results", agent, params.toString()],
    queryFn: () => api<Page<ArtifactRow>>(`/${config.path}?${params}`),
    placeholderData: keepPreviousData,
  });
  if (error) return <ErrorState error={error} onRetry={() => void refetch()} />;
  return (
    <Card>
      <CardHeader title="Saved results" />
      {data && (data.total > 0 || q) && (
        <div className="border-b p-4">
          <Input
            type="search"
            aria-label="Filter saved results"
            placeholder="Filter by title"
            value={text}
            onChange={(e) => {
              setText(e.target.value);
              setPage(1);
            }}
          />
        </div>
      )}
      {!data ? (
        <Skeleton className="m-5 h-24" />
      ) : data.items.length === 0 ? (
        <EmptyState icon={FileText} title={q ? "No matching results" : "Nothing saved yet"}>
          {q ? "Change the filter to see more." : "Each finished run is saved here."}
        </EmptyState>
      ) : (
        <ul className="divide-y">
          {data.items.map((row) => (
            <li key={row.id}>
              <Link
                href={`${config.page}/${row.id}`}
                className="hover:bg-muted flex items-center gap-3 px-5 py-3.5"
              >
                <span className="min-w-0 flex-1">
                  <span className="block truncate font-medium">{row.title}</span>
                  <span className="text-muted-foreground text-sm">{timeAgo(row.created_at)}</span>
                </span>
                {row.is_sample && <Badge>Sample</Badge>}
              </Link>
            </li>
          ))}
        </ul>
      )}
      {data && data.total > data.page_size && (
        <div className="px-5 pb-5">
          <Pagination page={page} pageSize={data.page_size} total={data.total} onChange={setPage} />
        </div>
      )}
    </Card>
  );
}

export function AssistantPage({ agent }: { agent: AgentKey }) {
  const config = assistants[agent];
  const { can } = useSession();
  const client = useQueryClient();
  const router = useRouter();
  const projectId = useSearchParams().get("project") ?? "";
  const [values, setValues] = useState(() => emptyValues(config, projectId));
  const [runId, setRunId] = useState<string | null>(null);
  const { data: run, error } = useRun(runId);
  const link = run?.status === "succeeded" ? run.link : null;

  useEffect(() => {
    if (!link) return;
    for (const key of ["results", "overview", "runs", "agents", "usage"])
      void client.invalidateQueries({ queryKey: [key] });
    router.push(link);
  }, [link, client, router]);

  return (
    <>
      <PageHeader title={config.title} description={config.description} />
      <Availability />
      <div className="grid items-start gap-6 xl:grid-cols-[1.6fr_1fr]">
        {!can("member") ? (
          <Card className="text-muted-foreground p-5">
            Your role in this workspace can read results. Ask an admin for the member role to start
            a run.
          </Card>
        ) : runId ? (
          <RunProgress run={run} error={error} onRetried={setRunId} onBack={() => setRunId(null)} />
        ) : (
          <Card>
            <AssistantForm
              config={config}
              values={values}
              onChange={setValues}
              onStarted={(started) => setRunId(started.id)}
            />
          </Card>
        )}
        <SavedResults agent={agent} />
      </div>
    </>
  );
}

"use client";

import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { FolderKanban, Plus } from "lucide-react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useState } from "react";
import { PageHeader } from "@/components/dashboard/shell";
import { Pagination } from "@/components/shared/pagination";
import { EmptyState, ErrorState } from "@/components/shared/states";
import { Button } from "@/components/ui/button";
import { Badge, Card, Skeleton } from "@/components/ui/card";
import { Dialog, DialogContent, DialogTrigger } from "@/components/ui/dialog";
import { Input, Select } from "@/components/ui/form";
import { useSession } from "@/features/auth/session";
import { useDebounced } from "@/hooks/use-debounced";
import { timeAgo } from "@/lib/utils";
import { api } from "@/services/api";
import type { Page, Project } from "@/types/api";
import { ProjectForm } from "./project-form";

export function ProjectsPage() {
  const { can } = useSession();
  const router = useRouter();
  const [creating, setCreating] = useState(useSearchParams().get("new") === "1");
  const [text, setText] = useState("");
  const [status, setStatus] = useState("active");
  const [page, setPage] = useState(1);
  const q = useDebounced(text.trim());
  const params = new URLSearchParams({ page: String(page), page_size: "12" });
  if (q) params.set("q", q);
  if (status) params.set("status", status);
  const { data, error, refetch } = useQuery({
    queryKey: ["projects", params.toString()],
    queryFn: () => api<Page<Project>>(`/projects?${params}`),
    placeholderData: keepPreviousData,
  });
  return (
    <>
      <PageHeader
        title="Projects"
        description="A project gives the assistants the context of your software."
      >
        {can("member") && (
          <Dialog open={creating} onOpenChange={setCreating}>
            <DialogTrigger asChild>
              <Button>
                <Plus /> New Project
              </Button>
            </DialogTrigger>
            <DialogContent title="New project">
              <ProjectForm onSaved={(p) => router.push(`/dashboard/projects/${p.id}`)} />
            </DialogContent>
          </Dialog>
        )}
      </PageHeader>
      <div className="mb-5 flex flex-wrap gap-3">
        <Input
          type="search"
          aria-label="Filter projects"
          placeholder="Filter by name or description"
          className="max-w-sm"
          value={text}
          onChange={(e) => {
            setText(e.target.value);
            setPage(1);
          }}
        />
        <Select
          aria-label="Status"
          className="w-40"
          value={status}
          onChange={(e) => {
            setStatus(e.target.value);
            setPage(1);
          }}
        >
          <option value="active">Active</option>
          <option value="archived">Archived</option>
          <option value="">All</option>
        </Select>
      </div>
      {error ? (
        <ErrorState error={error} onRetry={() => void refetch()} />
      ) : !data ? (
        <Skeleton className="h-64" />
      ) : data.items.length === 0 ? (
        <Card>
          <EmptyState
            icon={FolderKanban}
            title={q || status !== "active" ? "No matching projects" : "No projects yet"}
          >
            {q || status !== "active"
              ? "Change the filter to see more."
              : "Create one to give the assistants context."}
          </EmptyState>
        </Card>
      ) : (
        <Card>
          <ul className="divide-y">
            {data.items.map((p) => (
              <li key={p.id}>
                <Link
                  href={`/dashboard/projects/${p.id}`}
                  className="hover:bg-muted flex flex-wrap items-center gap-x-4 gap-y-2 px-5 py-4"
                >
                  <span className="min-w-0 flex-1 basis-64">
                    <span className="block truncate font-semibold">{p.name}</span>
                    <span className="text-muted-foreground block truncate text-sm">
                      {p.description || "No description"}
                    </span>
                  </span>
                  {p.is_sample && <Badge>Sample</Badge>}
                  {p.status === "archived" && <Badge tone="amber">Archived</Badge>}
                  <span className="text-muted-foreground text-sm">
                    Updated {timeAgo(p.updated_at)}
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </Card>
      )}
      {data && (
        <Pagination page={page} pageSize={data.page_size} total={data.total} onChange={setPage} />
      )}
    </>
  );
}

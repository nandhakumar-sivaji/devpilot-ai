"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ExternalLink, GitBranch, Plus, Trash2 } from "lucide-react";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { toast } from "sonner";
import { z } from "zod";
import { ConfirmDialog } from "@/components/shared/confirm-dialog";
import { Pagination } from "@/components/shared/pagination";
import { EmptyState, ErrorState } from "@/components/shared/states";
import { Button } from "@/components/ui/button";
import { Badge, Card, CardHeader, Skeleton } from "@/components/ui/card";
import { Dialog, DialogContent, DialogTrigger } from "@/components/ui/dialog";
import { Field, Input, Select } from "@/components/ui/form";
import { useSession } from "@/features/auth/session";
import { api, errorMessage } from "@/services/api";
import type { Page, Project, Repository } from "@/types/api";

const schema = z.object({
  full_name: z
    .string()
    .trim()
    .transform((v) => v.replace(/^https:\/\/github\.com\//i, "").replace(/(\.git)?\/?$/, ""))
    .pipe(
      z
        .string()
        .regex(/^[A-Za-z0-9-]+\/[A-Za-z0-9._-]+$/, "Enter owner/name or a github.com address."),
    ),
  default_branch: z
    .string()
    .trim()
    .regex(/^[\w./-]+$/, "Enter a branch name."),
  project_id: z.string(),
});

function AddRepository({ projectId, onSaved }: { projectId?: string; onSaved: () => void }) {
  const client = useQueryClient();
  const projects = useQuery({
    queryKey: ["projects", "choices"],
    queryFn: () => api<Page<Project>>("/projects?status=active&page_size=100"),
    enabled: !projectId,
  });
  const form = useForm<z.input<typeof schema>, unknown, z.output<typeof schema>>({
    resolver: zodResolver(schema),
    defaultValues: { full_name: "", default_branch: "main", project_id: projectId ?? "" },
  });
  const save = useMutation({
    mutationFn: (v: z.output<typeof schema>) =>
      api<Repository>("/repositories", {
        method: "POST",
        body: { ...v, project_id: v.project_id || null },
      }),
    onSuccess: () => {
      void client.invalidateQueries({ queryKey: ["repositories"] });
      void client.invalidateQueries({ queryKey: ["overview"] });
      toast.success("Repository added");
      onSaved();
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  const { errors } = form.formState;
  return (
    <form
      method="post"
      noValidate
      className="space-y-5"
      onSubmit={form.handleSubmit((v) => save.mutate(v))}
    >
      <Field
        label="Repository"
        hint="For example: octocat/hello-world"
        error={errors.full_name?.message}
      >
        <Input {...form.register("full_name")} />
      </Field>
      <Field label="Default branch" error={errors.default_branch?.message}>
        <Input {...form.register("default_branch")} />
      </Field>
      {!projectId && (
        <Field label="Project">
          <Select {...form.register("project_id")}>
            <option value="">No project</option>
            {projects.data?.items.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </Select>
        </Field>
      )}
      <div className="flex justify-end">
        <Button type="submit" disabled={save.isPending}>
          {save.isPending ? "Adding…" : "Add Repository"}
        </Button>
      </div>
    </form>
  );
}

type Status = { private: boolean; language: string | null; default_branch: string };

/** Asks GitHub whether the assistants can read this repository. */
function CheckAccess({ id }: { id: string }) {
  const check = useMutation({
    mutationFn: () => api<Status>(`/repositories/${id}/status`),
    onError: (e) => toast.error(errorMessage(e)),
  });
  if (check.data)
    return (
      <Badge tone="green">{check.data.private ? "Readable, private" : "Readable, public"}</Badge>
    );
  return (
    <Button variant="outline" size="sm" disabled={check.isPending} onClick={() => check.mutate()}>
      {check.isPending ? "Checking…" : "Check Access"}
    </Button>
  );
}

export function RepositoryManager({ projectId }: { projectId?: string }) {
  const { can } = useSession();
  const client = useQueryClient();
  const [adding, setAdding] = useState(false);
  const [page, setPage] = useState(1);
  const params = new URLSearchParams({ page: String(page) });
  if (projectId) params.set("project_id", projectId);
  const { data, error, refetch } = useQuery({
    queryKey: ["repositories", params.toString()],
    queryFn: () => api<Page<Repository>>(`/repositories?${params}`),
    placeholderData: keepPreviousData,
  });
  if (error) return <ErrorState error={error} onRetry={() => void refetch()} />;
  return (
    <Card>
      <CardHeader
        title="Repositories"
        action={
          can("member") && (
            <Dialog open={adding} onOpenChange={setAdding}>
              <DialogTrigger asChild>
                <Button size="sm" variant="outline">
                  <Plus /> Add Repository
                </Button>
              </DialogTrigger>
              <DialogContent
                title="Add a GitHub repository"
                description="This saves a reference to the repository. It changes nothing on GitHub."
              >
                <AddRepository projectId={projectId} onSaved={() => setAdding(false)} />
              </DialogContent>
            </Dialog>
          )
        }
      />
      {!data ? (
        <Skeleton className="m-5 h-24" />
      ) : data.items.length === 0 ? (
        <EmptyState icon={GitBranch} title="No repositories yet">
          Add the GitHub repositories you work on.
        </EmptyState>
      ) : (
        <ul className="divide-y">
          {data.items.map((r) => (
            <li key={r.id} className="flex items-center gap-3 px-5 py-3">
              <span className="min-w-0 flex-1">
                <span className="block truncate font-medium">{r.full_name}</span>
                <span className="text-muted-foreground text-sm">Branch {r.default_branch}</span>
              </span>
              {!r.is_sample && <CheckAccess id={r.id} />}
              {r.is_sample ? (
                <Badge>Sample</Badge>
              ) : (
                <Button asChild variant="ghost" size="icon">
                  <a
                    href={`https://github.com/${r.full_name}`}
                    target="_blank"
                    rel="noreferrer"
                    aria-label={`Open ${r.full_name} on GitHub`}
                  >
                    <ExternalLink />
                  </a>
                </Button>
              )}
              {can("admin") && (
                <ConfirmDialog
                  trigger={
                    <Button variant="ghost" size="icon" aria-label={`Remove ${r.full_name}`}>
                      <Trash2 />
                    </Button>
                  }
                  title={`Remove ${r.full_name}?`}
                  description="This removes the reference from the workspace. Nothing changes on GitHub."
                  confirm="Remove Repository"
                  onConfirm={async () => {
                    await api(`/repositories/${r.id}`, { method: "DELETE" });
                    void client.invalidateQueries({ queryKey: ["repositories"] });
                    toast.success("Repository removed");
                  }}
                />
              )}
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

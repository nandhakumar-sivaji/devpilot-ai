"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { toast } from "sonner";
import { PageHeader } from "@/components/dashboard/shell";
import { ConfirmDialog } from "@/components/shared/confirm-dialog";
import { ErrorState } from "@/components/shared/states";
import { Button } from "@/components/ui/button";
import { Badge, Card, CardHeader, Skeleton } from "@/components/ui/card";
import { Dialog, DialogContent, DialogTrigger } from "@/components/ui/dialog";
import { useSession } from "@/features/auth/session";
import { RepositoryManager } from "@/features/repositories/repository-manager";
import { quickActions } from "@/lib/navigation";
import { api, errorMessage } from "@/services/api";
import type { Project } from "@/types/api";
import { ProjectForm } from "./project-form";

export function ProjectPage({ id }: { id: string }) {
  const { can } = useSession();
  const client = useQueryClient();
  const router = useRouter();
  const [editing, setEditing] = useState(false);
  const {
    data: project,
    error,
    refetch,
  } = useQuery({
    queryKey: ["projects", id],
    queryFn: () => api<Project>(`/projects/${id}`),
  });
  const setStatus = useMutation({
    mutationFn: (status: Project["status"]) =>
      api<Project>(`/projects/${id}`, { method: "PATCH", body: { status } }),
    onSuccess: (saved) => {
      client.setQueryData(["projects", id], saved);
      void client.invalidateQueries({ queryKey: ["projects"] });
      void client.invalidateQueries({ queryKey: ["overview"] });
      toast.success(saved.status === "archived" ? "Project archived" : "Project restored");
    },
    onError: (e) => toast.error(errorMessage(e)),
  });
  if (error) return <ErrorState error={error} onRetry={() => void refetch()} />;
  if (!project) return <Skeleton className="h-72" />;
  const archived = project.status === "archived";
  return (
    <>
      <PageHeader title={project.name}>
        {can("member") && (
          <>
            <Dialog open={editing} onOpenChange={setEditing}>
              <DialogTrigger asChild>
                <Button variant="outline">Edit</Button>
              </DialogTrigger>
              <DialogContent title="Edit project">
                <ProjectForm project={project} onSaved={() => setEditing(false)} />
              </DialogContent>
            </Dialog>
            <Button
              variant="outline"
              disabled={setStatus.isPending}
              onClick={() => setStatus.mutate(archived ? "active" : "archived")}
            >
              {archived ? "Restore" : "Archive"}
            </Button>
          </>
        )}
        {can("admin") && (
          <ConfirmDialog
            trigger={<Button variant="destructive">Delete</Button>}
            title={`Delete ${project.name}?`}
            description="This also deletes its repositories and every result saved in it. You cannot undo this. Archive the project to keep them."
            confirm="Delete Project"
            onConfirm={async () => {
              await api(`/projects/${id}`, { method: "DELETE" });
              client.removeQueries({ queryKey: ["projects", id] });
              void client.invalidateQueries({ queryKey: ["overview"] });
              toast.success("Project deleted");
              router.replace("/dashboard/projects");
            }}
          />
        )}
      </PageHeader>
      <Card className="mb-6">
        <CardHeader
          title="About"
          action={
            <span className="flex gap-2">
              {project.is_sample && <Badge>Sample</Badge>}
              <Badge tone={archived ? "amber" : "green"}>{archived ? "Archived" : "Active"}</Badge>
            </span>
          }
        />
        <div className="space-y-4 p-5">
          <p className="whitespace-pre-wrap">{project.description || "No description yet."}</p>
          <p className="text-muted-foreground text-sm">
            Technology: {project.tech_stack || "not listed"}
          </p>
        </div>
      </Card>
      {!archived && can("member") && (
        <Card className="mb-6">
          <CardHeader title="Start an assistant for this project" />
          <ul className="flex flex-wrap gap-3 p-5">
            {quickActions.map(({ href, label, icon: Icon }) => (
              <li key={href}>
                <Button asChild variant="outline" size="sm">
                  <Link href={`${href}?project=${id}`}>
                    <Icon /> {label}
                  </Link>
                </Button>
              </li>
            ))}
          </ul>
        </Card>
      )}
      <RepositoryManager projectId={id} />
    </>
  );
}

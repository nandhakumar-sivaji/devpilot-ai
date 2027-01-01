"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { toast } from "sonner";
import { z } from "zod";
import { Button } from "@/components/ui/button";
import { Field, Input, Textarea } from "@/components/ui/form";
import { api, errorMessage } from "@/services/api";
import type { Project } from "@/types/api";

const schema = z.object({
  name: z.string().trim().min(1, "Enter a project name.").max(120, "Use 120 characters or fewer."),
  description: z.string().max(5000, "Use 5000 characters or fewer."),
  tech_stack: z.string().max(300, "Use 300 characters or fewer."),
});

export function ProjectForm({
  project,
  onSaved,
}: {
  project?: Project;
  onSaved: (project: Project) => void;
}) {
  const client = useQueryClient();
  const form = useForm<z.infer<typeof schema>>({
    resolver: zodResolver(schema),
    defaultValues: {
      name: project?.name ?? "",
      description: project?.description ?? "",
      tech_stack: project?.tech_stack ?? "",
    },
  });
  const save = useMutation({
    mutationFn: (body: z.infer<typeof schema>) =>
      project
        ? api<Project>(`/projects/${project.id}`, { method: "PATCH", body })
        : api<Project>("/projects", { method: "POST", body }),
    onSuccess: (saved) => {
      void client.invalidateQueries({ queryKey: ["projects"] });
      void client.invalidateQueries({ queryKey: ["overview"] });
      toast.success(project ? "Project saved" : "Project created");
      onSaved(saved);
    },
    onError: (error) => toast.error(errorMessage(error)),
  });
  const { errors } = form.formState;
  return (
    <form
      method="post"
      noValidate
      className="space-y-5"
      onSubmit={form.handleSubmit((v) => save.mutate(v))}
    >
      <Field label="Name" error={errors.name?.message}>
        <Input {...form.register("name")} />
      </Field>
      <Field
        label="Description"
        hint="The assistants read this as context."
        error={errors.description?.message}
      >
        <Textarea {...form.register("description")} />
      </Field>
      <Field
        label="Technology"
        hint="For example: FastAPI, PostgreSQL, React"
        error={errors.tech_stack?.message}
      >
        <Input {...form.register("tech_stack")} />
      </Field>
      <div className="flex justify-end">
        <Button type="submit" disabled={save.isPending}>
          {save.isPending ? "Saving…" : project ? "Save Project" : "Create Project"}
        </Button>
      </div>
    </form>
  );
}

"use client";

import { useMutation, useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Field, Input, Select, Textarea } from "@/components/ui/form";
import { api, ApiError, errorMessage } from "@/services/api";
import type { AgentRun, Page, Project } from "@/types/api";
import type { AssistantConfig } from "./config";
import { RepositoryFields, type RepositoryChoice } from "./repository-fields";

export type FormValues = {
  text: Record<string, string>;
  project_id: string;
  repository: RepositoryChoice;
};

export function emptyValues(config: AssistantConfig, projectId = ""): FormValues {
  return {
    text: Object.fromEntries(config.fields.map((f) => [f.name, f.options?.[0]?.[0] ?? ""])),
    project_id: projectId,
    repository: { repository_id: "", paths: [] },
  };
}

/** What is missing, in the same terms as the API's own checks. */
export function missing(config: AssistantConfig, { text, repository }: FormValues): string | null {
  const has = (name: string) => (text[name] ?? "").trim().length > 0;
  switch (config.key) {
    case "requirements":
    case "architecture":
      return text.description.trim().length >= 10 ? null : "Write at least 10 characters.";
    case "code_review":
    case "testing":
      return has("code") || repository.paths.length > 0
        ? null
        : "Paste some code, or choose a repository and add at least one file.";
    case "bugs":
      return has("error_message") || has("stack_trace") || has("logs")
        ? null
        : "Add an error message, a stack trace or a log.";
    case "devops":
      return text.log.trim().length >= 10 ? null : "Paste the log or the error output.";
  }
}

export function requestBody(config: AssistantConfig, values: FormValues) {
  const { repository_id, paths } = values.repository;
  return {
    ...values.text,
    project_id: values.project_id || null,
    ...(config.repository && repository_id ? { repository_id, paths } : {}),
  };
}

export function AssistantForm({
  config,
  values,
  onChange,
  onStarted,
}: {
  config: AssistantConfig;
  values: FormValues;
  onChange: (values: FormValues) => void;
  onStarted: (run: AgentRun) => void;
}) {
  const [problem, setProblem] = useState<string | null>(null);
  const projects = useQuery({
    queryKey: ["projects", "choices"],
    queryFn: () => api<Page<Project>>("/projects?status=active&page_size=100"),
  });
  const start = useMutation({
    mutationFn: () =>
      api<AgentRun>(`/${config.path}`, { method: "POST", body: requestBody(config, values) }),
    onSuccess: onStarted,
    onError: (error) => {
      const fields = error instanceof ApiError ? Object.values(error.fields) : [];
      setProblem(fields[0] ?? errorMessage(error));
    },
  });
  const setText = (name: string, value: string) => {
    setProblem(null);
    onChange({ ...values, text: { ...values.text, [name]: value } });
  };
  return (
    <form
      method="post"
      noValidate
      className="space-y-5 p-5"
      onSubmit={(e) => {
        e.preventDefault();
        const gap = missing(config, values);
        setProblem(gap);
        if (!gap) start.mutate();
      }}
    >
      {config.fields.map((field) => {
        const shared = {
          value: values.text[field.name] ?? "",
          onChange: (
            e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>,
          ) => setText(field.name, e.target.value),
        };
        return (
          <Field key={field.name} label={field.label} hint={field.hint}>
            {field.kind === "text" ? (
              <Textarea
                rows={field.rows}
                spellCheck={!field.code}
                className={field.code ? "font-mono text-[13px]" : undefined}
                {...shared}
              />
            ) : field.kind === "select" ? (
              <Select {...shared}>
                {field.options?.map(([value, label]) => (
                  <option key={value} value={value}>
                    {label}
                  </option>
                ))}
              </Select>
            ) : (
              <Input {...shared} />
            )}
          </Field>
        );
      })}
      {config.repository && (
        <RepositoryFields
          mode={config.repository}
          value={values.repository}
          onChange={(repository) => {
            setProblem(null);
            onChange({ ...values, repository });
          }}
        />
      )}
      <Field
        label="Project (optional)"
        hint="Its description and earlier results are used as context."
      >
        <Select
          value={values.project_id}
          onChange={(e) => onChange({ ...values, project_id: e.target.value })}
        >
          <option value="">No project</option>
          {projects.data?.items.map((p) => (
            <option key={p.id} value={p.id}>
              {p.name}
            </option>
          ))}
        </Select>
      </Field>
      {problem && (
        <p role="alert" className="text-destructive text-sm font-medium">
          {problem}
        </p>
      )}
      <div className="flex flex-wrap gap-3">
        <Button type="submit" disabled={start.isPending}>
          {start.isPending ? "Starting…" : config.submit}
        </Button>
        <Button
          variant="ghost"
          onClick={() => {
            setProblem(null);
            onChange({ ...values, text: { ...values.text, ...config.example } });
          }}
        >
          Fill in an Example
        </Button>
      </div>
    </form>
  );
}

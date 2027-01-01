"use client";

import { useQuery } from "@tanstack/react-query";
import { X } from "lucide-react";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Field, Input, Select } from "@/components/ui/form";
import { api, errorMessage } from "@/services/api";
import type { Page, Repository } from "@/types/api";

export type RepositoryChoice = { repository_id: string; paths: string[] };
const MAX_FILES = 5;

export function RepositoryFields({
  mode,
  value,
  onChange,
}: {
  mode: "files" | "tools";
  value: RepositoryChoice;
  onChange: (value: RepositoryChoice) => void;
}) {
  const [path, setPath] = useState("");
  const repositories = useQuery({
    queryKey: ["repositories", "choices"],
    queryFn: () => api<Page<Repository>>("/repositories?page_size=100"),
  });
  const files = useQuery({
    queryKey: ["repository-files", value.repository_id],
    queryFn: () => api<{ paths: string[] }>(`/repositories/${value.repository_id}/files`),
    enabled: mode === "files" && value.repository_id !== "",
    staleTime: 300_000,
  });
  const usable = repositories.data?.items.filter((r) => !r.is_sample) ?? [];
  const add = () => {
    const next = path.trim();
    if (next && !value.paths.includes(next)) onChange({ ...value, paths: [...value.paths, next] });
    setPath("");
  };
  return (
    <div className="space-y-5">
      <Field
        label="Repository (optional)"
        hint={
          usable.length === 0
            ? "Add a GitHub repository on the Repositories page to use this."
            : mode === "files"
              ? "Choose files from it instead of pasting code."
              : "The assistant can read its files, issues, pull requests and test results."
        }
      >
        <Select
          value={value.repository_id}
          onChange={(e) => onChange({ repository_id: e.target.value, paths: [] })}
        >
          <option value="">No repository</option>
          {usable.map((r) => (
            <option key={r.id} value={r.id}>
              {r.full_name}
            </option>
          ))}
        </Select>
      </Field>
      {mode === "files" && value.repository_id && (
        <div className="space-y-3">
          <div className="flex items-end gap-3">
            <Field
              label="File"
              className="flex-1"
              error={files.error ? errorMessage(files.error) : undefined}
              hint={files.isPending ? "Loading the file list" : `Up to ${MAX_FILES} files`}
            >
              <Input
                list="repository-files"
                value={path}
                onChange={(e) => setPath(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter") {
                    e.preventDefault();
                    add();
                  }
                }}
              />
            </Field>
            <Button
              variant="outline"
              className="mb-7 h-11"
              disabled={!path.trim() || value.paths.length >= MAX_FILES}
              onClick={add}
            >
              Add File
            </Button>
            <datalist id="repository-files">
              {files.data?.paths.map((p) => (
                <option key={p} value={p} />
              ))}
            </datalist>
          </div>
          {value.paths.length > 0 && (
            <ul className="flex flex-wrap gap-2">
              {value.paths.map((p) => (
                <li
                  key={p}
                  className="flex items-center gap-1 rounded-md border py-1 pr-1 pl-3 font-mono text-xs"
                >
                  {p}
                  <button
                    type="button"
                    aria-label={`Remove ${p}`}
                    className="hover:bg-muted rounded p-1"
                    onClick={() =>
                      onChange({ ...value, paths: value.paths.filter((x) => x !== p) })
                    }
                  >
                    <X className="size-3.5" />
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}

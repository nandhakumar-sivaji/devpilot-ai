"use client";

import { useMutation } from "@tanstack/react-query";
import { Check, CircleAlert } from "lucide-react";
import { toast } from "sonner";
import { Loader } from "@/components/shared/loader";
import { ErrorState } from "@/components/shared/states";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { api, errorMessage } from "@/services/api";
import type { RunDetail } from "@/types/agents";
import type { AgentRun } from "@/types/api";

export function StepList({ steps }: { steps: RunDetail["steps"] }) {
  return (
    <ol className="divide-y">
      {steps.map((step, index) => (
        <li key={index} className="page-enter flex items-start gap-3 px-5 py-3 text-sm">
          <Check className="text-success mt-0.5 size-4 shrink-0" aria-hidden="true" />
          <span className="min-w-0 flex-1">
            <span className="font-medium">{step.name}</span>
            {step.detail && <span className="text-muted-foreground block">{step.detail}</span>}
          </span>
          <span className="text-muted-foreground tabular-nums">
            {step.ms < 1000 ? `${step.ms} ms` : `${(step.ms / 1000).toFixed(1)} s`}
          </span>
        </li>
      ))}
    </ol>
  );
}

type Props = {
  run: RunDetail | undefined;
  error: unknown;
  onRetried: (id: string) => void;
  onBack: () => void;
};

/** The live state of a run: finished steps, a loader for the current one, or the reason it failed. */
export function RunProgress({ run, error, onRetried, onBack }: Props) {
  const retry = useMutation({
    mutationFn: () => api<AgentRun>(`/agents/runs/${run?.id}/retry`, { method: "POST" }),
    onSuccess: (next) => onRetried(next.id),
    onError: (e) => toast.error(errorMessage(e)),
  });
  if (error && !run) return <ErrorState error={error} onRetry={onBack} />;
  const failed = run?.status === "failed";
  return (
    <Card>
      <CardHeader title={failed ? "The run failed" : "Working on it"} />
      {run && run.steps.length > 0 && <StepList steps={run.steps} />}
      {failed ? (
        <div className="space-y-4 border-t p-5">
          <p role="alert" className="text-destructive flex items-start gap-2 font-medium">
            <CircleAlert className="mt-0.5 size-5 shrink-0" aria-hidden="true" /> {run.error}
          </p>
          <div className="flex flex-wrap gap-3">
            <Button disabled={retry.isPending} onClick={() => retry.mutate()}>
              Run Again
            </Button>
            <Button variant="outline" onClick={onBack}>
              Change the Input
            </Button>
          </div>
        </div>
      ) : (
        <Loader
          label={run?.status === "running" ? "The agent is working" : "Waiting for the agent"}
        />
      )}
    </Card>
  );
}

import Link from "next/link";
import { Badge } from "@/components/ui/card";
import { agentNames } from "@/lib/navigation";
import { timeAgo } from "@/lib/utils";
import type { AgentRun, RunStatus } from "@/types/api";

const tones: Record<RunStatus, { tone: "green" | "red" | "amber" | "neutral"; label: string }> = {
  succeeded: { tone: "green", label: "Succeeded" },
  failed: { tone: "red", label: "Failed" },
  running: { tone: "amber", label: "Running" },
  queued: { tone: "neutral", label: "Queued" },
};

export function RunStatusBadge({ status }: { status: RunStatus }) {
  return <Badge tone={tones[status].tone}>{tones[status].label}</Badge>;
}

export function RunList({ runs }: { runs: AgentRun[] }) {
  return (
    <ul className="divide-y">
      {runs.map((run) => (
        <li key={run.id}>
          <Link
            href={`/dashboard/history/${run.id}`}
            className="hover:bg-muted flex items-center gap-4 px-5 py-3.5"
          >
            <span className="min-w-0 flex-1">
              <span className="block truncate font-medium">{run.title}</span>
              <span className="text-muted-foreground block text-sm">
                {agentNames[run.agent] ?? run.agent}, {timeAgo(run.created_at)}
              </span>
            </span>
            {run.is_sample && <Badge>Sample</Badge>}
            <RunStatusBadge status={run.status} />
          </Link>
        </li>
      ))}
    </ul>
  );
}

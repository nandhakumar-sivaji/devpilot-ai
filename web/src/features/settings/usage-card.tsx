"use client";

import { useQuery } from "@tanstack/react-query";
import { ErrorState } from "@/components/shared/states";
import { Card, CardHeader, Skeleton } from "@/components/ui/card";
import { useAgents } from "@/features/assistants/use-agents";
import { agentNames } from "@/lib/navigation";
import { api } from "@/services/api";
import type { Usage } from "@/types/agents";

const number = new Intl.NumberFormat("en");

export function UsageCard() {
  const agents = useAgents();
  const { data, error, refetch } = useQuery({
    queryKey: ["usage"],
    queryFn: () => api<Usage>("/usage?days=30"),
  });
  if (error) return <ErrorState error={error} onRetry={() => void refetch()} />;
  if (!data) return <Skeleton className="h-48" />;
  const facts: [string, string][] = [
    ["Runs today", `${data.runs_today} of ${data.daily_limit}`],
    ["Model calls", number.format(data.calls)],
    ["Tokens sent", number.format(data.input_tokens)],
    ["Tokens received", number.format(data.output_tokens)],
    ["Model", agents.data?.model ?? "Not connected"],
  ];
  return (
    <Card>
      <CardHeader title="AI usage in the last 30 days" />
      <dl className="grid grid-cols-2 gap-4 p-5 sm:grid-cols-3 lg:grid-cols-5">
        {facts.map(([name, value]) => (
          <div key={name}>
            <dt className="text-muted-foreground text-sm">{name}</dt>
            <dd className="font-medium">{value}</dd>
          </div>
        ))}
      </dl>
      {data.by_agent.length > 0 && (
        <div className="overflow-x-auto border-t">
          <table className="w-full text-left text-sm">
            <thead className="text-muted-foreground">
              <tr className="border-b">
                {["Assistant", "Model", "Calls", "Sent", "Received"].map((h) => (
                  <th key={h} className="px-5 py-3 font-medium">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y">
              {data.by_agent.map((a) => (
                <tr key={a.agent + a.model}>
                  <td className="px-5 py-3">{agentNames[a.agent] ?? a.agent}</td>
                  <td className="px-5 py-3">{a.model}</td>
                  <td className="px-5 py-3 tabular-nums">{number.format(a.calls)}</td>
                  <td className="px-5 py-3 tabular-nums">{number.format(a.input_tokens)}</td>
                  <td className="px-5 py-3 tabular-nums">{number.format(a.output_tokens)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  );
}

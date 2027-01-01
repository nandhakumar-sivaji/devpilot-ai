import { useQuery } from "@tanstack/react-query";
import { api } from "@/services/api";
import type { AgentsStatus, RunDetail } from "@/types/agents";

export function useAgents() {
  return useQuery({
    queryKey: ["agents"],
    queryFn: () => api<AgentsStatus>("/agents"),
    staleTime: 60_000,
  });
}

/** Follows a run until it ends. */
export function useRun(id: string | null) {
  return useQuery({
    queryKey: ["runs", id],
    queryFn: () => api<RunDetail>(`/agents/runs/${id}`),
    enabled: id !== null,
    refetchInterval: ({ state }) =>
      state.data && ["succeeded", "failed"].includes(state.data.status) ? false : 1500,
  });
}

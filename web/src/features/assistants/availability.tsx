"use client";

import { TriangleAlert } from "lucide-react";
import Link from "next/link";
import { useAgents } from "./use-agents";

/** Says why the assistants cannot work yet, instead of letting a request fail. */
export function Availability() {
  const { data } = useAgents();
  if (!data || (data.configured && data.worker_online)) return null;
  return (
    <div
      role="status"
      className="border-warning/50 bg-card mb-6 flex items-start gap-3 rounded-xl border p-4 text-sm"
    >
      <TriangleAlert className="text-warning mt-0.5 size-5 shrink-0" aria-hidden="true" />
      <p>
        {data.configured ? (
          <>
            <strong className="font-semibold">The agent worker is not running.</strong> Start it
            with scripts\start.ps1, then reload this page.
          </>
        ) : (
          <>
            <strong className="font-semibold">No AI provider is connected yet.</strong> The person
            who runs this server adds OPENAI_API_KEY to api/.env and restarts it. Until then the
            assistants cannot produce results.{" "}
            <Link href="/docs#ai-provider" className="underline underline-offset-4">
              How to connect one
            </Link>
          </>
        )}
      </p>
    </div>
  );
}

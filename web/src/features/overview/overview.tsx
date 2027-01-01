"use client";

import { useQuery } from "@tanstack/react-query";
import { Activity as ActivityIcon, BarChart3, FolderKanban, Sparkles } from "lucide-react";
import dynamic from "next/dynamic";
import Link from "next/link";
import { RunList } from "@/components/dashboard/run-list";
import { PageHeader } from "@/components/dashboard/shell";
import CountUp from "@/components/react-bits/CountUp";
import { EmptyState, ErrorState } from "@/components/shared/states";
import { Button } from "@/components/ui/button";
import { Badge, Card, CardHeader, Skeleton } from "@/components/ui/card";
import { useSession } from "@/features/auth/session";
import { quickActions } from "@/lib/navigation";
import { timeAgo } from "@/lib/utils";
import { api } from "@/services/api";
import type { Overview } from "@/types/api";

// Loaded only when there is something to draw, which keeps the page light.
const RunsChart = dynamic(() => import("@/components/dashboard/runs-chart"), {
  ssr: false,
  loading: () => <Skeleton className="m-5 h-44" />,
});

const metrics = [
  { key: "projects", label: "Active projects" },
  { key: "requirements", label: "Requirements analyzed" },
  { key: "code_reviews", label: "Code reviews performed" },
  { key: "tests", label: "Test sets generated" },
] as const;

function ViewAll({ href, label }: { href: string; label: string }) {
  return (
    <Button asChild variant="link">
      <Link href={href} aria-label={label}>
        View all
      </Link>
    </Button>
  );
}

export function OverviewPage() {
  const { me, workspace } = useSession();
  const { data, error, refetch } = useQuery({
    queryKey: ["overview"],
    queryFn: () => api<Overview>("/dashboard/overview"),
  });
  return (
    <>
      <PageHeader
        title={`Welcome, ${me.user.full_name.split(" ")[0]}`}
        description={workspace.name}
      >
        <Button asChild variant="outline">
          <Link href="/dashboard/projects?new=1">New Project</Link>
        </Button>
        <Button asChild>
          <Link href="/dashboard/workspace">
            <Sparkles /> Ask DevPilot
          </Link>
        </Button>
      </PageHeader>

      <section
        aria-label="Quick actions"
        className="mb-6 grid grid-cols-2 gap-2 md:grid-cols-3 xl:grid-cols-6"
      >
        {quickActions.map(({ href, label, icon: Icon }) => (
          <Link
            key={href}
            href={href}
            className="bg-card hover:border-primary flex flex-col gap-3 rounded-xl border p-4 text-sm font-medium transition-colors"
          >
            <Icon className="text-accent-text size-5" aria-hidden="true" />
            {label}
          </Link>
        ))}
      </section>

      {error ? (
        <ErrorState error={error} onRetry={() => void refetch()} />
      ) : (
        <div className="space-y-6">
          <Card className="overflow-hidden">
            <dl className="bg-border grid grid-cols-2 gap-px lg:grid-cols-4">
              {metrics.map(({ key, label }) => {
                const sample = data?.stats[`sample_${key}`] ?? 0;
                return (
                  <div key={key} className="bg-card p-5">
                    <dt className="text-muted-foreground text-sm">{label}</dt>
                    <dd
                      className="mt-1 text-3xl font-semibold tabular-nums"
                      data-testid={`stat-${key}`}
                    >
                      {data ? (
                        <CountUp to={data.stats[key]} duration={0.8} trigger="load" />
                      ) : (
                        <Skeleton className="h-9 w-12" />
                      )}
                    </dd>
                    {sample > 0 && (
                      <dd className="text-muted-foreground mt-1 text-xs">{sample} sample</dd>
                    )}
                  </div>
                );
              })}
            </dl>
          </Card>

          <div className="grid items-start gap-6 lg:grid-cols-2">
            <Card>
              <CardHeader
                title="Recent projects"
                action={<ViewAll href="/dashboard/projects" label="View all projects" />}
              />
              {!data ? (
                <Skeleton className="m-5 h-40" />
              ) : data.projects.length ? (
                <ul className="divide-y">
                  {data.projects.map((p) => (
                    <li key={p.id}>
                      <Link
                        href={`/dashboard/projects/${p.id}`}
                        className="hover:bg-muted flex items-center gap-4 px-5 py-3.5"
                      >
                        <span className="min-w-0 flex-1">
                          <span className="block truncate font-medium">{p.name}</span>
                          <span className="text-muted-foreground block truncate text-sm">
                            {p.tech_stack || "No technology listed"}
                          </span>
                        </span>
                        {p.is_sample && <Badge>Sample</Badge>}
                      </Link>
                    </li>
                  ))}
                </ul>
              ) : (
                <EmptyState icon={FolderKanban} title="No projects yet">
                  <Link href="/dashboard/projects?new=1" className="text-accent-text underline">
                    Create your first project
                  </Link>
                </EmptyState>
              )}
            </Card>

            <Card>
              <CardHeader title="Recent activity" />
              {!data ? (
                <Skeleton className="m-5 h-40" />
              ) : data.activity.length ? (
                <ul className="divide-y">
                  {data.activity.map((a) => (
                    <li key={a.id} className="flex items-center gap-4 px-5 py-3.5 text-sm">
                      <span className="min-w-0 flex-1">
                        {a.link ? (
                          <Link
                            href={a.link}
                            className="block truncate font-medium hover:underline"
                          >
                            {a.summary}
                          </Link>
                        ) : (
                          <span className="block truncate font-medium">{a.summary}</span>
                        )}
                        <span className="text-muted-foreground">{timeAgo(a.created_at)}</span>
                      </span>
                      {a.is_sample && <Badge>Sample</Badge>}
                    </li>
                  ))}
                </ul>
              ) : (
                <EmptyState icon={ActivityIcon} title="Nothing has happened yet">
                  Changes to projects, repositories and results appear here.
                </EmptyState>
              )}
            </Card>

            <Card>
              <CardHeader
                title="Agent runs"
                action={<ViewAll href="/dashboard/history" label="View all agent runs" />}
              />
              {!data ? (
                <Skeleton className="m-5 h-40" />
              ) : data.runs.length ? (
                <RunList runs={data.runs} />
              ) : (
                <EmptyState icon={Sparkles} title="No agent has run yet">
                  Choose a quick action above to start.
                </EmptyState>
              )}
            </Card>

            <Card>
              <CardHeader title="Runs per day" />
              {!data ? (
                <Skeleton className="m-5 h-40" />
              ) : data.runs_per_day.some((d) => d.runs > 0) ? (
                <RunsChart days={data.runs_per_day} />
              ) : (
                <EmptyState icon={BarChart3} title="No runs in the last 14 days">
                  The chart appears after the first run.
                </EmptyState>
              )}
            </Card>
          </div>
        </div>
      )}
    </>
  );
}
